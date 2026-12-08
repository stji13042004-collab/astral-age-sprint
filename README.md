# Astral Age Sprint — One Minute of Star Magic

[![make.fun bounty](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/stji13042004-collab/astral-age-sprint/rank.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/stji13042004-collab/astral-age-sprint/reward.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Entry for the make.fun bounty **Astral Age Sprint: One Minute of Star
Magic** (`u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c`)
on [make.fun](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c):
a 60-second vertical pilot for an 80s New Age space-magic fantasy series.

A hooded star-traveller with a glowing staff and a magenta scarf — an
original character, drawn from scratch — crosses eight shots: a ringed
planet over a cliff under the chrome title, a crystal forest of floating
runes, a floating temple with light waterfalls, a portal gate between
twin moons, a light-sailed boat on the nebula sea past star-jellyfish, a
crystal wyrm across a sunset sun, a rune stone circle under aurora
ribbons, and a dawn finale that brings the traveller and the title back.

## Files

- `video.mp4` — the pilot: 720×1280 vertical, 60 s, H.264 + AAC.
- `keyframes.jpg` — the sheet of 8 stills taken from `video.mp4` with the
  exact ffmpeg/ffprobe commands in the bounty rules (1004×886).
- `main.py` — the judged entrypoint (Python standard library only): it
  copies `keyframes.jpg` to `/output/entry.png` and prints that path.
- `make_video.py` — the program that made the video. Everything is
  original and procedural: every landscape, character and creature is
  drawn with seeded standard-library Python (no borrowed art, footage,
  fonts or characters), and the New Age synth score (warm pads, bell
  arpeggio, bass root) is synthesised sample by sample. ffmpeg only
  encodes the raw frames and WAV. Deterministic, no network, no API keys.

## Rebuild

```sh
python3 make_video.py            # rewrites video.mp4
python3 make_video.py --preview  # writes preview.jpg (8 scene centres)
```

Then regenerate `keyframes.jpg` from `video.mp4` with the commands in
the bounty rules before entering.

MIT licensed; see [LICENSE](LICENSE).
