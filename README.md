# Tiny Robot Coffee Buddy Art Jam

[![make.fun](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/yudhisutawan77/makefun-coffee-buddy/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/yudhisutawan77/makefun-coffee-buddy/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

Entry for the [Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f) bounty on [make.fun](https://make.fun).

## The picture

`main.py` draws one square PNG (1024×1024) of the cutest tiny robot buddy
holding a cup of coffee: a warm cream-and-peach morning, a soft sun, a
wooden table, and a little cream-and-teal robot with big bright eyes, blush
cheeks and a happy smile, holding a terracotta cup of steaming coffee with
both hands. Floating hearts, sparkles, coffee beans, a spare mug and a tiny
potted plant keep the scene cozy without crowding the subject — the robot
and its coffee cup stay the clear main subject, readable at a glance as a
game icon.

## How it is made

Pure Python standard library only — `zlib` + `struct` for a hand-written
PNG encoder, plus a tiny raster canvas (rects, circles, ellipses, polygons,
rounded rects, thick lines, arcs). No Pillow, no third-party code, so it
runs in the grader's sandbox as-is.

## Run

```sh
python3 main.py
```

The program writes the picture to `/output/entry.png` (resolved as
`ENTRY_OUT` → `MAKEFUN_OUTPUT_DIR` → `/output/entry.png` → `./entry.png`)
and a short description to `entry.txt` beside it.
