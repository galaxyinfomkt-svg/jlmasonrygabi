# -*- coding: utf-8 -*-
"""Fact lock ("trava de fatos") for JL Masonry: one closed fact sheet per served city, data/facts/<city>.json.

A writer may use ONLY what is in that sheet, in data/facts/_services.json and in data/facts/_company.json.
Nothing here is typed by hand; every value is copied or computed from
  lib/cities.ts                 the 109 served cities (slug, name, county)
  data/facts/_town-geo.ts.txt   GeoNames town-centre points (copied from the Waterfront repo, lib/town-geo.ts)
  data/facts/_measured.json     Census ACS 2020-24 housing/heating/value, MassGIS utilities, 780 CMR snow/wind,
                                MHC MACRIS inventory, NOAA climate, USGS elevation (public sources named in each
                                block; copied 2026-12-22 from waterfront-conteudo/data/facts/_measured.json)
Usage:  python scripts/conteudo/fatos.py            (all cities)
        python scripts/conteudo/fatos.py acton      (print one sheet)
"""
import json, math, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "data", "facts")
COMPASS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


def miles(a, b):
    r = math.radians
    dlat, dlng = r(b[0] - a[0]), r(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(r(a[0])) * math.cos(r(b[0])) * math.sin(dlng / 2) ** 2
    return 2 * 3958.8 * math.asin(math.sqrt(h))


def bearing(a, b):
    r = math.radians
    y = math.sin(r(b[1] - a[1])) * math.cos(r(b[0]))
    x = math.cos(r(a[0])) * math.sin(r(b[0])) - math.sin(r(a[0])) * math.cos(r(b[0])) * math.cos(r(b[1] - a[1]))
    deg = (math.degrees(math.atan2(y, x)) + 360) % 360
    return COMPASS[int(math.floor(deg / 45 + 0.5)) % 8]


src = open(os.path.join(ROOT, "lib", "cities.ts"), encoding="utf-8").read()
CITIES = [{"slug": m.group(1), "name": m.group(2), "county": m.group(3)}
          for m in re.finditer(r'slug: "([a-z0-9-]+)", name: "([^"]+)",.*?county: "([^"]+)"', src)]
GEO = {m.group(1): (m.group(2), float(m.group(3)), float(m.group(4)))
       for m in re.finditer(r'"([a-z0-9-]+)": \["([A-Za-z ]+)", ([-\d.]+), ([-\d.]+)\]',
                            open(os.path.join(OUT, "_town-geo.ts.txt"), encoding="utf-8").read())}
MEASURED = json.load(open(os.path.join(OUT, "_measured.json"), encoding="utf-8"))
BASE = GEO["woburn"][1:]  # JL Masonry is based in Woburn (lib/site.ts address)


def sheet(c):
    s = c["slug"]
    county, lat, lng = GEO[s]
    p = (lat, lng)
    out = {"town": c["name"], "state": "MA", "slug": s, "county": county + " County", "isBase": s == "woburn",
           "fromWoburn": None if s == "woburn" else {"miles": max(1, int(math.floor(miles(BASE, p) + 0.5))),
                                                       "direction": bearing(BASE, p),
                                                       "note": "straight line, town centre to town centre"}}
    near = sorted(((miles(p, GEO[o["slug"]][1:]), o) for o in CITIES if o["slug"] != s), key=lambda x: x[0])[:8]
    out["nearestServedCities"] = [{"town": o["name"], "slug": o["slug"], "miles": max(1, int(math.floor(d + 0.5))),
                                   "direction": bearing(p, GEO[o["slug"]][1:])} for d, o in near]
    if s in MEASURED:
        out["measured"] = MEASURED[s]
    return out


def numbers(o, acc):
    if isinstance(o, dict):
        for v in o.values(): numbers(v, acc)
    elif isinstance(o, list):
        for v in o: numbers(v, acc)
    elif isinstance(o, bool):
        return
    elif isinstance(o, (int, float)):
        acc.add(str(int(o)) if float(o).is_integer() else str(o))
    elif isinstance(o, str):
        for x in re.findall(r"\d[\d,]*(?:\.\d+)?", o): acc.add(x.replace(",", ""))


if __name__ == "__main__":
    miss = [c["slug"] for c in CITIES if c["slug"] not in GEO]
    if miss: sys.exit("no geodata for " + ", ".join(miss))
    if len(sys.argv) > 1:
        print(json.dumps(sheet([c for c in CITIES if c["slug"] == sys.argv[1]][0]), indent=1, ensure_ascii=False)); sys.exit()
    for c in CITIES:
        sh = sheet(c)
        acc = set(); numbers(sh, acc)
        sh["_allowedNumbers"] = sorted(acc, key=lambda x: (len(x), x))
        json.dump(sh, open(os.path.join(OUT, c["slug"] + ".json"), "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)
    print(len(CITIES), "fact sheets | with measured block:", sum(c["slug"] in MEASURED for c in CITIES))
