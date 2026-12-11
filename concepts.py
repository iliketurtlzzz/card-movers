#!/usr/bin/env python3
"""Turns the daily price files (tcg.py) into reel data: data/concepts/<key>.json.
Every concept says which template renders it (make_reels.py). Raw (ungraded) TCGplayer market prices.

  python3 concepts.py            -> all concepts
  python3 concepts.py 151-movers -> one
"""
import json, re, statistics, subprocess, sys, time
from datetime import date, timedelta
from pathlib import Path
import tcg

R = Path(__file__).parent
OUTD = R / "data" / "concepts"; OUTD.mkdir(parents=True, exist_ok=True)
IMG = R / "site" / "img"; IMG.mkdir(parents=True, exist_ok=True)
MIN_PRICE = 5.0

_days = {}
def day(d):
    if d not in _days: _days[d] = tcg.load_day(d)
    return _days[d]

def days(): return tcg.available_days()

def price_on(key, d, spread=1):
    """Median market price over the available days within +-spread of d (damps one-day blips)."""
    ds = [x for x in days() if abs((date.fromisoformat(x) - date.fromisoformat(d)).days) <= spread]
    v = [day(x).get(key) for x in ds if day(x) and day(x).get(key)]
    return statistics.median(v) if v else None

def series(key, start):
    return [(d, day(d)[key]) for d in days() if d >= start and day(d) and day(d).get(key)]

def group_index(cat):
    return {g["groupId"]: g for g in tcg.groups(cat)}

_prod = {}
def prod(cat, gid):
    k = (cat, gid)
    if k not in _prod: _prod[k] = tcg.products(cat, gid); time.sleep(0.15)
    return _prod[k]

def meta(key):
    cat, pid, sub = key.split("/", 2)
    return cat, int(pid), sub

def pid_group(cat):
    f = R / "cache" / "products" / f"pidmap-{cat}.json"
    if not f.exists(): tcg.build_pidmap(days()[-1])
    return {int(k): v for k, v in json.loads(f.read_text()).items()}

def candidates(cat, gids=None, name=None, period=30, min_price=MIN_PRICE, liquid=8):
    last = days()[-1]
    start = (date.fromisoformat(last) - timedelta(days=period)).isoformat()
    today = day(last)
    pg = pid_group(cat)
    gi = group_index(cat)
    out = []
    for key, v in today.items():
        c, pid, sub = meta(key)
        if c != cat or v < min_price: continue
        gid = pg.get(pid)
        if gid is None or (gids and gid not in gids): continue
        p = prod(cat, gid).get(pid)
        if not p or p["sealed"]: continue
        if name and not re.search(name, p["name"], re.I): continue
        now = price_on(key, last, 3); then = price_on(key, start, 3)
        if not now or not then or then < min_price * 0.5 or now < min_price: continue
        pts = [day(d).get(key) for d in days() if d >= start and day(d)]
        if sum(1 for x in pts if x) < 20: continue          # needs steady daily prices
        xs = [x for x in pts if x]
        if sum(1 for a, b in zip(xs, xs[1:]) if abs(a - b) > 0.005) < liquid: continue   # price must actually trade, not one stale jump
        sub_lbl = "" if sub in ("Normal", "Holofoil") else f" ({sub.replace('Reverse Holofoil', 'Reverse Holo')})"
        out.append(dict(key=key, pid=pid, cat=cat, name=clean(p["fullname"]) + sub_lbl, set=set_name(gi[gid]["name"]),
                        num=p["num"], rarity=p["rarity"], img=p["img"], price=round(now, 2), from_=round(then, 2),
                        chg=round((now - then) / then * 100, 1)))
    return out

def clean(n):
    n = re.sub(r"\s*-\s*[A-Z]*\d+[a-z]?/[A-Z]*\d+", "", n)
    n = re.sub(r"\s*-\s*[A-Z]{0,4}\d{2,4}[a-z]?$", "", n)
    n = re.sub(r"\s*\((?:Full Art|Secret|Alternate Art|Borderless)\)$", lambda m: m.group(0), n)
    return n.strip()

def set_name(s): return re.sub(r"^(SV\d+[a-z]?|SWSH\d+|ME\d+|SV|ME|MEE|OP\d+|EB\d+|ST\d+|FB\d+|FS\d+):\s*", "", s)

def op_img(c):
    """TCGplayer's One Piece scans are stamped SAMPLE: use the official card list art instead."""
    alt = re.search(r"Parallel|Alternate Art", c["name"])
    return f"https://en.onepiece-cardgame.com/images/cardlist/card/{c['num']}{'_p1' if alt else ''}.png"

def localize(c):
    f = IMG / f"{c['cat']}-{c['pid']}.{'png' if c['cat'] == '68' else 'jpg'}"
    if not f.exists():
        url = op_img(c) if c["cat"] == "68" else c["img"]
        subprocess.run(["curl", "-sfL", "--max-time", "60", "-A", "Mozilla/5.0", "-o", str(f), url])
    c["imgl"] = f"img/{f.name}"
    return c

def finish(cards, period, hist_days=60):
    last = days()[-1]; start = (date.fromisoformat(last) - timedelta(days=hist_days)).isoformat()
    for c in cards:
        c["from"] = c.pop("from_", c.get("from")); c["hist"] = series(c["key"], start); localize(c)
    return cards

def dedupe(cs):
    seen, out = set(), []
    for c in cs:
        if c["pid"] in seen: continue
        seen.add(c["pid"]); out.append(c)
    return out

def top_up(cs, n=5): return finish(dedupe(sorted([c for c in cs if c["chg"] > 0], key=lambda c: -c["chg"]))[:n], 30)
def top_dn(cs, n=5): return finish(dedupe(sorted([c for c in cs if c["chg"] < 0], key=lambda c: c["chg"]))[:n], 30)
def top_abs(cs, n=5): return finish(dedupe(sorted(cs, key=lambda c: -abs(c["chg"])))[:n], 30)
def top_price(cs, n=10): return finish(dedupe(sorted(cs, key=lambda c: -c["price"]))[:n], 30)

def gid_by_name(cat, name):
    return [g["groupId"] for g in tcg.groups(cat) if g["name"] == name]

def first_day(cat, gname, n=1, release=None):
    """Chase card(s) of a set: price on release week vs now."""
    gids = gid_by_name(cat, gname); g = group_index(cat)[gids[0]]
    rel = release or g["publishedOn"][:10]
    last = days()[-1]
    cs = candidates(cat, gids=set(gids), min_price=20)
    out = []
    for c in sorted(cs, key=lambda c: -c["price"])[:12]:
        d1 = price_on(c["key"], rel, 2)
        if not d1: continue
        c["day1"] = round(d1, 2); c["release"] = rel
        c["chg_since"] = round((c["price"] - d1) / d1 * 100, 1)
        out.append(c)
    out = sorted(out, key=lambda c: -c["price"])[:n]             # the set's top chase
    for c in out:
        c["from"] = c.pop("from_"); c["hist"] = [(d, day(d)[c["key"]]) for d in days() if d >= rel and day(d) and day(d).get(c["key"])]
        localize(c)
    return out

def stamp(period):
    last = date.fromisoformat(days()[-1]); s = last - timedelta(days=period)
    return f"{s:%b %-d} – {last:%b %-d}".upper()

POKE, MTG, OP, DBF = "3", "1", "68", "80"


SETS = [  # key, TCGplayer group names, display name, era line, accent, year
    ("set-base", ["Base Set"], "BASE SET", "VINTAGE · 1999", "#9D5CFF", "Unlimited"),
    ("set-neo-genesis", ["Neo Genesis"], "NEO GENESIS", "VINTAGE · 2000", "#9D5CFF", None),
    ("set-evolutions", ["XY - Evolutions"], "XY EVOLUTIONS", "MID ERA · 2016", "#9D5CFF", None),
    ("set-hidden-fates", ["Hidden Fates", "Hidden Fates: Shiny Vault"], "HIDDEN FATES", "MID ERA · 2019", "#9D5CFF", None),
    ("set-evolving-skies", ["SWSH07: Evolving Skies"], "EVOLVING SKIES", "MODERN · 2021", "#9D5CFF", None),
    ("set-surging-sparks", ["SV08: Surging Sparks"], "SURGING SPARKS", "MODERN · 2024", "#9D5CFF", None),
    ("set-delta-reign", ["ME06: Delta Reign"], "DELTA REIGN", "NEWEST · 2026", "#9D5CFF", None),
]
VAR = {"1st Edition Holofoil": "1st Edition", "1st Edition": "1st Edition", "Unlimited Holofoil": "Unlimited", "Unlimited": "Unlimited",
       "Reverse Holo": "Reverse Holo", "Holofoil": "Holo"}

def short_tag(c, default=None):
    parts = re.findall(r"\(([^)]*)\)", c["name"])
    tags = [VAR.get(x, x) for x in parts if not re.fullmatch(r"[\dA-Za-z]{0,3}\d+", x)]
    c["short"] = re.sub(r"\s*\([^)]*\)", "", c["name"]).strip()
    c["tag"] = " · ".join(tags) or default
    return c

def set_top(groups, n=12, default_tag=None):
    gids = set(g for name in groups for g in gid_by_name(POKE, name))
    cs = candidates(POKE, gids=gids, min_price=3, liquid=0)
    return [short_tag(c, default_tag) for c in top_price(cs, n)]


# Gold Stars barely trade on TCGplayer (Rayquaza and Mudkip: no sales in the archive; Mewtwo: one $9,200 listing),
# so the Gold Star guide and reel use PriceCharting's ungraded price (average of recent eBay sales) for every card,
# read from pricecharting.com on GOLD_STAR_ASOF. Refresh by hand when remaking them.
GOLD_STAR_ASOF = "2026-12-11"
GOLD_STAR_PC = {"Rayquaza": 12251.70, "Umbreon": 7088.13, "Espeon": 6404.05, "Torchic": 5073.82, "Charizard": 4992.45,
    "Mudkip": 4250.00, "Gyarados": 4241.00, "Pikachu": 4097.90, "Treecko": 3000.00, "Mewtwo": 2861.77, "Mew": 2614.07,
    "Kyogre": 2050.00, "Groudon": 1775.85, "Metagross": 1687.05, "Latias": 1589.50, "Celebi": 1583.78, "Latios": 1577.50,
    "Alakazam": 1477.14, "Jolteon": 1471.05, "Raikou": 1381.07, "Vaporeon": 1349.98, "Regirock": 1180.37, "Registeel": 1170.44,
    "Flareon": 1169.85, "Suicune": 1134.50, "Regice": 1082.18, "Entei": 895.00}
GOLD_STAR_REPRINTS = {250332: 60.96}   # Celebrations Classic Collection Umbreon Star 17/17

def gold_stars(n=12):
    """Top Gold Stars by PriceCharting ungraded price (see GOLD_STAR_PC; TCGplayer Gold Star data is too thin)."""
    cs = [c for c in gold_star_guide() if c["pid"] not in GOLD_STAR_REPRINTS]
    cs = sorted(cs, key=lambda c: -c["price"])[:n]
    for c in cs:
        base = re.sub(r"\s*Star\b.*", "", c["name"]).strip()
        c.update(key=f"{POKE}/{c['pid']}/Holofoil", short=f"{base} ★" + (" δ" if "Delta" in c["name"] else ""), tag=c["set"],
                 hist=[], chg=0.0, **{"from": c["price"]})
    return cs

def gold_star_guide():
    """All 27 English Gold Stars (EX era + POP 5) plus the Celebrations Umbreon reprint, cheapest -> grail."""
    gi = group_index(POKE); out = []
    for gid, g in gi.items():
        reprint = g["name"].startswith("Celebrations: Classic")
        if not (re.search(r"^EX |^POP Series 5$", g["name"]) or reprint): continue
        for pid, pr in prod(POKE, gid).items():
            if not re.search(r"\bStar\b", pr["name"]): continue
            if reprint and pid not in GOLD_STAR_REPRINTS: continue
            if not reprint and pr["rarity"] != "Ultra Rare": continue
            base = re.sub(r"\s*Star\b.*", "", pr["name"]).strip()
            price = GOLD_STAR_REPRINTS[pid] if reprint else GOLD_STAR_PC[base]
            out.append(dict(pid=pid, cat=POKE, name=pr["name"], set=("Celebrations" if reprint else re.sub(r"^EX ", "", g["name"])),
                            year=("2007" if g["name"] == "POP Series 5" else g["publishedOn"][:4]),   # TCGplayer dates POP 5 to 2026
                            num=pr["num"], rarity=pr["rarity"], img=pr["img"], price=price, ed="",
                            label=f"{base} ★" + (" · Delta Species" if "Delta" in pr["name"] else "") + (" · 25th reprint" if reprint else "") + f" · #{pr['num'].split('/')[0]}"))
    assert len(out) == 28, len(out)
    for c in out: localize(c)
    return sorted(out, key=lambda c: c["price"])

PC_ASOF = "2026-12-11"
# PriceCharting rows whose card TCGplayer files under another set (promos, prereleases): (set, number, variant) -> pid
PC_PIDS = {("Evolutions", "11", "Prerelease"): 126022, ("Evolutions", "11", "Prerelease Staff"): 126023,
           ("Promo", "SM158", "Staff"): 183967, ("Promo", "SWSH066", "Staff"): 224366, ("Promo", "SWSH075", ""): 282259,
           ("Promo", "DP45", ""): 84202, ("Promo", "XY121", ""): 117267, ("TCG Classic", "3", ""): 527938,
           ("30th Celebration", "4", ""): 714372, ("Celebrations", "4", ""): 250320, ("Base Set", "4", "1st"): 106999,
           ("Base Set", "4", "Shadowless"): 106999, ("Base Set", "4", ""): 42382, ("Hidden Fates", "SV49", ""): 197780,
           ("Shining Fates", "SV107", ""): 232496, ("Dragon", "100", ""): 84187}

def pc_guide(file, poke_rx, cap=48):
    """Price guide from a hand-copied PriceCharting table (data/<file>): ungraded prices, matched to
    TCGplayer products for the card pictures. Rows with no TCGplayer match are reported and skipped."""
    norm = lambda n: re.sub(r"[^a-z0-9]", "", re.sub(r"^(ME\d*|SV\d*|SWSH\d*|SM|XY)\s*[:-]\s*|^EX ", "", n).lower())
    numk = lambda n: (re.match(r"[A-Z]*\d+", n.split("/")[0].lstrip("0") or "0") or [n])[0].lstrip("0")
    rx = re.compile(poke_rx, re.I); cards = {}
    for gid, g in group_index(POKE).items():
        for pid, pr in prod(POKE, gid).items():
            if not pr["sealed"] and rx.search(pr["name"]) and "Black Dot" not in pr["name"]:
                cards.setdefault((norm(g["name"]), numk(pr["num"] or "")), []).append((pid, g, pr))
    byp = {pid: (g, pr) for v in cards.values() for pid, g, pr in v}
    out = []
    for line in (R / "data" / file).read_text().splitlines():
        if not line.strip() or line.startswith("#"): continue
        st, num, var, price = [x.strip() for x in line.split("|")]
        pid = PC_PIDS.get((st, num, var))
        if not pid:
            hit = cards.get((norm(st), numk(num)), [])
            if len(hit) != 1: print(f"  ! no single TCGplayer match for {st} #{num} {var}: {[h[2]['name'] for h in hit]}"); continue
            pid = hit[0][0]
        g, pr = byp[pid]
        c = dict(pid=pid, cat=POKE, name=clean(pr["fullname"]), set=set_name(g["name"]), year=g["publishedOn"][:4], num=pr["num"],
                 rarity=pr["rarity"], img=pr["img"], price=float(price), ed="1st Edition" if var == "1st" else "", reverse=var == "RH")
        if var in ("1st", "Shadowless"): c["set"] = "Base Set (Shadowless)" if pid == 106999 and var == "Shadowless" else c["set"]
        if var == "1st" and pid == 106999: c["set"] = "Base Set"
        if var in ("Staff", "Prerelease", "Prerelease Staff"): c["name"] = re.sub(r"\s*[-(\[].*$", "", c["name"]) + f" ({var})"
        if var == "1st" and pid not in STAMPED: print(f"  ! 1st Edition row without a stamped scan, skipped: {c['name']}"); continue
        out.append(c)
    seen = {}     # label Holo / Non-Holo only where one set has both kinds of the same card (Dark Charizard 4 and 21)
    key = lambda c: (c["set"], re.sub(r"\s*\(?\d+\)?$", "", re.sub(r"\s*\(\d+\)", "", c["name"])))
    for c in out: seen.setdefault(key(c), set()).add(c["rarity"])
    for c in out:
        if len(seen[key(c)]) > 1 and int(c["year"]) <= 2003 and re.search("Rare", c["rarity"] or ""):
            c["finish"] = "Holo" if "Holo" in (c["rarity"] or "") else "Non-Holo"
        if c["reverse"]: c["finish"] = "Reverse Holo"
    global GUIDE_TOTAL; GUIDE_TOTAL = len(out)
    for c in out: c["set"] = re.sub(r"Promo Cards?$", "Promos", re.sub(r"^(ME\d*|SWSH\d*|SV\d*|SM|XY|BW|DP|HGSS)\s*[:-]\s*", "", c["set"]))
    out = sorted(out, key=lambda c: -c["price"])[:cap]
    for c in out:
        localize(c)
        if not c["ed"] and c["pid"] in STAMPED: unstamped(c)
    return sorted(out, key=lambda c: c["price"])

def build():
    C = {}
    allp = [c for c in candidates(POKE, min_price=15) if not re.search(r"Reverse|Staff|Prerelease|- (19|20)\d\d \(", c["name"])]
    C["poke-gainers"] = dict(tpl="split", accent="#9D5CFF", kicker="30-DAY GAINERS", hook=["BIGGEST", "POKÉMON", "GAINERS"],
        sub=f"This month · {stamp(30)}", cards=top_up(allp), end=["WHICH ONE", "DID YOU", "SELL EARLY?"], game="Pokémon")
    C["poke-drops"] = dict(tpl="terminal", accent="#9D5CFF", kicker="30-DAY DROPS", hook=["POKÉMON", "CARDS", "CRASHING"],
        sub=f"Biggest drops · {stamp(30)}", cards=top_dn(allp), end=["BUY THE DIP", "OR STAY", "AWAY?"], game="Pokémon")
    s151 = candidates(POKE, gids=set(gid_by_name(POKE, "SV: Scarlet & Violet 151")), min_price=15)
    C["151-movers"] = dict(tpl="hero", accent="#9D5CFF", kicker="151 · THIS MONTH", hook=["TOP 151", "MOVERS", "THIS MONTH"],
        sub=f"Scarlet & Violet 151 · {stamp(30)}", cards=top_abs(s151), end=["WHICH 151", "CARD ARE YOU", "CHASING?"], game="Pokémon")
    dr = candidates(POKE, gids=set(gid_by_name(POKE, "SV10: Destined Rivals")), min_price=15)
    C["destined-rivals"] = dict(tpl="race", accent="#9D5CFF", kicker="DESTINED RIVALS", hook=["DESTINED", "RIVALS", "MOVERS"],
        sub=f"30-day race · {stamp(30)}", cards=top_abs(dr), end=["WHO WINS", "NEXT", "MONTH?"], game="Pokémon")
    gg = candidates(POKE, name=r"\bgengar\b", min_price=10, liquid=5)
    C["gengar-movers"] = dict(tpl="spotlight", accent="#9D5CFF", kicker="GENGAR WATCH", hook=["BIGGEST", "GENGAR", "MOVERS"],
        sub=f"Every Gengar card · {stamp(30)}", cards=top_abs(gg), end=["WHICH", "GENGAR", "IS YOUR GRAIL?"], game="Pokémon")
    mt = candidates(POKE, name=r"\bmewtwo\b", min_price=10, liquid=5)
    C["mewtwo-movers"] = dict(tpl="split", accent="#9D5CFF", kicker="MEWTWO WATCH", hook=["BIGGEST", "MEWTWO", "MOVERS"],
        sub=f"Every Mewtwo card · {stamp(30)}", cards=top_abs(mt), end=["WHICH", "MEWTWO", "IS YOUR GRAIL?"], game="Pokémon")
    pe = candidates(POKE, gids=set(gid_by_name(POKE, "SV: Prismatic Evolutions")), min_price=20)
    C["prismatic-top10"] = dict(tpl="grid", accent="#9D5CFF", kicker="PRISMATIC EVOLUTIONS", hook=["TOP 10", "MOST", "EXPENSIVE"],
        sub="Prismatic Evolutions · raw prices", cards=top_price(pe, 10), end=["WHICH ONE", "DID YOU", "PULL?"], game="Pokémon")
    fd = first_day(POKE, "ME04: Chaos Rising", 1)
    C["chaos-rising-day1"] = dict(tpl="thennow", accent="#9D5CFF", kicker="RELEASE DAY VS NOW", hook=["1ST DAY", "PRICE VS", "TODAY"],
        sub="Chaos Rising chase", cards=fd, end=["BUY AT", "RELEASE OR", "WAIT?"], game="Pokémon")
    op = [c for c in candidates(OP, min_price=12) if not re.search(r"Treasure|Prize|Promo|Championship|Judge|Winner|Pre-Release|Store|Manga|SP\b", c["name"])]
    C["one-piece-movers"] = dict(tpl="poster", accent="#9D5CFF", kicker="ONE PIECE TCG", hook=["ONE PIECE", "BIGGEST", "MOVERS"],
        sub=f"This month · {stamp(30)}", cards=top_up(op), end=["WHO'S", "YOUR", "CAPTAIN?"], game="One Piece")
    ms = candidates(MTG, gids=set(gid_by_name(MTG, "Marvel Super Heroes")), min_price=5)
    C["marvel-movers"] = dict(tpl="poster", accent="#9D5CFF", kicker="MARVEL SUPER HEROES", hook=["MARVEL", "CARDS", "MOVING"],
        sub=f"Magic: Marvel Super Heroes · {stamp(30)}", cards=top_abs(ms), end=["WHICH HERO", "ARE YOU", "HOLDING?"], game="Magic")
    db = [c for c in candidates(DBF, min_price=8) if not re.search(r"Energy Marker", c["name"])]
    C["dbz-fusion-movers"] = dict(tpl="hero", accent="#9D5CFF", kicker="DBS FUSION WORLD", hook=["DRAGON BALL", "FUSION WORLD", "MOVERS"],
        sub=f"This month · {stamp(30)}", cards=top_up(db), end=["WHICH ONE", "POWERS", "YOUR DECK?"], game="Dragon Ball")
    mg = candidates(MTG, min_price=20)
    C["magic-movers"] = dict(tpl="terminal", accent="#9D5CFF", kicker="MAGIC: THE GATHERING", hook=["MAGIC", "CARDS", "SPIKING"],
        sub=f"This month · {stamp(30)}", cards=top_up(mg), end=["WHAT'S", "SPIKING", "NEXT?"], game="Magic")
    for key, groups, nm, era, ac, dtag in SETS:
        cards = set_top(groups, 12, dtag)
        C[key] = dict(tpl="top12", accent=ac, kicker=era, setname=nm, hook=["TOP 12", "MOST", "EXPENSIVE"],
            sub=f"{nm.title()} · raw prices", cards=cards, end=["WHICH ONE", "IS YOUR", "GRAIL?"], game="Pokémon")
    C["gold-stars"] = dict(tpl="top12", accent="#9D5CFF", kicker="VINTAGE · 2004-2007", setname="GOLD STARS", hook=["TOP 12", "MOST", "EXPENSIVE"],
        sub="Gold Star cards · ungraded eBay prices", cards=gold_stars(), src="pc", asof=GOLD_STAR_ASOF, end=["WHICH ONE", "IS YOUR", "GRAIL?"], game="Pokémon")
    return C

# Vintage WOTC scans on TCGplayer: one photo per card, shared by both editions. These pids' photos
# show the 1st Edition stamp (value = stamp centre: x in 1/1000 of card width, y as a share of height; found by
# template-matching the stamp, Gym cards sit higher than Base/Neo).
# Unlimited entries use a copy with the stamp painted out; 1st Edition entries keep the original.
STAMPED = {83861: (78, .550), 88777: (77, .470), 106999: (93, .550), 84572: (75, .551), 84573: (72, .552), 89163: (78, .549),
           86903: (78, .549), 86904: (78, .549), 107005: (95, .551), 89167: (77, .550), 90137: (85, .551)}
NOSTAMP = {90142, 42382, 42347, 42479, 42445}       # checked by eye: photo has no stamp
FIRST_ED_ERA = r"Shadowless|^Jungle|^Fossil|^Team Rocket$|^Gym|^Neo"

def unstamped(c):
    """Unlimited copy of a stamped vintage scan: paints the 1st Edition stamp out."""
    import cv2, numpy as np
    src = IMG / f"3-{c['pid']}.jpg"; out = IMG / "unl" / src.name; out.parent.mkdir(exist_ok=True)
    if not out.exists():
        im = cv2.imread(str(src)); h, w = im.shape[:2]; m = np.zeros((h, w), np.uint8)
        sx, sy = STAMPED[c["pid"]]
        cv2.ellipse(m, (int(sx / 1000 * w), int(sy * h) - 2), (int(.047 * w), int(.034 * h)), 0, 0, 360, 255, -1)
        cv2.imwrite(str(out), cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA), [cv2.IMWRITE_JPEG_QUALITY, 95])
    c["imgl"] = f"img/unl/{out.name}"

GUIDE_SKIP = r"Jumbo|World Championship|Prize Pack|Trick or Trade|Deck Exclusives|Professor Program|Miscellaneous|Blister Exclusives|Alternate Art Promos"
# Sets where the reverse holo is its own collectible (often worth more than the holo): Legendary Collection's
# "fireworks" reverses and the e-Card sets. Elsewhere reverse holos are left out of the guides.
REVERSE_SETS = r"^Legendary Collection$|^Expedition$|^Aquapolis$|^Skyridge$"

def price_guide(poke, recent=30, cap=48, min_price=0.25, lookback=365, min_days=3):
    """Every English printing of one Pokemon (one entry per product + edition), latest raw price,
    sorted cheapest -> most expensive. Keeps the `cap` most valuable when there are more.
    Vintage cards trade rarely, so a card counts if it has a price on `min_days`+ days in the last `lookback`
    days; `sold` holds the date of that price when it is older than `recent` days."""
    last = days()[-1]; cut = (date.fromisoformat(last) - timedelta(days=recent)).isoformat()
    lcut = (date.fromisoformat(last) - timedelta(days=lookback)).isoformat()
    rx = re.compile(rf"^(?:Dark |Light |Shining |Radiant |Detective |[A-Z][a-z]+'?s )?{poke}(?![a-z])(?!.*&)", re.I)
    ds = [d for d in days() if d >= cut]; lds = [d for d in days() if d >= lcut]; gi = group_index(POKE); pids = {}
    for gid, g in gi.items():
        if re.search(GUIDE_SKIP, g["name"]): continue
        for pid, pr in prod(POKE, gid).items():
            if not pr["sealed"] and rx.search(pr["name"]) and not re.search(r"Oversized|Jumbo|Code Card", pr["fullname"]): pids[pid] = (g, pr)
    best, count = {}, {}
    for d in reversed(lds):
        for k, v in day(d).items():
            c, pid, sub = meta(k)
            if c != POKE or pid not in pids or not v: continue
            if "Reverse" in sub and not re.search(REVERSE_SETS, pids[pid][0]["name"]): continue
            ed = "1st Edition" if sub.startswith("1st") else "Reverse" if "Reverse" in sub else ""
            count[k] = count.get(k, 0) + 1
            if (pid, ed, sub) not in best: best[(pid, ed, sub)] = (k, v, d)
    rows = {}
    for (pid, ed, sub), (k, v, d) in best.items():
        if count[k] < min_days: continue
        rk = (pid, ed)
        pref = 0 if "Holofoil" in sub else 1
        if rk in rows and rows[rk][0] <= pref: continue
        rows[rk] = (pref, k, v, sub, d)
    out = []
    for (pid, ed), (_, k, v, sub, d) in rows.items():
        g, pr = pids[pid]
        if v < min_price: continue
        out.append(dict(key=k, pid=pid, cat=POKE, name=clean(pr["fullname"]), set=set_name(g["name"]), year=g["publishedOn"][:4],
                        num=pr["num"], rarity=pr["rarity"], img=pr["img"], price=round(v, 2), ed=("1st Edition" if ed == "1st Edition" else ""),
                        reverse=ed == "Reverse", sold=(None if d >= cut else d)))
    # 1st Edition rows: keep only when the photo shows the stamp and the price holds up
    # (steady over the window and above the unlimited copy; TCGplayer 1st Ed vintage data is thin).
    unl = {c["pid"]: c["price"] for c in out if not c["ed"] and not c["reverse"]}
    def solid(c):
        if not c["ed"]: return True
        seen = sum(1 for d in ds if day(d).get(c["key"]))
        return c["pid"] in STAMPED and c["pid"] in unl and c["price"] > unl[c["pid"]] and seen >= len(ds) * .66
    out = [c for c in out if solid(c)]
    for c in out:
        g, _ = pids[c["pid"]]
        if re.search(FIRST_ED_ERA, g["name"]) and c["pid"] not in set(STAMPED) | NOSTAMP:
            print(f"  ! check the scan for a 1st Edition stamp: {c['name']} ({g['name']}, pid {c['pid']})")
    # same card name twice in one set (e.g. Dark Charizard 4/82 holo and 21/82 non-holo): say which is which
    seen = {}
    for c in out: seen.setdefault((c["set"], re.sub(r"\s*\(\d+\)", "", c["name"])), set()).add(c["pid"])
    for c in out:
        if len(seen[(c["set"], re.sub(r"\s*\(\d+\)", "", c["name"]))]) > 1:
            if int(c["year"]) <= 2003 and re.search("Rare", c["rarity"] or ""): c["finish"] = "Holo" if "Holo" in (c["rarity"] or "") else "Non-Holo"
    for c in out:
        if c["reverse"]: c["finish"] = "Reverse Holo"
    # Gold Stars: TCGplayer data is too thin, so use the PriceCharting price (as the Gold Star posts do)
    # and add any Gold Star the TCGplayer window missed (e.g. POP 5 Umbreon Star).
    have = {c["pid"] for c in out}
    for gid, g in gi.items():
        if not re.search(r"^EX |^POP Series 5$", g["name"]): continue
        for pid, pr in prod(POKE, gid).items():
            base = re.sub(r"\s*Star\b.*", "", pr["name"]).strip()
            if pr["rarity"] == "Ultra Rare" and re.search(r"\bStar\b", pr["name"]) and base.lower() == poke.lower() and pid not in have:
                out.append(dict(key=f"{POKE}/{pid}/Holofoil", pid=pid, cat=POKE, name=clean(pr["fullname"]), set=set_name(g["name"]),
                                year=("2007" if g["name"] == "POP Series 5" else g["publishedOn"][:4]), num=pr["num"], rarity=pr["rarity"],
                                img=pr["img"], price=0, ed="", reverse=False, sold=None))
    for c in out:
        base = re.sub(r"\s*Star\b.*", "", c["name"]).strip()
        if re.search(r"\bStar\b", c["name"]) and c["rarity"] == "Ultra Rare" and base in GOLD_STAR_PC:
            c["price"], c["sold"] = GOLD_STAR_PC[base], None
            if "POP" in c["set"]: c["year"] = "2007"
    global GUIDE_TOTAL; GUIDE_TOTAL = len(out)
    for c in out: c["set"] = re.sub(r"Promo Cards?$", "Promos", re.sub(r"^(SWSH|SM|XY|SV|BW|DP|HGSS|ME): ", "", c["set"]))
    out = sorted(out, key=lambda c: -c["price"])[:cap]
    for c in out:
        localize(c)
        if not c["ed"] and c["pid"] in STAMPED: unstamped(c)
    return sorted(out, key=lambda c: c["price"])

if __name__ == "__main__":
    C = build()
    only = sys.argv[1:]
    for k, v in C.items():
        if only and k not in only: continue
        v["key"] = k; v["asof"] = v.get("asof") or days()[-1]
        (OUTD / f"{k}.json").write_text(json.dumps(v, indent=1))
        print(k, v["tpl"], [(c["name"], c.get("chg"), c["price"]) for c in v["cards"]][:5], flush=True)
