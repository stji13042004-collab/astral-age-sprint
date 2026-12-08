#!/usr/bin/env python3
"""Hand in the keyframe sheet of video.mp4 as the judged image.

Standard library only, deterministic, no network. The video itself was
made beforehand by make_video.py in this repository; this entrypoint
copies keyframes.jpg (the 8-still sheet of video.mp4) to the output
path the grader reads and prints that path.
"""
import os
import shutil


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copyfile(os.path.join(here, "keyframes.jpg"), out)
    print(out)


if __name__ == "__main__":
    main()
