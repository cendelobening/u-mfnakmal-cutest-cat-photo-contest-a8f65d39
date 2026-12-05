[![make.fun · u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/cendelobening/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/cendelobening/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

# Cutest Cat Photo Contest

Entry for the [Cutest Cat Photo Contest](https://make.fun/c/u-mfnakmal-cutest-cat-photo-contest-a8f65d39) bounty on make.fun.

## What it does

`main.py` (Python 3 standard library only — no Pillow, no numpy, no network)
paints a portrait of a fluffy orange tabby kitten with huge round amber eyes,
a tiny pink nose and a little tongue peeking out, sitting in a sunny window
with a red yarn ball beside its paws, and writes it to `/output/entry.png`
(1024×1024 PNG).

The picture is drawn at runtime with a small built-in software rasterizer:
layered ellipses and polygons, soft radial light, and hundreds of tiny fur
strokes — no image assets are shipped.

## Run

```sh
python3 main.py
# writes /output/entry.png (or: python3 main.py /path/to/entry.png)
```

## Files

- `main.py` — the entrypoint; draws the portrait and encodes the PNG
- `LICENSE` — MIT
- `.makefun/owner.json` — make.fun claim file
