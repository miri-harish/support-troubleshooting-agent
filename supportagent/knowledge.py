"""Knowledge base of solved tickets with a small TF-IDF search (no external service)."""
import json
import math
import re
from collections import Counter
from pathlib import Path

STOP = set("a an and are as at be but by can for from has have i in is it my not of on or our please that the this to us was we with you your".split())


def tokens(text):
    return [w for w in re.findall(r"[a-z0-9_]+", text.lower()) if w not in STOP]


def rank(query, items, k):
    """Return up to k items whose 'text' best matches the query (TF-IDF cosine)."""
    bags = [Counter(tokens(i["text"])) for i in items]
    n = len(items)
    df = Counter(w for b in bags for w in b)
    idf = lambda w: math.log((1 + n) / (1 + df[w])) + 1
    q = Counter(tokens(query))
    scored = []
    for item, b in zip(items, bags):
        dot = sum(q[w] * b[w] * idf(w) ** 2 for w in q)
        norm = math.sqrt(sum((c * idf(w)) ** 2 for w, c in b.items())) or 1
        if dot:
            scored.append((dot / norm, item))
    return [i for _, i in sorted(scored, key=lambda s: -s[0])[:k]]


class KnowledgeBase:
    def __init__(self, folder, exclude_ticket=None):
        self.folder = Path(folder) if folder else None
        self.exclude_ticket = exclude_ticket  # stops a ticket from finding its own answer

    def articles(self):
        if not self.folder:
            return []
        out = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.folder.glob("KB-*.json"))]
        return [a for a in out if a["ticket"] != self.exclude_ticket]

    def search(self, query, k=2):
        return rank(query, self.articles(), k)

    def add(self, ticket_id, ticket_text, diagnosis, approved_by):
        """Save a diagnosis that a person has reviewed. Unsolved tickets are refused."""
        if diagnosis["root_cause"] == "insufficient_evidence":
            raise ValueError("an unsolved ticket cannot become a knowledge article")
        self.folder.mkdir(parents=True, exist_ok=True)
        aid = "KB-" + ticket_id.split("-")[1]
        text = (f"Symptom: {ticket_text}\nCause: {diagnosis['root_cause']}. {diagnosis['summary']}\n"
                f"Fix: {diagnosis['fix']}")
        article = {"id": aid, "ticket": ticket_id, "approved_by": approved_by, "text": text}
        path = self.folder / f"{aid}.json"
        path.write_text(json.dumps(article, indent=2), encoding="utf-8")
        return path
