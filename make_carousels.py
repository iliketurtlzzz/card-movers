#!/usr/bin/env python3
"""Price-guide carousels: every English printing of one Pokemon, cheapest -> grail, 4 per slide.

Slides are 4:5 (Instagram's tallest feed ratio), laid out at 1080x1350 and exported at 1.5x as
1620x2025 JPEG q95: sharper than Instagram's 1080 width, small enough to keep the Pages site under 1 GB.

  python3 make_carousels.py                 -> every guide in GUIDES
  python3 make_carousels.py umbreon --preview  -> 1x slides into work/
"""
import json, re, shutil, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import concepts

R = Path(__file__).parent
SITE = R / "site"; OUT = SITE / "carousels"; OUT.mkdir(parents=True, exist_ok=True)
CON = R / "data" / "carousels"; CON.mkdir(parents=True, exist_ok=True)
WORK = R / "work"
TPL = (R / "carousel.html").read_text()
SCALE = 1.5
GUIDES = ["Umbreon", "Lugia", "Charizard", "Mewtwo"]

def label(c):
    tags = [t for t in re.findall(r"\(([^)]*)\)", c["name"]) if not re.fullmatch(r"[A-Za-z]{0,3}\d+[a-z]?", t)]
    base = re.sub(r"\s*\([^)]*\)", "", c["name"]).strip()
    base = re.sub(r"\bStar\b", "★", base)
    tags += re.findall(r"\[([^\]]*)\]", base); base = re.sub(r"\s*\[[^\]]*\]", "", base)
    base = re.sub(r"\s+-\s+\S+$", "", base)              # "Charizard - SWSH066" -> "Charizard" (number shown after)
    if c.get("finish"): tags.append(c["finish"])
    return base + (" · " + " · ".join(tags) if tags else "") + (f" · #{c['num'].split('/')[0]}" if c.get("num") else "")

# guides priced from a PriceCharting table instead of TCGplayer (TCGplayer vintage data is too thin)
PC_GUIDES = {"Charizard": ("pc_charizard.txt", r"^(?:Dark |Shining |Blaine'?s |Mega |M |Special Delivery )?Charizard(?![a-z])(?!.*&)")}

def build(poke):
    pc = PC_GUIDES.get(poke)
    cards = concepts.pc_guide(*pc) if pc else concepts.price_guide(poke)
    for c in cards: c["label"] = label(c)
    D = dict(key=f"guide-{poke.lower()}", poke=poke, asof=concepts.days()[-1], cards=cards, total=concepts.GUIDE_TOTAL, game="Pokémon")
    if pc: D.update(asof=concepts.PC_ASOF, count=f"THE {len(cards)} MOST VALUABLE ENGLISH CARDS", src="UNGRADED EBAY SALES<br>PRICECHARTING",
                    foot="Ungraded prices: average recent eBay sales, via PriceCharting, as of")
    (CON / f"{D['key']}.json").write_text(json.dumps(D, indent=1))
    return D

def build_gold_stars():
    cards = concepts.gold_star_guide()
    D = dict(key="guide-gold-stars", poke="Gold Star", title="GOLD STARS", head="GOLD STAR PRICE GUIDE",
             count="ALL 27 ENGLISH GOLD STARS + 1 REPRINT", asof=concepts.GOLD_STAR_ASOF, cards=cards, total=len(cards),
             src="UNGRADED EBAY SALES<br>PRICECHARTING", foot="Ungraded prices: average recent eBay sales, via PriceCharting, as of", game="Pokémon")
    (CON / f"{D['key']}.json").write_text(json.dumps(D, indent=1))
    return D

def render(D, preview=False):
    f = SITE / f"_car-{D['key']}.html"; f.write_text(TPL.replace("__DATA__", json.dumps(D)))
    dest = WORK if preview else OUT / D["key"]
    if not preview: shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1 if preview else SCALE)
        pg.goto(f.as_uri()); pg.wait_for_load_state("networkidle"); pg.evaluate("document.fonts.ready")
        n = pg.evaluate("TOTAL")
        for i in range(n):
            pg.evaluate(f"show({i})"); pg.wait_for_timeout(250)
            name = f"{D['key']}-{i+1:02d}.jpg" if preview else f"{i+1:02d}.jpg"
            pg.screenshot(path=str(dest / name), type="jpeg", quality=95, timeout=120000)
        b.close()
    f.unlink()
    print(D["key"], n, "slides", flush=True)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for poke in [g for g in GUIDES if not args or g.lower() in [a.lower() for a in args]]:
        render(build(poke), preview="--preview" in sys.argv)
    if not args or "gold-stars" in [a.lower() for a in args]:
        render(build_gold_stars(), preview="--preview" in sys.argv)
