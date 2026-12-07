#!/usr/bin/env python3
"""Public TCGplayer price data for any game, from tcgcsv.com (free daily archives + product lists).
Archives: https://tcgcsv.com/archive/tcgplayer/prices-YYYY-MM-DD.ppmd.7z (all games, ~4 MB/day, macOS tar reads them).
Each day is boiled down to data/days/<date>.json.gz = {"cat/pid/subType": marketPrice} for the games we track.

  python3 tcg.py sync            -> fetch last 35 days daily + weekly back to 120 days
  python3 tcg.py sync 2025-05-30 -> also fetch specific dates (release days)
"""
import gzip, json, shutil, subprocess, sys, tarfile, time
from datetime import date, timedelta
from pathlib import Path

R = Path(__file__).parent
ARC = R / "archive"; ARC.mkdir(exist_ok=True)
DAYS = R / "data" / "days"; DAYS.mkdir(parents=True, exist_ok=True)
PROD = R / "cache" / "products"; PROD.mkdir(parents=True, exist_ok=True)
CATS = {"1": "Magic", "3": "Pokemon", "68": "One Piece", "80": "Dragon Ball Super Fusion World"}
BASE = "https://tcgcsv.com"

def curl(url, out=None):
    args = ["curl", "-sfL", "--max-time", "120", url] + (["-o", str(out)] if out else [])
    r = subprocess.run(args, capture_output=True)
    if r.returncode: return None
    return True if out else r.stdout

def fetch_day(d):
    d = d.isoformat() if isinstance(d, date) else d
    dst = DAYS / f"{d}.json.gz"
    if dst.exists(): return True
    a = ARC / f"prices-{d}.ppmd.7z"
    if not a.exists() and not curl(f"{BASE}/archive/tcgplayer/prices-{d}.ppmd.7z", a):
        a.unlink(missing_ok=True); return False
    x = ARC / f"x-{d}"; x.mkdir(exist_ok=True)
    members = [f"{d}/{c}" for c in CATS]
    subprocess.run(["tar", "-xf", str(a), "-C", str(x)] + members, capture_output=True)
    out = {}
    for c in CATS:
        for f in (x / d / c).glob("*/prices"):
            try: rows = json.loads(f.read_text())["results"]
            except Exception: continue
            for r in rows:
                if r.get("marketPrice") is not None:
                    out[f"{c}/{r['productId']}/{r['subTypeName']}"] = r["marketPrice"]
    shutil.rmtree(x); a.unlink()
    with gzip.open(dst, "wt") as g: json.dump(out, g)
    return True

def load_day(d):
    d = d.isoformat() if isinstance(d, date) else d
    f = DAYS / f"{d}.json.gz"
    return json.load(gzip.open(f, "rt")) if f.exists() else None

def available_days():
    return sorted(p.name[:10] for p in DAYS.glob("*.json.gz"))

def groups(cat):
    f = PROD / f"groups-{cat}.json"
    if not f.exists() or time.time() - f.stat().st_mtime > 86400:
        f.write_bytes(curl(f"{BASE}/tcgplayer/{cat}/groups"))
    return json.loads(f.read_text())["results"]

def products(cat, gid):
    f = PROD / f"{cat}-{gid}.json"
    if not f.exists() or time.time() - f.stat().st_mtime > 7 * 86400:
        b = curl(f"{BASE}/tcgplayer/{cat}/{gid}/products")
        if not b: return {}
        f.write_bytes(b)
    res = json.loads(f.read_text())["results"]
    out = {}
    for p in res:
        ext = {e["name"]: e["value"] for e in p.get("extendedData", [])}
        out[p["productId"]] = dict(pid=p["productId"], gid=gid, cat=cat, name=p["cleanName"] or p["name"], fullname=p["name"],
            img=p["imageUrl"].replace("_200w", "_in_1000x1000"), url=p["url"],
            rarity=ext.get("Rarity", ""), num=ext.get("Number", ""), sealed=not ext.get("Number"))
    return out

def build_pidmap(d):
    """productId -> groupId for each tracked game, read from one archive's folder layout (date/cat/group/prices)."""
    a = ARC / f"pm-{d}.ppmd.7z"
    if not curl(f"{BASE}/archive/tcgplayer/prices-{d}.ppmd.7z", a): return False
    x = ARC / f"pm-{d}"; x.mkdir(exist_ok=True)
    subprocess.run(["tar", "-xf", str(a), "-C", str(x)] + [f"{d}/{c}" for c in CATS], capture_output=True)
    for c in CATS:
        m = {}
        for f in (x / d / c).glob("*/prices"):
            try: rows = json.loads(f.read_text())["results"]
            except Exception: continue
            for r in rows: m[r["productId"]] = int(f.parent.name)
        (PROD / f"pidmap-{c}.json").write_text(json.dumps(m))
    shutil.rmtree(x); a.unlink()
    return True

def sync(extra=()):
    today = date.today()
    want = [today - timedelta(days=i) for i in range(0, 36)] + [today - timedelta(days=i) for i in range(42, 125, 7)]
    want += [date.fromisoformat(e) for e in extra]
    ok = 0
    for d in sorted(set(want)):
        if fetch_day(d): ok += 1; print("day", d, flush=True)
    print("days on disk:", len(available_days()))
    build_pidmap(available_days()[-1]); print("pidmap built")

if __name__ == "__main__":
    if sys.argv[1:2] == ["sync"]: sync(sys.argv[2:])
