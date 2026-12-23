# -*- coding: utf-8 -*-
"""Fact-lock gate for the authored pages of jlmasonryma.com (method copied from Waterfront/Maia).

  data/local/<service>/<city>.json   city x service page  (/<city>/<service>)      450-700 words
  data/local/_hub/<city>.json        city page            (/<city>)                600-900 words
  data/local/_service/<service>.json service page         (/services/<service>)    600-900 words

A page passes only if it has every field (meta, answer, sections 2-5, faqs = 3, sources), meta <= 160 chars,
the body is inside the word range, every NUMBER comes from the city's fact sheet / _services.json universal list /
"derived", no forbidden claim or filler phrasing, no place outside the city + its 8 nearest served cities + Woburn,
and the city x service page links to /services/<service> and /<city>.
Usage: python scripts/conteudo/trava.py [chimneys/acton _hub/acton _service/patios ...]   (exit 1 if any fails)
"""
import glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
LOCAL = os.path.join(ROOT, "data", "local")
FACTS = os.path.join(ROOT, "data", "facts")
SVC = json.load(open(os.path.join(FACTS, "_services.json"), encoding="utf-8"))
COMPANY = json.load(open(os.path.join(FACTS, "_company.json"), encoding="utf-8"))
SERVICES = list(SVC["services"])
CITY_SERVICES = SERVICES[:10]
UNIVERSAL = set(SVC["universalNumbers"])
LIMITS = {"service": (450, 700), "hub": (600, 900), "svc": (600, 900)}
MAX_META = 160

BANNED = [
    (r"\b\d+\+?\s*(years?|yrs?) (of experience|in business|in the trade)", "years in business"),
    (r"\b(over|more than) (a decade|\w+ years)\b", "years in business"),
    (r"\b\d+\+\s*(projects|homes|jobs|towns|cities|clients)", "job or town count"),
    (r"\bwarrant\w*", "warranty"),
    (r"\$\s?\d", "price"),
    (r"\bper (square|sq\.?|linear) ?(foot|ft)\b", "price per foot"),
    (r"\bfinanc", "financing"),
    (r"\b(Techo-Bloc|Unilock|Belgard|Cambridge Pavingstones|Nicolock|Versa-Lok|Allan Block|Quikrete|Sakrete)\b", "brand without evidence"),
    (r"\b(licensed|insured|bonded|certified)\b", "credential claim (not confirmed)"),
    (r"\bHIC\b", "HIC number (not confirmed)"),
    (r"\b(takes?|took|lasts?|within|in about|in roughly|in under)\s+(a|one|two|three|four|five|six|seven|\d+)(\s*(to|-)\s*\w+)?\s+(hours?|days?|weeks?|months?)\b", "duration / turnaround (not confirmed)"),
    (r"\b(reply|respond|call you back|callback)s? (with)?in\b", "reply-time promise"),
    (r"\b\d+\s*(stars?|reviews?)\b|\breviews? (say|praise)", "reviews"),
    (r"\bwe('ve| have) (built|done|completed|installed|repaired|rebuilt) [^.]{0,60}\bin [A-Z][a-z]+", "named past job in a city (not documented)"),
    (r"\bour (crew|crews|team) (always|never)\b", "practice claim"),
    (r"\bfor (decades|generations)\b", "longevity promise"),
]
TELLS = [r"\bnot just\b", r"\bmore than just\b", r"\bwhether you('| a)re\b", r"\blook no further\b", r"\bwhen it comes to\b",
         r"\bin today'?s\b", r"\bnestled\b", r"\bboasts?\b", r"\bseamless", r"\bpeace of mind\b", r"\bcurb appeal\b",
         r"\btransform(s|ed|ing)? your\b", r"\belevate\b", r"\bunlock\b", r"\bstate[- ]of[- ]the[- ]art\b", r"\bsecond to none\b",
         r"\bdream (home|patio|yard|backyard)", r"\bone-stop\b", r"\btop-notch\b", r"\bhigh-quality\b", r"\bquality craftsmanship\b",
         r"\bit'?s not\b[^.]{0,40}\bit'?s\b", r"!", "—", r"\bdelve\b", r"\btapestry\b", r"\bvibrant\b", r"\bcharming\b",
         r"\btimeless\b", r"\bstunning\b", r"\bbreathtaking\b", r"\bin conclusion\b", r"\bat the end of the day\b",
         r"\bwe pride ourselves\b", r"\bexpertly\b", r"\bnext level\b", r"\bgame[- ]changer\b"]

SHEETS = {}
for f in glob.glob(os.path.join(FACTS, "*.json")):
    if os.path.basename(f).startswith("_"): continue
    d = json.load(open(f, encoding="utf-8")); SHEETS[d["slug"]] = d
ALL_PLACES = {d["town"] for d in SHEETS.values()}
AMBIGUOUS = {"Reading", "Salem", "Hudson", "Bedford", "Concord", "Lincoln", "Harvard", "Berlin", "Sterling", "Norfolk",
             "Worcester", "Middlesex", "Wayland", "Dover", "Boston", "Grafton", "Milton", "Weston", "Carlisle", "Essex",
             "Medfield", "Sharon", "Canton", "Stow", "Ashland", "Franklin", "Holliston"}
LINK = re.compile(r"\[([^\]]+)\]\((/[^)\s]*)\)")


def link_ok(l):
    parts = l.strip("/").split("/")
    if l in ("/services", "/locations", "/about", "/blog"): return True
    if parts[0] == "services" and len(parts) == 2: return parts[1] in SERVICES
    if parts[0] == "blog" and len(parts) == 2: return True
    if len(parts) == 1: return parts[0] in SHEETS
    if len(parts) == 2: return parts[0] in SHEETS and parts[1] in CITY_SERVICES
    return False


def raw_parts(p):
    out = [p["answer"]]
    for s in p["sections"]: out += list(s["paragraphs"])
    for q in p["faqs"]: out += [q["q"], q["a"]]
    return out


def parts(p):
    return [LINK.sub(r"\1", x) for x in raw_parts(p)]


def word_count(p):
    return len(re.findall(r"[A-Za-z0-9$%'’.,#()/-]+", " ".join(parts(p))))


def check(path):
    errs, warns = [], []
    rel = os.path.relpath(path, LOCAL).replace("\\", "/")[:-5]
    try:
        p = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        return rel, 0, ["invalid JSON: %s" % e], []
    folder, name = rel.split("/")
    kind = "hub" if folder == "_hub" else "svc" if folder == "_service" else "service"
    for k in ("meta", "answer", "sections", "faqs", "sources"):
        if k not in p: errs.append("missing field: " + k)
    if errs: return rel, 0, errs, warns
    if kind == "service" and folder not in CITY_SERVICES: errs.append("unknown service folder")
    if kind == "svc" and name not in SERVICES: errs.append("unknown service")
    city = None if kind == "svc" else name
    sheet = SHEETS.get(city) if city else None
    if city and not sheet: return rel, 0, errs + ["no fact sheet for city"], warns
    if not 2 <= len(p["sections"]) <= 5: errs.append("2 to 5 sections required")
    for s in p["sections"]:
        if not s.get("heading") or not s.get("paragraphs"): errs.append("section without heading or paragraphs")
    if len(p["faqs"]) != 3: errs.append("exactly 3 questions required")
    if len(p["meta"]) > MAX_META: errs.append("meta is %d characters (max %d)" % (len(p["meta"]), MAX_META))
    n = word_count(p)
    lo, hi = LIMITS[kind]
    if not lo <= n <= hi: errs.append("body is %d words (must be %d-%d)" % (n, lo, hi))
    text = " ".join(parts(p) + [s["heading"] for s in p["sections"]] + [p["meta"]])
    if sheet and sheet["town"] not in p["answer"]: errs.append("the answer does not name the city")

    allowed = set(UNIVERSAL)
    if sheet: allowed |= set(sheet["_allowedNumbers"])
    for k, formula in (p.get("derived") or {}).items():
        terms = [t.strip() for t in re.split(r"[+\-*/]", formula)]
        if not all(t in allowed for t in terms): errs.append("derived %s uses a number not in the sheet: %s" % (k, formula))
        else:
            try:
                v = eval(formula, {"__builtins__": {}})
                if abs(v - float(k)) > 0.6: errs.append("derived %s does not equal %s" % (k, formula))
                else: allowed.add(k)
            except Exception: errs.append("bad derived formula " + formula)
    scan = re.sub(r"\b(780 CMR|M\.G\.L\. c\.\s?\d+[A-Z]?( s\.\s?\d+)?|c\.\s?\d+[A-Z]?|NFPA \d+|R\d{3,4}(\.\d+)?|ASTM [A-Z]\d+|Type [NSMO])", " ", text)
    for tok in re.findall(r"(?<![\w#])\d[\d,]*(?:\.\d+)?", scan):
        t = tok.replace(",", "").rstrip(".")
        if t not in allowed and t.lstrip("0") not in allowed and not (kind == "svc" and len(t) <= 2):
            errs.append("number not in the fact sheet: " + tok)

    for w in COMPANY["forbiddenWords"]:
        if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", text, re.I): errs.append("forbidden word: " + w)
    for pat, why in BANNED:
        m = re.search(pat, text, re.I if "[A-Z]" not in pat else 0)
        if m: errs.append("%s: \"%s\"" % (why, m.group(0)))
    for pat in TELLS:
        m = re.search(pat, text, re.I)
        if m: errs.append("filler / machine phrasing: \"%s\"" % m.group(0))

    if sheet:
        ok = {sheet["town"], "Woburn"} | {x["town"] for x in sheet["nearestServedCities"]}
        scrub = re.sub(r"\b[A-Z][a-z]+ (Street|Square|Avenue|Road|Common|County|Commission|River|Pond|Lake|Center|Centre|Village|Brook|Hill|Reservoir|State Park|Highlands|Heights|Falls|Harbor|Bay|Neck|Beach)\b", " ", text)
        for nm in ALL_PLACES - ok:
            if re.search(r"\b" + re.escape(nm) + r"\b", scrub):
                (warns if nm in AMBIGUOUS else errs).append("names a city that is neither this one nor a neighbour: " + nm)
    if not p["sources"]: errs.append("sources empty")
    if len(p["sources"]) > 260: errs.append("sources line too long (%d chars, max 260)" % len(p["sources"]))
    links = [m.group(2) for x in raw_parts(p) for m in LINK.finditer(x)]
    for l in links:
        if not link_ok(l): errs.append("link to an unknown page: " + l)
    if kind == "service":
        if "/services/" + folder not in links: errs.append("no link to /services/" + folder)
        if "/" + city not in links: errs.append("no link to the city page /" + city)
    if kind == "hub" and not any(re.match(r"^/%s/[a-z-]+$" % city, l) for l in links):
        errs.append("hub has no link to one of its own city x service pages")
    return rel, n, errs, warns


def all_files():
    return sorted(glob.glob(os.path.join(LOCAL, "*", "*.json")))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    files = [os.path.join(LOCAL, a + ".json") for a in args] or all_files()
    bad = 0
    for f in files:
        rel, n, errs, warns = check(f)
        if errs or "-v" in sys.argv:
            print("%-4s %-40s %4d words" % ("FAIL" if errs else "ok", rel, n))
            for e in errs: print("       x", e)
            for w in warns: print("       ?", w)
        bad += bool(errs)
    print("%d pages, %d failed -> %s" % (len(files), bad, "REPROVADO" if bad else "APROVADO"))
    sys.exit(1 if bad else 0)
