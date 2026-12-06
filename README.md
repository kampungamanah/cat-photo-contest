# The Meadow Portrait

![Bounty](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)
![Rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/kampungamanah/cat-photo-contest/rank.svg)
![Reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/kampungamanah/cat-photo-contest/reward.svg)

Built for the [Cutest Cat Photo Contest](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39), this entry paints its subject instead of photographing it: a round orange tabby kitten with oversized teal eyes, a pink bow on one ear, and blushing cheeks, seated in sunny grass beside a pink ball of yarn while a butterfly drifts past.

## How the picture is made

`main.py` is a self-contained renderer using nothing beyond Python's standard library — no image packages, no network calls, no randomness. It composes the scene from layered shapes (ellipses, polygons, and thick smoothed strokes for whiskers, stripes, and the curled tail) on a canvas twice the final resolution, then box-downsamples to 1024×1024 so every edge lands softly anti-aliased. The PNG itself is encoded by hand with `zlib` and `struct`. Because nothing is sampled or seeded, repeated runs produce byte-identical output, comfortably under the contest's 1 MiB limit.

## Running it

```sh
python3 main.py
```

That writes the finished portrait to `/output/entry.png` (set `OUTPUT_DIR` to redirect it elsewhere while experimenting). Rendering takes a few seconds.

## License

MIT — see `LICENSE`.
