# Card Movers · Reel Hub

Dark, animated 9:16 price-mover reels for Pokémon, One Piece, Magic (incl. Marvel Super Heroes) and Dragon Ball Super Fusion World, built from public TCGplayer market prices. The hub (GitHub Pages, `docs/`) lets anyone watch each reel, save it to their phone and copy the caption.

## Refresh (weekly or monthly)

```bash
python3 tcg.py sync          # daily price archives from tcgcsv.com (last 35 days + weekly back to ~4 months)
python3 concepts.py          # pick the movers for every concept -> data/concepts/*.json
python3 make_reels.py        # render 4K (2160x3840) 30fps H.264 reels -> site/reels/ (slow: ~1 hr for all)
python3 build_site.py        # assemble docs/ (hub page, videos, captions)
```

Preview frames without a full render: `python3 make_reels.py gengar-movers --preview` (stills in `work/`).

## Concepts and templates

| Reel | Template |
|---|---|
| Biggest Pokémon gainers (30 days) | Split Chart |
| Top 151 movers | Hero Stamp |
| Biggest Gengar movers | 3D Spotlight |
| Prismatic Evolutions top 10 most expensive | Top 10 Grid |
| Chaos Rising: 1st day price vs today | Release vs Now |
| Destined Rivals movers | Line Race |
| Pokémon cards crashing (30-day drops) | Ticker Terminal |
| Biggest Mewtwo movers | Split Chart |
| One Piece biggest movers | Comic Poster |
| Marvel cards moving (Magic: Marvel Super Heroes) | Comic Poster |
| Dragon Ball Fusion World movers | Hero Stamp |
| Magic cards spiking | Ticker Terminal |

Add a concept in `concepts.py` `build()`: pick a game, set (`gid_by_name`) or name regex, a template and the hook text.

## Data notes

- Prices are raw (ungraded) TCGplayer market prices from the free tcgcsv.com daily archives.
- A change compares 7-day median prices at each end of the window and needs 20+ daily prices, so one odd sale doesn't create a fake mover.
- Card art: TCGplayer product images; One Piece uses Bandai's official card list art (stamped "SAMPLE" by Bandai).
- Export: 4K 2160x3840 (layout is 1080x1920 rendered at 2x), 30 fps, H.264 High@5.1, CRF 15 capped at 24 Mbps, no grain layer, silent AAC track, text inside the Reels safe zone (top 270px, bottom 670px, 65px sides). No audio: add a trending sound in the app.
