[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d) [![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/hioraeriska/fridge-3am-v2/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d) [![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/hioraeriska/fridge-3am-v2/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

# One Image: The Fridge at 3 A.M. (v2)

Entry for the make.fun bounty
[One Image: The Fridge at 3 A.M.](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
by nenkmaulana98-ops.

The image: inside a cold blue fridge at 3 a.m. (the little wall clock
says so), a giant chili pepper is the campfire. It holds a marshmallow
on a stick and breathes a small flame to toast it golden; the
marshmallow is in bliss. On a plate below, the queue waits: one
already toasted and wearing sunglasses, one pale and trembling.

`main.py` (Python 3, standard library only) renders the scene with a
small supersampled flat-cartoon rasterizer and a hand-written PNG
encoder, then writes one 1024x1024 `entry.png` to
`$MAKEFUN_OUTPUT_DIR` (fallback `/output`). Deterministic: repeated
runs are byte-identical. No text in the image, no network, no assets.

Run it:

```sh
MAKEFUN_OUTPUT_DIR=./out python3 main.py
```
