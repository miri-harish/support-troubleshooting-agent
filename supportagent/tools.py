"""Read-only tools the agent can call. Every returned record carries an ID it can cite."""
import json
import re
import sqlite3
import time
from pathlib import Path

from .knowledge import KnowledgeBase, rank

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs" / "product"
MAX_ROWS = 40

TOOL_HELP = """search_logs {"account": "ACC-001", "level": "ERROR|WARN|INFO" (optional), "contains": "text" (optional)}
run_sql {"query": "SELECT ..."}   one read-only SQLite SELECT, always include the id column
search_docs {"query": "words"}
search_past_cases {"query": "words"}   solved tickets approved by a human"""


def load_docs():
    docs = []
    for p in sorted(DOCS_DIR.glob("DOC-*.md")):
        docs.append({"id": "-".join(p.stem.split("-")[:2]), "text": p.read_text(encoding="utf-8")})
    return docs


class Toolbox:
    def __init__(self, world, kb=None):
        self.world = world
        self.docs = load_docs()
        self.kb = kb or KnowledgeBase(None)

    def schema(self):
        rows = self.world.db.execute("SELECT sql FROM sqlite_master WHERE type='table'").fetchall()
        return "\n".join(r[0] for r in rows)

    def call(self, name, args):
        """Run a tool and return text. Errors come back as text so the agent can correct itself."""
        fn = {"search_logs": self.search_logs, "run_sql": self.run_sql,
              "search_docs": self.search_docs, "search_past_cases": self.search_past_cases}.get(name)
        if not fn:
            return f"ERROR: unknown tool {name!r}"
        try:
            return fn(**args)
        except (TypeError, ValueError, sqlite3.Error) as e:
            return f"ERROR: {e}"

    def search_logs(self, account, level=None, contains=None):
        hits = [l for l in self.world.logs if l["account"] == account
                and (not level or l["level"] == level.upper())
                and (not contains or contains.lower() in (l["message"] + l["component"]).lower())]
        return "\n".join(json.dumps(h) for h in hits[:MAX_ROWS]) or "no matching log lines"

    def run_sql(self, query):
        q = query.strip().rstrip(";")
        if ";" in q or not re.match(r"(?i)^(select|with)\b", q):
            raise ValueError("only one SELECT statement is allowed")
        db, deadline = self.world.db, time.monotonic() + 2
        db.set_progress_handler(lambda: time.monotonic() > deadline, 10000)
        try:
            cur = db.execute(q)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchmany(MAX_ROWS)
        finally:
            db.set_progress_handler(None, 0)
        return "\n".join(json.dumps(dict(zip(cols, r))) for r in rows) or "0 rows"

    def search_docs(self, query):
        hits = rank(query, self.docs, 2)
        return "\n\n".join(f"[{d['id']}]\n{d['text']}" for d in hits) or "no matching document"

    def search_past_cases(self, query):
        hits = self.kb.search(query)
        return "\n\n".join(f"[{h['id']}] {h['text']}" for h in hits) or "no similar solved case"
