#!/usr/bin/env python3
"""Assemble docs/ (GitHub Pages) from hub/index.html + rendered reels + concept data (captions)."""
import json, shutil, subprocess
from pathlib import Path

R = Path(__file__).parent
DOCS = R / "docs"; (DOCS / "reels").mkdir(parents=True, exist_ok=True); (DOCS / "data").mkdir(exist_ok=True)
REELS = R / "site" / "reels"
ARCH = R / "posted-site"; (ARCH / "reels").mkdir(parents=True, exist_ok=True)   # repo iliketurtlzzz/card-movers-posted: posted reels live here (keeps the main Pages site under 1 GB)
CON = R / "data" / "concepts"
TPL = {"split": "Split Chart", "terminal": "Ticker Terminal", "hero": "Hero Stamp", "race": "Line Race",
       "spotlight": "3D Spotlight", "grid": "Top 10 Grid", "thennow": "Release vs Now", "poster": "Comic Poster", "top12": "Set Top 12"}
ORDER = ["gold-stars", "set-base", "set-neo-genesis", "set-evolutions", "set-hidden-fates", "set-evolving-skies", "set-surging-sparks", "set-delta-reign",
         "prismatic-top10", "chaos-rising-day1", "destined-rivals", "poke-drops", "mewtwo-movers", "one-piece-movers", "dbz-fusion-movers", "magic-movers"]
# not posted yet, but stored on the card-movers-posted site: the main site has to stay well under GitHub's
# 1 GB Pages limit (at ~940 MB its deploys timed out)
OVERFLOW = {"one-piece-movers", "dbz-fusion-movers", "magic-movers", "poke-drops", "mewtwo-movers", "set-hidden-fates"}
POSTED = {"poke-gainers", "151-movers", "gengar-movers", "marvel-movers", "set-base", "set-neo-genesis", "guide-charizard"}   # already posted: shown in the hub's "Already posted" section at the bottom
from captions import CAPTIONS
TAGS = {"Pokémon": "#pokemon #pokemoncards #pokemontcg #pokemoncollector #tcg",
        "One Piece": "#onepiece #onepiecetcg #onepiececardgame #optcg #tcg",
        "Magic": "#mtg #magicthegathering #mtgfinance #mtgcommunity #tcg",
        "Dragon Ball": "#dragonball #dbz #fusionworld #dbsfusionworld #tcg"}

def dur(f):
    out = subprocess.run([str(Path.home() / "video-tools/bin/ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip()
    return round(float(out)) if out else 0

def res(f):
    h = subprocess.run([str(Path.home() / "video-tools/bin/ffprobe"), "-v", "error", "-select_streams", "v", "-show_entries", "stream=height",
                        "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip()
    return "4K" if h and int(h) >= 3840 else "1080p"

def pct(v): return f"{'+' if v >= 0 else '−'}{abs(v):.1f}%"
def money(v): return f"${v:,.0f}" if v >= 100 else f"${v:,.2f}"

def title(D):
    return f"{D['setname'].title()}: Top 12 Most Expensive" if D["tpl"] == "top12" else " ".join(D["hook"]).title()

def final_caption(k, D, extra_tags="", lo=None, hi=None):
    """Hand-written caption from captions.py when there is one, else the short default. Hashtags appended."""
    tags = " ".join(TAGS.get(D["game"], "#tcg").split()[:4] + extra_tags.split())
    if k in CAPTIONS:
        txt = CAPTIONS[k].format(lo=lo, hi=hi) if lo is not None else CAPTIONS[k]
    else:
        cs = D["cards"]; top = max(cs, key=lambda c: c["price"])
        txt = f"{title(D)} 📈\n\nTop card: {top.get('short', top['name'])} at {money(top['price'])}.\n\n{' '.join(D.get('end', ['WHICH ONE', 'IS YOUR', 'GRAIL?'])).capitalize()} 👇"
    return txt + "\n\n" + tags

def caption(D):
    head = title(D)
    L = [head + (" 📉" if D["cards"] and all(c.get("chg", 0) < 0 for c in D["cards"]) and D["tpl"] != "top12" else " 📈"), ""]
    cards = D["cards"]
    if D["tpl"] == "thennow":
        c = cards[0]
        L.append(f"{c['name']} ({c['set']}): {money(c['day1'])} on release day → {money(c['price'])} today ({pct(c['chg_since'])}).")
    elif D["tpl"] in ("grid", "top12"):
        for i, c in enumerate(cards):
            nm = f"{c.get('short', c['name'])}" + (f" ({c['tag']})" if c.get("tag") else "")
            L.append(f"{i+1}. {nm} #{c['num']}: {money(c['price'])}")
    else:
        one_set = len({c["set"] for c in cards}) == 1
        for i, c in enumerate(cards):
            tag = f"#{c['num']}" if one_set and c.get("num") else c["set"]
            L.append(f"{i+1}. {c['name']} ({tag}) {pct(c['chg'])} → {money(c['price'])}")
    L += ["", f"{' '.join(D['end']).capitalize()} 👇", "",
          ("Ungraded prices: average recent eBay sales via PriceCharting, as of " + D["asof"] + "." if D.get("src") == "pc" else
           "Raw TCGplayer market prices as of " + D["asof"] + "." if D["tpl"] == "top12" else "Raw TCGplayer market prices, last 30 days.") + " Prices move fast: check before you buy or sell. Not financial advice.", "",
          TAGS.get(D["game"], "#tcg")]
    return "\n".join(L)

posts, asof = [], ""
for k in ORDER + sorted(p.stem for p in CON.glob("*.json") if p.stem not in ORDER):
    f = CON / f"{k}.json"; v = REELS / f"{k}.mp4"
    if not f.exists() or not v.exists() or not (REELS / f"{k}-cover.jpg").exists(): continue
    D = json.loads(f.read_text()); asof = max(asof, D["asof"])
    away = k in POSTED or k in OVERFLOW      # video lives on the card-movers-posted site
    vdst = (ARCH if away else DOCS) / "reels" / v.name; shutil.copy2(v, vdst)
    (DOCS if away else ARCH).joinpath("reels", v.name).unlink(missing_ok=True)
    shutil.copy2(REELS / f"{k}-cover.jpg", DOCS / "reels" / f"{k}-cover.jpg")
    posts.append(dict(key=k, title=title(D), sub=D["sub"], game=D["game"], template=TPL[D["tpl"]],
                      accent=D["accent"], video=(f"../card-movers-posted/reels/{k}.mp4" if away else f"reels/{k}.mp4"), res=res(v), mb=round(v.stat().st_size / 1048576), cover=f"reels/{k}-cover.jpg", dur=dur(v), caption=final_caption(k, D), posted=k in POSTED))
# price-guide carousels (make_carousels.py): 4:5 JPEG slides, newest first
CARS = R / "site" / "carousels"; CCON = R / "data" / "carousels"
EMO = {"Gold Star": "⭐", "Umbreon": "🌙", "Lugia": "🌊", "Charizard": "🔥", "Mewtwo": "🧬"}
cars = []
for f in sorted(CCON.glob("*.json")):
    D = json.loads(f.read_text()); k = D["key"]; src = CARS / k
    sl = sorted(src.glob("*.jpg")) if src.exists() else []
    if not sl: continue
    dst = DOCS / "carousels" / k; shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True)
    for x in sl: shutil.copy2(x, dst / x.name)
    cs, n, tot = D["cards"], len(D["cards"]), D.get("total", len(D["cards"]))
    m = lambda v: f"${v:,.0f}" if v >= 100 else f"${v:.2f}"
    if k == "guide-gold-stars":
        cap = "\n".join(["The cost of collecting every Gold Star ⭐", "",
            f"All 27 English Gold Star cards (plus the Celebrations Umbreon reprint), from {m(cs[0]['price'])} up to the {m(cs[-1]['price'])} Rayquaza grail.",
            "Which one is your dream card? 👇", "",
            f"Ungraded prices: average recent eBay sales via PriceCharting, as of {D['asof']}. Prices move fast: check before you buy or sell. Not financial advice.", "",
            TAGS["Pokémon"] + " #goldstar #goldstarpokemon"])
    else:
        pc = bool(D.get("src"))     # priced from PriceCharting (ungraded eBay sales) instead of TCGplayer
        cap = "\n".join([f"The cost of collecting {D['poke']} {EMO.get(D['poke'], '✨')}", "",
            (f"A price guide to the {n} most valuable English {D['poke']} cards, from {m(cs[0]['price'])} up to the {m(cs[-1]['price'])} grail." if pc else
             f"A raw price guide to {'the ' + str(n) + ' most valuable of ' + str(tot) if tot > n else 'all ' + str(n)} English {D['poke']} printings, from {m(cs[0]['price'])} up to the {m(cs[-1]['price'])} grail."),
            "Which one is your dream card? 👇", "",
            (f"Ungraded prices: average recent eBay sales via PriceCharting, as of {D['asof']}." if pc else f"Raw TCGplayer market prices as of {D['asof']}.")
            + " Prices move fast: check before you buy or sell. Not financial advice.", "",
            TAGS["Pokémon"] + f" #{D['poke'].lower().replace(' ', '')}"])
    cars.append(dict(key=k, kind="carousel", title=f"{D['poke']} Card Price Guide", sub=f"{n} {'cards' if D.get('count') else 'printings'} · {'eBay prices' if D.get('src') else 'raw prices'}", game=D["game"],
        template="Carousel", accent="#9D5CFF", cover=f"carousels/{k}/{sl[0].name}", slides=[f"carousels/{k}/{x.name}" for x in sl],
        res="4:5", mb=round(sum(x.stat().st_size for x in sl) / 1048576), dur=0,
        caption=final_caption(k, D, '#goldstar' if k == 'guide-gold-stars' else '#' + D['poke'].lower().replace(' ', ''), m(cs[0]['price']), m(cs[-1]['price'])), posted=k in POSTED))
posts = cars + posts
posts.sort(key=lambda p: p["posted"])
(DOCS / "data" / "posts.json").write_text(json.dumps(dict(asof=asof, posts=posts), indent=1))
shutil.copy2(R / "hub" / "index.html", DOCS / "index.html")
(DOCS / ".nojekyll").write_text("")
print(len(posts), "reels ->", DOCS)
