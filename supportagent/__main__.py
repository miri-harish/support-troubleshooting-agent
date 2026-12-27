"""Command line: python -m supportagent <command>"""
import argparse
import json
import os
import sys
from pathlib import Path

from . import evaluate
from .agent import investigate, render
from .knowledge import KnowledgeBase
from .providers import ProviderError, make_provider
from .tools import Toolbox
from .world import CASES, World, get_case

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "knowledge"


def load_env(path=ROOT / ".env"):
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            k, sep, v = line.partition("=")
            if sep and not k.strip().startswith("#"):
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


def main(argv=None):
    p = argparse.ArgumentParser(prog="supportagent", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("tickets", help="list the sample tickets")
    s = sub.add_parser("solve", help="investigate one ticket")
    s.add_argument("ticket")
    s.add_argument("--save", help="write the full trace to this JSON file")
    e = sub.add_parser("eval", help="grade the agent on all tickets")
    e.add_argument("--out", required=True)
    e.add_argument("--split", choices=["all", "dev", "test", "hard"], default="all")
    for q in (s, e):
        q.add_argument("--provider", choices=["gemini", "keywords", "logrules"], default="gemini")
        q.add_argument("--model")
        q.add_argument("--prompt", choices=["v1", "v2"], default="v2")
        q.add_argument("--no-verify", action="store_true", help="switch the evidence checker off")
        q.add_argument("--kb", action="store_true", help="let the agent search solved cases")
    c = sub.add_parser("compare", help="compare evaluation folders")
    c.add_argument("folders", nargs="+")
    r = sub.add_parser("approve", help="turn a reviewed trace into a knowledge article")
    r.add_argument("trace")
    r.add_argument("--by", required=True, help="name of the person who checked it")
    a = p.parse_args(argv)
    load_env()
    try:
        if a.cmd == "tickets":
            for t in CASES:
                print(f"{t['id']}  {t['account']}  {t['ticket']}")
        elif a.cmd == "solve":
            t = get_case(a.ticket)
            box = Toolbox(World(), KnowledgeBase(KB if a.kb else None, exclude_ticket=t["id"]))
            res = investigate(t["ticket"], t["account"], make_provider(a.provider, a.model), box, a.prompt, not a.no_verify)
            res["ticket_id"] = t["id"]
            print(render(res))
            if a.save:
                Path(a.save).write_text(json.dumps(res, indent=2), encoding="utf-8")
        elif a.cmd == "eval":
            _, failed = evaluate.run(make_provider(a.provider, a.model), a.out, a.split, a.prompt, not a.no_verify, KB if a.kb else None)
            report = Path(a.out) / "report.md"
            if report.exists():
                print("\n" + report.read_text(encoding="utf-8"))
            return 1 if failed else 0
        elif a.cmd == "compare":
            print(evaluate.compare(a.folders))
        elif a.cmd == "approve":
            res = json.loads(Path(a.trace).read_text(encoding="utf-8"))
            tid = res.get("ticket_id") or Path(a.trace).stem
            print("saved", KnowledgeBase(KB).add(tid, res["ticket"], res["diagnosis"], a.by))
    except (ProviderError, KeyError, ValueError, OSError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
