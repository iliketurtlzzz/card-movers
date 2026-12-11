"""Hand-written post captions (build_site.py adds the hashtags).

Voice: a 35-year-old collector talking to friends. Short, direct, a joke where it fits.
No price-source line, no "not financial advice". No em dashes.
Carousel captions can use {lo} and {hi} (cheapest and priciest card on the slides).
A post with no entry here gets the short default caption from build_site.py.
"""

CAPTIONS = {
    # ---------- carousels ----------
    "guide-gold-stars": """Every English Gold Star, ranked by price ⭐

Cheapest one is {lo}. The Rayquaza is {hi}, which is a used Civic with a holo on it.

Which one are you hunting? 👇""",

    "guide-lugia": """Every Lugia, cheapest to grail 🌊

Starts at {lo}. Ends at {hi} for the Aquapolis one. Big range for a bird that lives in the ocean.

Which one's in your binder? 👇""",

    "guide-mewtwo": """The 48 most valuable Mewtwo cards 🧬

{lo} to {hi}. The grail is a Legendary Collection reverse holo, so check your old binders. Twice.

Which one's your grail? 👇""",

    "guide-umbreon": """The cost of collecting Umbreon 🌙

{lo} to {hi}. The Gold Star sits at the top and laughs at all of us.

Which one do you actually own? 👇""",

    "guide-charizard": """Every Charizard worth caring about, ranked 🔥

{lo} to {hi}. Your childhood binder is either a gold mine or a crime scene.

Which one's your grail? 👇""",

    # ---------- reels ----------
    "gold-stars": """Top 12 most expensive Gold Stars ⭐

#1 is a $12,252 Rayquaza. That's not a card, that's a down payment.

Which one's your grail? 👇""",

    "set-evolutions": """XY Evolutions top 12 💸

The set everyone slept on in 2016. M Charizard EX full art leads at $103.

Did you rip any of these? 👇""",

    "set-hidden-fates": """Hidden Fates top 12 ✨

Shiny Charizard GX at $788. Somewhere a kid traded one for a Squirtle.

Pulled any of these? 👇""",

    "set-evolving-skies": """Evolving Skies top 12 🌌

Umbreon VMAX alt art at $2,100. The Moonbreon tax is real.

Which one did you pull? 👇""",

    "set-surging-sparks": """Surging Sparks top 12 ⚡

Pikachu ex runs the set at $210. Of course it does.

Which one did you pull? 👇""",

    "set-delta-reign": """Delta Reign top 12 🐉

Mega Rayquaza ex owns the top two spots. $280 for the big one.

What did you pull? 👇""",

    "prismatic-top10": """Prismatic Evolutions top 10 🌈

Umbreon ex at $1,046. Every Eeveelution made the list, plus one Roaring Moon that snuck in.

Which one did you pull? 👇""",

    "chaos-rising-day1": """Mega Greninja ex: $506 on release day. $126 now 📉

75% gone since release. Patience is the cheapest card in the hobby.

Buying day one next time or waiting? 👇""",

    "destined-rivals": """Destined Rivals this month 📊

Ethan's Ho-Oh ex slid 13% to $110. Typhlosion was the only one going up.

Buy the dip or wait it out? 👇""",

    "poke-drops": """Pokémon cards getting cooked this month 📉

30th Celebration promos down as much as 59%. Hype giveth, hype taketh away.

Buying the dip? 👇""",

    "mewtwo-movers": """Biggest Mewtwo movers 🧬

The SM promo Mewtwo jumped 76% to $56. Nobody saw that coming. Including me.

Which Mewtwo is your grail? 👇""",

    "one-piece-movers": """One Piece movers this month 🏴‍☠️

Vivi foil up 169%. Heroines Edition is cooking.

Which one are you holding? 👇""",

    "dbz-fusion-movers": """Fusion World movers 🐉

Cell up 49%. Future Trunks alt art sitting at $111.

Who's in your deck? 👇""",

    "magic-movers": """Magic cards spiking 📈

Star Trek cards up 316%. Did not have that on my bingo card.

What spikes next? 👇""",

    # ---------- already posted (kept for reuse) ----------
    "set-base": """Base Set top 12 💸

Charizard still the king at $961. Clefairy at $53 is the plot twist.

Which one did you have as a kid? 👇""",

    "set-neo-genesis": """Neo Genesis top 12, 1st Edition only 💸

Lugia at $1,300. Typhlosion right behind it at $600.

Which one did you have as a kid? 👇""",

    "151-movers": """151 movers this month 📊

Charizard ex down 19%. Mew ex up 16%. The original 151 still can't sit still.

Which 151 card are you chasing? 👇""",

    "gengar-movers": """Biggest Gengar movers 👻

Fossil Gengar up 23% to $57. Spooky.

Which Gengar is your grail? 👇""",

    "marvel-movers": """Marvel cards moving 📈

Ultron up 39%. Bruce Banner down 33%. Hulk would be upset.

Which hero are you holding? 👇""",

    "poke-gainers": """Biggest Pokémon gainers this month 📈

Mega Kangaskhan ex up 77%. Pidgeotto up 71%. Yes, Pidgeotto.

Which one did you sell too early? 👇""",
}
