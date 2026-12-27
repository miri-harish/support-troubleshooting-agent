"""Grade the agent on tickets with known answers. Interrupted runs continue where they stopped."""
import csv
import json
from pathlib import Path

from .agent import investigate
from .causes import ESCALATE
from .knowledge import KnowledgeBase
from .providers import ProviderError
from .tools import Toolbox
from .world import CASES, World


def grade(case, result):
    d = result["diagnosis"]
    got, want = d["root_cause"], case["cause"]
    cited, key = set(d.get("evidence") or []), set(case["key_evidence"])
    return {
        "ticket": case["id"], "split": case["split"], "expected": want, "answer": got, "correct": got == want,
        # a wrong cause stated as fact is worse than admitting there is not enough data
        "wrong_claim": got != want and got != "insufficient_evidence",
        "missed": got == "insufficient_evidence" and want != "insufficient_evidence",
        "key_evidence_found": round(len(cited & key) / len(key), 2) if key else "",
        "escalation_correct": bool(d.get("escalate")) == (want in ESCALATE),
        "confidence": d.get("confidence", 0), "steps": result["steps"], "rejections": result["rejections"],
    }


def run(provider, out, split="all", prompt="v2", verify=True, kb_folder=None, log=print):
    out = Path(out)
    (out / "traces").mkdir(parents=True, exist_ok=True)
    settings = {"provider": provider.name, "prompt": prompt, "verify": verify, "kb": bool(kb_folder)}
    meta = out / "settings.json"
    if meta.exists() and json.loads(meta.read_text()) != settings:
        raise ValueError(f"{out} holds a run with other settings; choose another --out")
    meta.write_text(json.dumps(settings, indent=2))
    cases = [c for c in CASES if split in ("all", c["split"])]
    rows, failed = [], []
    world = World()
    for c in cases:
        path = out / "traces" / f"{c['id']}.json"
        if path.exists():
            result = json.loads(path.read_text(encoding="utf-8"))
        else:
            box = Toolbox(world, KnowledgeBase(kb_folder, exclude_ticket=c["id"]))
            try:
                result = investigate(c["ticket"], c["account"], provider, box, prompt, verify)
            except ProviderError as e:
                failed.append(c["id"])
                log(f"{c['id']}  not run: {e}")
                continue
            path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        row = grade(c, result)
        rows.append(row)
        log(f"{c['id']}  {'ok   ' if row['correct'] else 'WRONG'}  expected {row['expected']}, got {row['answer']}")
    if rows:
        write_report(out, settings, rows, failed)
    return rows, failed


def summarize(rows):
    n = len(rows)
    solvable = [r for r in rows if r["expected"] != "insufficient_evidence"]
    unsolvable = [r for r in rows if r["expected"] == "insufficient_evidence"]
    ev = [r["key_evidence_found"] for r in rows if r["key_evidence_found"] != ""]
    frac = lambda k, total: f"{k}/{total} ({k / total:.0%})" if total else "n/a"
    return {
        "Correct root cause": frac(sum(r["correct"] for r in rows), n),
        "Correct on solvable tickets": frac(sum(r["correct"] for r in solvable), len(solvable)),
        "Admitted missing data when it should": frac(sum(r["correct"] for r in unsolvable), len(unsolvable)),
        "Wrong cause stated as fact": frac(sum(r["wrong_claim"] for r in rows), n),
        "Key evidence cited (average)": f"{sum(ev) / len(ev):.0%}" if ev else "n/a",
        "Escalation decision correct": frac(sum(r["escalation_correct"] for r in rows), n),
        "Answers rejected by the checker": str(sum(r["rejections"] for r in rows)),
    }


def write_report(out, settings, rows, failed):
    with open(out / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    lines = [f"# Evaluation: {settings['provider']}", "",
             f"Prompt {settings['prompt']}, evidence checker {'on' if settings['verify'] else 'off'}, "
             f"knowledge base {'on' if settings['kb'] else 'off'}. Simulated tickets.", ""]
    if failed:
        lines += [f"**Incomplete:** {len(failed)} tickets did not run ({', '.join(failed)}). Run the command again.", ""]
    groups = [("all", rows)] + [(s, [r for r in rows if r["split"] == s]) for s in ("dev", "test", "hard")]
    groups = [(g, r) for g, r in groups if r]
    lines += ["| Metric | " + " | ".join(g for g, _ in groups) + " |", "|---|" + "---|" * len(groups)]
    sums = [summarize(r) for _, r in groups]
    lines += [f"| {m} | " + " | ".join(s[m] for s in sums) + " |" for m in sums[0]]
    wrong = [r for r in rows if not r["correct"]]
    lines += ["", "## Mistakes", ""]
    lines += ["| Ticket | Expected | Answer |", "|---|---|---|"] if wrong else ["None."]
    lines += [f"| {r['ticket']} | {r['expected']} | {r['answer']} |" for r in wrong]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def compare(folders):
    """Side-by-side table on the tickets that every run has completed."""
    runs = []
    for f in map(Path, folders):
        rows = {}
        for c in CASES:
            p = f / "traces" / f"{c['id']}.json"
            if p.exists():
                rows[c["id"]] = grade(c, json.loads(p.read_text(encoding="utf-8")))
        runs.append((f.name, rows))
    common = set.intersection(*(set(r) for _, r in runs))
    if not common:
        raise ValueError("these runs share no completed ticket")
    sums = [summarize([r[t] for t in sorted(common)]) for _, r in runs]
    lines = [f"Compared on {len(common)} tickets.", "", "| Metric | " + " | ".join(n for n, _ in runs) + " |",
             "|---|" + "---|" * len(runs)]
    lines += [f"| {m} | " + " | ".join(s[m] for s in sums) + " |" for m in sums[0]]
    return "\n".join(lines)
