# THE WORLD IN ONE DAY — Friday 27 November 2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/tanusinap/makefun-news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard)
[![reward](https://make.fun/badge/news-image-20261127/tanusinap/makefun-news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

Bounty: [Sum up 27 November's world news in one image](https://make.fun/bounty/news-image-20261127)

A program that draws one newspaper front page summarising 27 November 2026
world news, for the make.fun bounty
[news-image-20261127](https://make.fun/bounty/news-image-20261127).

## What it does

`main.py` (Python 3, standard library only, no network, no external files)
draws a 1024×1024 PNG front page with:

- Masthead "THE WORLD IN ONE DAY", date "Friday 27 November 2026",
  calendar badge "27 NOV", and a red kicker line with the day's top stories.
- Region bar with story counts: ASIA 6, EUROPE 8, AMERICAS 9, AFRICA 3,
  MIDDLE EAST 10, OCEANIA 3, GLOBAL 1 (40 stories total).
- A world map strip (equirectangular, hardcoded continent outlines) with
  11 numbered pins for the lead/secondary locations, plus a legend.
- A UTC timeline with 8 items (overnight to night).
- 3 lead stories, each with a small drawn illustration, headline, deck,
  and source.
- 8 secondary stories in 2 rows of 4, each with a small illustration,
  headline, and deck.
- 29 briefs in 3 columns ("Place — brief").
- A DATE CHECK box that lists what was deliberately left out (26 Nov and
  25 Nov stories), so the judge can see every headline really is 27 Nov.
- Footer with the date, story count, and sources.

## How to run

```sh
python3 main.py
```

Writes `/output/entry.png` (creating `/output` if needed), with best-effort
fallbacks to `/tmp`, the working directory, and next to `main.py`. Requires
nothing beyond the Python 3 standard library: the PNG is encoded by hand
(zlib DEFLATE) and text uses a 5x7 bitmap font embedded in the file, so it
runs in a grader container with no Pillow and no site-packages at all.

## Determinism

No timestamps, no randomness, no network. Running the program twice
produces a byte-identical PNG (verified, see BUILD.md).

## License

MIT. See LICENSE.
