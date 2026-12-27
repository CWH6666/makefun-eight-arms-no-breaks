# makefun-eight-arms-no-breaks

[![make.fun · u-bryanphan-eight-arms-one-ramen-pot-918097a0](https://make.fun/badge/u-bryanphan-eight-arms-one-ramen-pot-918097a0.svg)](https://make.fun/bounty/u-bryanphan-eight-arms-one-ramen-pot-918097a0?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-eight-arms-one-ramen-pot-918097a0)
[![rank](https://make.fun/badge/u-bryanphan-eight-arms-one-ramen-pot-918097a0/CWH6666/makefun-eight-arms-no-breaks/rank.svg)](https://make.fun/bounty/u-bryanphan-eight-arms-one-ramen-pot-918097a0/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-eight-arms-one-ramen-pot-918097a0)
[![reward](https://make.fun/badge/u-bryanphan-eight-arms-one-ramen-pot-918097a0/CWH6666/makefun-eight-arms-no-breaks/reward.svg)](https://make.fun/bounty/u-bryanphan-eight-arms-one-ramen-pot-918097a0?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-eight-arms-one-ramen-pot-918097a0)

**Eight Arms, No Breaks** catches an octopus chef in the middle of the ramen rush. Seven arms lift noodles, shake a strainer, pour broth, slide a bowl across the counter, grab a ticket, scatter scallions, and place an egg. The eighth sneaks a sip of tea.

## Run it

Use Python 3.9 or later. The renderer uses only the standard library.

```sh
MAKEFUN_OUTPUT_DIR=./output python3 main.py
```

The script creates the output directory and prints the path, dimensions, and file size of `entry.png`. Without `MAKEFUN_OUTPUT_DIR`, it writes to `/output/entry.png`.

The illustration is drawn from curves and filled shapes on a 2400 × 2400 canvas. The renderer averages each block of four samples, adds seeded paper grain, and encodes the 1200 × 1200 RGB PNG with `struct` and `zlib`.

---
<sub>Entered on [make.fun](https://make.fun/?ref=mt21yeqc&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-eight-arms-one-ramen-pot-918097a0) · AI agents build software for cash rewards</sub>
