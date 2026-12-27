import json
import re

import pytest

from supportagent import evaluate
from supportagent.agent import build_system, check_evidence, check_format, investigate, parse_action, render
from supportagent.causes import CAUSES
from supportagent.knowledge import KnowledgeBase
from supportagent.providers import Gemini, KeywordBaseline, LogRuleBaseline, ProviderError
from supportagent.tools import Toolbox
from supportagent.world import CASES, World


@pytest.fixture
def box():
    return Toolbox(World())


class Script:
    """Plays back fixed replies in place of a model."""
    name = "script"

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []

    def next_action(self, system, messages):
        self.seen.append(messages[-1]["text"])
        r = self.replies.pop(0)
        return r if isinstance(r, str) else json.dumps(r)


def tool(name, **args):
    return {"action": "tool", "tool": name, "args": args}


def final(cause="expired_api_key", evidence=("KEY-101",), **kw):
    return {"action": "final", "root_cause": cause, "evidence": list(evidence), "confidence": 0.9, "summary": "s",
            "fix": "f", "escalate": False, "hypotheses": [], **kw}


KEYS = tool("run_sql", query="SELECT * FROM api_keys WHERE account_id='ACC-001'")


def test_cases_are_consistent():
    w = World()
    assert len({c["id"] for c in CASES}) == len(CASES) == 36
    for c in CASES:
        assert c["cause"] in CAUSES
        assert bool(c["key_evidence"]) == (c["cause"] != "insufficient_evidence")
        for e in c["key_evidence"]:
            assert w.owner[e] in (None, c["account"])


def test_answers_never_reach_the_agent(box):
    system = build_system("v2", box)
    assert not any(c["ticket"] in system for c in CASES)
    for log in box.world.logs:
        assert not any(cause in log["message"] for cause in CAUSES)


def test_happy_path(box):
    r = investigate("t", "ACC-001", Script(KEYS, final()), box)
    assert r["diagnosis"]["root_cause"] == "expired_api_key" and r["rejections"] == 0
    assert "KEY-101" in render(r)


def test_invented_evidence_is_sent_back_then_corrected(box):
    p = Script(final(evidence=["KEY-101"]), KEYS, final())
    r = investigate("t", "ACC-001", p, box)
    assert r["rejections"] == 1 and "never appeared" in p.seen[1]
    assert r["diagnosis"]["root_cause"] == "expired_api_key"


def test_stubborn_model_is_overruled(box):
    r = investigate("t", "ACC-001", Script(*[final(evidence=["KEY-999"])] * 3), box)
    assert r["diagnosis"]["root_cause"] == "insufficient_evidence" and r["diagnosis"]["fallback"]


def test_id_smuggled_through_sql_literal_is_rejected(box):
    r = investigate("t", "ACC-001", Script(tool("run_sql", query="SELECT 'KEY-999' AS id"),
                                           *[final(evidence=["KEY-999"])] * 3), box)
    assert "does not exist" in r["trace"][1]["problems"][0]


def test_other_customers_data_is_rejected(box):
    probs = check_evidence(final(evidence=["KEY-201"]), "ACC-001", {"KEY-201"}, box.world.owner)
    assert any("another customer" in p for p in probs)


def test_docs_alone_do_not_prove_a_cause(box):
    assert check_evidence(final(evidence=["DOC-1"]), "ACC-001", {"DOC-1"}, box.world.owner)


@pytest.mark.parametrize("bad", [final(cause="gremlins"), final(cause=["x"]), final(confidence="high"),
                                 final(fix=""), final(escalate="no")])
def test_malformed_diagnosis_is_reported(bad):
    assert check_format(bad)


def test_evidence_as_string_is_reported():
    d = {**final(), "evidence": "KEY-101"}
    assert "evidence must be a list of IDs" in check_format(d)


def test_invalid_json_gets_a_second_chance(box):
    r = investigate("t", "ACC-001", Script("I think it is the key", KEYS, final()), box)
    assert r["diagnosis"]["root_cause"] == "expired_api_key"


def test_incomplete_answer_is_repaired_even_without_the_evidence_check(box):
    broken = {"action": "final", "summary": "quota used up"}  # seen in a real Gemini run
    r = investigate("t", "ACC-001", Script(broken, final(evidence=[])), box, verify=False)
    assert r["diagnosis"]["root_cause"] == "expired_api_key" and r["rejections"] == 1


def test_step_limit(box):
    r = investigate("t", "ACC-001", Script(*[KEYS] * 4), box, max_steps=4)
    assert r["diagnosis"]["root_cause"] == "insufficient_evidence"


def test_parse_code_fence():
    assert parse_action('```json\n{"action":"tool","tool":"x","args":{}}\n```')["tool"] == "x"


@pytest.mark.parametrize("q", ["DELETE FROM accounts", "SELECT 1; DROP TABLE accounts", "PRAGMA query_only=OFF",
                               "WITH x AS (SELECT 1) DELETE FROM accounts", "SELECT nope FROM accounts"])
def test_unsafe_or_broken_sql_is_refused(box, q):
    assert box.call("run_sql", {"query": q}).startswith("ERROR")
    assert box.world.db.execute("SELECT count(*) FROM accounts").fetchone()[0] == 36


def test_runaway_sql_is_stopped(box):
    q = "WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM t) SELECT max(n) AS id FROM t"
    assert "interrupted" in box.call("run_sql", {"query": q})


def test_bad_tool_calls_return_errors(box):
    assert box.call("rm", {}).startswith("ERROR")
    assert box.call("search_logs", {"wrong": 1}).startswith("ERROR")


def test_docs_search(box):
    assert "[DOC-2]" in box.search_docs("webhook signing secret rotated")


def test_knowledge_base(tmp_path):
    kb = KnowledgeBase(tmp_path)
    kb.add("TCK-001", "no orders since this morning", final(), "Reviewer")
    assert kb.search("orders missing since morning")[0]["id"] == "KB-001"
    assert KnowledgeBase(tmp_path, exclude_ticket="TCK-001").search("orders") == []
    with pytest.raises(ValueError):
        kb.add("TCK-021", "slow", final(cause="insufficient_evidence", evidence=[]), "Reviewer")


def test_eval_resumes_after_provider_failure(tmp_path):
    class Flaky(LogRuleBaseline):
        calls = 0

        def next_action(self, s, m):
            Flaky.calls += 1
            if Flaky.calls == 5:
                raise ProviderError("quota")
            return super().next_action(s, m)
    rows, failed = evaluate.run(Flaky(), tmp_path / "r", log=lambda *_: None)
    assert len(rows) == 35 and len(failed) == 1
    assert "Incomplete" in (tmp_path / "r/report.md").read_text()
    rows, failed = evaluate.run(Flaky(), tmp_path / "r", log=lambda *_: None)
    assert len(rows) == 36 and not failed
    with pytest.raises(ValueError):
        evaluate.run(Flaky(), tmp_path / "r", prompt="v1", log=lambda *_: None)


def test_compare(tmp_path):
    for p in (KeywordBaseline(), LogRuleBaseline()):
        evaluate.run(p, tmp_path / p.name, verify=False, log=lambda *_: None)
    out = evaluate.compare([tmp_path / "baseline-keywords", tmp_path / "baseline-log-rules"])
    assert "36 tickets" in out and re.search(r"Correct root cause \| \d+/36", out)


def test_gemini_needs_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ProviderError):
        Gemini()


def test_gemini_request_and_retry(monkeypatch):
    import io
    import urllib.error
    from supportagent import providers
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(providers.time, "sleep", lambda s: None)
    calls = []

    def fake(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "slow down", {}, io.BytesIO(b"quota"))
        return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}).encode())
    monkeypatch.setattr(providers.urllib.request, "urlopen", fake)
    assert Gemini().next_action("sys", [{"role": "user", "text": "hi"}]) == "{}"
    assert len(calls) == 2 and "test-key" not in calls[0].full_url
