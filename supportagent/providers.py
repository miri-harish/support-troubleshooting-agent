"""Where the next action comes from: Gemini, or an offline baseline with no AI."""
import json
import os
import re
import time
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class ProviderError(RuntimeError):
    pass


class Gemini:
    """Minimal client for the Gemini REST API. The key is read from GEMINI_API_KEY."""

    def __init__(self, model=None, min_interval=4.5, retries=5):
        self.key = os.environ.get("GEMINI_API_KEY", "")
        if not self.key:
            raise ProviderError("GEMINI_API_KEY is not set (see README)")
        self.model = model or os.environ.get("GEMINI_MODEL") or DEFAULT_MODEL
        self.name = self.model
        self.min_interval, self.retries, self._last = min_interval, retries, 0.0

    def next_action(self, system, messages):
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "model" if m["role"] == "agent" else "user", "parts": [{"text": m["text"]}]}
                         for m in messages],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": self.key})
        for attempt in range(self.retries):
            time.sleep(max(0, self._last + self.min_interval - time.monotonic()))
            self._last = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.load(r)
                parts = data["candidates"][0]["content"]["parts"]
                return "".join(p.get("text", "") for p in parts if not p.get("thought"))
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:300]
                if e.code not in (429, 500, 502, 503, 504) or attempt == self.retries - 1:
                    raise ProviderError(f"Gemini HTTP {e.code}: {detail}") from None
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt == self.retries - 1:
                    raise ProviderError(f"Gemini unreachable: {e}") from None
            except (KeyError, IndexError):
                raise ProviderError("Gemini returned no text") from None
            time.sleep(min(60, 5 * 2 ** attempt))


def _final(cause, evidence, why):
    return json.dumps({"action": "final", "hypotheses": [{"cause": cause, "status": "confirmed", "why": why}],
                       "root_cause": cause, "confidence": 0.5, "evidence": evidence, "summary": why,
                       "fix": "See product documentation.", "escalate": cause == "platform_incident",
                       "escalation_note": why if cause == "platform_incident" else ""})


class KeywordBaseline:
    """Reads only the ticket text, like a simple triage rule. Shows what trusting the customer costs."""
    name = "baseline-keywords"
    RULES = [("webhook", "webhook_url_wrong"), ("rate limit", "rate_limited"), ("key", "expired_api_key"),
             ("time zone", "timezone_misconfigured"), ("stock", "duplicate_sku"), ("incident", "platform_incident"),
             ("servers are down", "platform_incident"), ("your side", "platform_incident"),
             ("discount", "invalid_payload")]

    def next_action(self, system, messages):
        text = messages[0]["text"].lower()
        for word, cause in self.RULES:
            if word in text:
                return _final(cause, [], f"ticket mentions '{word}'")
        return _final("insufficient_evidence", [], "no keyword matched")


class LogRuleBaseline:
    """Reads the first error log and maps its code to a cause. No reasoning, no cross-checking."""
    name = "baseline-log-rules"
    RULES = [(r"\b401 key", "expired_api_key"), (r"\b403\b", "missing_scope"), (r"\b429\b", "rate_limited"),
             (r"\b402\b", "plan_limit_reached"), (r"\b422\b", "invalid_payload"), (r"failed: 404", "webhook_url_wrong"),
             (r"signature", "webhook_secret_mismatch"), (r"timed out", "webhook_endpoint_slow"),
             (r"worker error", "platform_incident")]

    def next_action(self, system, messages):
        if len(messages) == 1:
            account = re.search(r"ACC-\d+", messages[0]["text"]).group()
            return json.dumps({"action": "tool", "tool": "search_logs", "args": {"account": account}})
        for line in messages[2]["text"].splitlines():
            if not line.startswith("{"):
                continue
            log = json.loads(line)
            if log["level"] == "INFO":
                continue
            for pattern, cause in self.RULES:
                if re.search(pattern, log["message"]):
                    return _final(cause, [log["id"]], log["message"])
        return _final("insufficient_evidence", [], "no known error code in the logs")


def make_provider(name, model=None):
    if name == "gemini":
        return Gemini(model)
    if name == "keywords":
        return KeywordBaseline()
    if name == "logrules":
        return LogRuleBaseline()
    raise ValueError(f"unknown provider {name}")
