#!/usr/bin/env python3
"""Similarity meter for jlmasonryma.com authored pages: Jaccard on 3-word shingles, text of <main> only.

What <main> holds on an authored page (components/LocalBody.tsx): answer + sections + headings + the 3 questions
(title included) + "Sources: ... Updated <date>." Everything else (hero, form, gallery, link lists, CTA) is outside.
Authored pages are compared with each other AND with every page that still has the old template, using the text
of the last crawl (default ~/repos/_indexacao/m/crawl-jlmasonryma.jsonl; pass --crawl to use a fresh one).

  python scripts/conteudo/semelhanca.py               report, worst pair of each authored page
  python scripts/conteudo/semelhanca.py --gate 0.10   exit 1 if any authored page has a pair above 10%
  python scripts/conteudo/semelhanca.py --top 20      list the 20 worst
"""
import argparse, collections, glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
LOCAL = os.path.join(ROOT, "data", "local")
FACTS = os.path.join(ROOT, "data", "facts")
SITE = "https://jlmasonryma.com"
SVC = json.load(open(os.path.join(FACTS, "_services.json"), encoding="utf-8"))["services"]
LINK = re.compile(r"\[([^\]]+)\]\((/[^)\s]*)\)")


def town(slug):
    return json.load(open(os.path.join(FACTS, slug + ".json"), encoding="utf-8"))["town"]


def faq_title(folder, name):  # keep in sync with the faqTitle props in the three page.tsx files
    if folder == "_hub": return "Questions from %s homeowners" % town(name)
    if folder == "_service": return "%s questions, answered" % SVC[name]["label"]
    return "Questions about %s work in %s" % (SVC[folder]["label"].lower(), town(name))


def url_of(folder, name):
    if folder == "_hub": return "%s/%s" % (SITE, name)
    if folder == "_service": return "%s/services/%s" % (SITE, name)
    return "%s/%s/%s" % (SITE, name, folder)


def page_text(p, folder, name):
    t = [p["answer"]]
    for s in p["sections"]: t += [s["heading"]] + s["paragraphs"]
    t.append(faq_title(folder, name))
    for f in p["faqs"]: t += [f["q"], f["a"]]
    t.append("Sources: %s Updated %s." % (p["sources"], p.get("updated") or "December 22, 2026"))
    return LINK.sub(r"\1", " ".join(t))


def sh(t):
    w = re.findall(r"[a-z0-9']+", t.lower())
    return {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", type=float)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--crawl", default=os.path.expanduser("~/repos/_indexacao/m/crawl-jlmasonryma.jsonl"))
    ap.add_argument("--json")
    a = ap.parse_args()
    authored = {}
    for f in sorted(glob.glob(os.path.join(LOCAL, "*", "*.json"))):
        folder, name = os.path.relpath(f, LOCAL).replace("\\", "/")[:-5].split("/")
        authored[url_of(folder, name)] = page_text(json.load(open(f, encoding="utf-8")), folder, name)
    old = {}
    if os.path.exists(a.crawl):
        for l in open(a.crawl, encoding="utf-8"):
            r = json.loads(l)
            if r.get("status") != 200 or "text" not in r or any("noindex" in x for x in r.get("robots", [])): continue
            u = r["url"].rstrip("/") or SITE
            if u.startswith("https://www."): continue
            if u not in authored: old[u] = r["text"]
    S = {u: sh(t) for u, t in list(authored.items()) + list(old.items())}
    urls = sorted(S); idx = {u: i for i, u in enumerate(urls)}
    inv = collections.defaultdict(list)
    for u in urls:
        for g in S[u]: inv[g].append(idx[u])
    worst = {}
    for u in authored:
        cnt = collections.Counter()
        for g in S[u]:
            for j in inv[g]:
                if urls[j] != u: cnt[j] += 1
        best = (0.0, None)
        for j, c in cnt.items():
            v = urls[j]; jac = c / (len(S[u]) + len(S[v]) - c)
            if jac > best[0]: best = (jac, v)
        worst[u] = best
    n = len(worst); ok = sum(1 for v in worst.values() if v[0] < 0.10)
    print("authored pages: %d | old-template pages compared: %d | pass (<10%%): %d" % (n, len(old), ok))
    for u, (v, w) in sorted(worst.items(), key=lambda kv: -kv[1][0])[:a.top]:
        print("  %5.1f%%  %s  x  %s" % (v * 100, u.replace(SITE, ""), (w or "").replace(SITE, "")))
    if a.json: json.dump({u: [round(v, 4), w] for u, (v, w) in worst.items()}, open(a.json, "w"), indent=0)
    if a.gate is not None:
        bad = [u for u, (v, _) in worst.items() if v > a.gate]
        print("GATE %s: %s" % (a.gate, "REPROVADO (%d)" % len(bad) if bad else "APROVADO"))
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
