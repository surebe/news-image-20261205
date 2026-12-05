# The World Today — Saturday, 5 December 2026

[![Competition](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![Rank](https://make.fun/badge/news-image-20261205/surebe/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![Reward](https://make.fun/badge/news-image-20261205/surebe/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205)

Entry for the make.fun bounty
[**Sum up 5 December's world news in one image**](https://make.fun/bounty/news-image-20261205).

`main.py` (Python 3, Pillow only) renders a single 1024×1024 page —
**THE WORLD TODAY** — that sums up the world's news of **Saturday
5 December 2026**:

- a timeline strip of the day;
- three big pictured stories with red number banners;
- ten smaller pictured stories — every pictured card carrying a
  sourcing status chip (CONFIRMED / OFFICIAL / REPORTED / CLAIM, the
  system documented in `STORIES.md`) and a data or diagram element
  built from that day's verified numbers;
- a dotted world map with pins numbered to match the thirteen
  pictured stories, a day-in-numbers panel, and a still-to-come box;
- a numbered **ALSO ON SATURDAY** list for stories 14–31 and a
  **DATE CHECK** footer naming the stories checked and left out as not
  5 December's.

Every scene is drawn in code with Pillow primitives — one bold flat
icon per card, sized so each story still reads when the page is shrunk
to about 300 pixels across. The page writes only
`$MAKEFUN_OUTPUT_DIR/entry.png`, is fully deterministic (two runs are
byte-identical), and falls back to the bundled `entry.png` if Pillow is
unavailable in the runner.

All 31 stories, their sources and the figures used are listed in
[`STORIES.md`](STORIES.md).

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png
```
