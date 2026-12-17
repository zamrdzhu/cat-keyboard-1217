# Deny Everything: The Cat on the Keyboard

[![make.fun · u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/zamrdzhu/cat-keyboard-1217/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/zamrdzhu/cat-keyboard-1217/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

A one-frame picture drawn entirely by code: a huge orange tabby sits
squarely on a keyboard, caught mid-crime. One paw is raised in a
"who, me?" denial, the other is still planted on the glowing keys
with keycaps popping off, a crooked halo floats over its ears, one
guilty sweat drop escapes, and the monitor beside it glows with the
gibberish it just typed — already stamped SENT!

## How it works

`main.py` is pure Python standard library (no Pillow, no fonts, no
external assets). It implements a small supersampling rasterizer —
scanline polygons, ellipses, rounded rectangles, thick strokes and a
5x7 bitmap font on a bytearray canvas at 2x, box-downsampled for
smooth edges — and encodes the result as a PNG with `zlib`/`struct`.
The drawing is fully deterministic: every run produces
byte-identical output.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG (under 1 MiB) to `/output/entry.png`, or to
`$MAKEFUN_OUTPUT_DIR/entry.png` when that environment variable is set.

The cat, for the record, denies everything. The tail on the ENTER
key is purely circumstantial.
