"""Lit la page publique Candhis de la bouée 08505 (Noirmoutier) et écrit buoy.json."""
import json, re, sys, urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

URL = "https://candhis.cerema.fr/_public_/campagne.php?Y2FtcD0wODUwNQ=="
KEYS = {"H1/3 (m)": "h13", "Hm0 (m)": "h13", "Hmax (m)": "hmax", "Th1/3 (s)": "th13", "T02 (s)": "th13",
        "T. au pic (s)": "tpic", "Dir. au pic (°)": "dir", "Etal. au pic (°)": "etal", "Temp. mer (°C)": "temp"}

class Tables(HTMLParser):
    def __init__(s):
        super().__init__(); s.tables = []; s.cell = None; s.row = None
    def handle_starttag(s, tag, a):
        if tag == "table": s.tables.append([])
        elif tag == "tr" and s.tables: s.row = []; s.tables[-1].append(s.row)
        elif tag in ("td", "th") and s.row is not None: s.cell = []
    def handle_endtag(s, tag):
        if tag in ("td", "th") and s.cell is not None and s.row is not None:
            s.row.append(" ".join("".join(s.cell).split())); s.cell = None
    def handle_data(s, d):
        if s.cell is not None: s.cell.append(d)

def num(v):
    try:
        x = float(v.replace(",", "."))
        return None if x >= 999 else x
    except ValueError:
        return None

def main(out):
    req = urllib.request.Request(URL, headers={"User-Agent": "glisse-vendee-dashboard (GitHub Actions, 1 req / 30 min)"})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    p = Tables(); p.feed(html)
    table = next((t for t in p.tables if t and "Heure (TU)" in t[0]), None)
    if not table:
        sys.exit("tableau temps réel introuvable")
    head = table[0]; rows = []
    for r in table[1:]:
        if len(r) != len(head): continue
        m = re.match(r"(\d\d)/(\d\d)/(\d{4})", r[0]); h = re.match(r"(\d\d):(\d\d)", r[1])
        if not (m and h): continue
        t = datetime(int(m[3]), int(m[2]), int(m[1]), int(h[1]), int(h[2]), tzinfo=timezone.utc)
        row = {"t": t.isoformat().replace("+00:00", "Z")}
        for name, val in zip(head[2:], r[2:]):
            if name in KEYS: row[KEYS[name]] = num(val)
        if row.get("h13") is not None: rows.append(row)
    if not rows:
        sys.exit("aucune mesure lue")
    rows.sort(key=lambda x: x["t"], reverse=True)
    data = {"source": "CANDHIS - Cerema, campagne 08505 Noirmoutier", "url": URL, "rows": rows[:96]}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=0)
    print(len(rows), "mesures, dernière", rows[0])

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "buoy.json")
