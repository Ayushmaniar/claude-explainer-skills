"""Move subtitles out of the way of what the viewer is looking at. Needs ffmpeg on PATH and numpy.

    python -I place_srt.py video.srt video.mp4                 # rewrites video.srt in place
    python -I place_srt.py video.srt video.mp4 -o placed.srt --report

Subtitles sit at the bottom by default. For each cue, this looks at the rendered video during the
cue's time span and scores two bands, bottom and top, by how much is drawn there (ink) and how much
is changing there (motion: a label being written, a figure zooming, a clip playing). Motion counts
more than ink, because it is where the eye goes. When the bottom band is busy and the top band is
clearly quieter, the cue gets an `{\\an8}` tag, which puts it at the top centre. Nothing else in the
file changes, so running it twice is harmless (old tags are replaced).

`{\\anN}` tags are honoured by VLC, mpv, MPC-HC, PotPlayer, Plex, Jellyfin and ffmpeg/libass when
burning subtitles in. YouTube and some TVs ignore them and show every cue at the bottom, which is the
same as not running this script.
"""

import argparse
import pathlib
import re
import subprocess

import numpy as np

W, H, FPS = 192, 108, 4  # analysis size: coarse is enough to see where things are
# Where a two-line subtitle sits, as fractions of the frame (x0, x1, y0, y1).
BANDS = {"bottom": (0.14, 0.86, 0.79, 0.97), "top": (0.14, 0.86, 0.03, 0.21)}
TAG = {"bottom": "", "top": "{\\an8}"}
INK, MOVE = 28, 18  # grey-level thresholds (0-255) for "something drawn" and "something changed"
MOTION_WEIGHT = 3.0
BUSY = 0.04  # a bottom band score under this is quiet enough to keep the cue at the bottom
MARGIN = 1.6  # the top band must be this many times quieter to move a cue there


def frames(video: str) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={FPS},scale={W}:{H}:flags=area,format=gray",
           "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def parse(text: str) -> list[list[str]]:
    return [b.splitlines() for b in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()) if b.strip()]


def secs(stamp: str) -> float:
    h, m, rest = stamp.strip().split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def band_scores(f: np.ndarray, a: float, b: float) -> dict[str, float]:
    i0 = max(0, int(a * FPS))
    i1 = min(len(f), max(i0 + 1, int(np.ceil(b * FPS))))
    seg = f[i0:i1].astype(np.int16)
    prev = f[max(0, i0 - 1):i1 - 1].astype(np.int16)
    if len(prev) < len(seg):  # first frame of the video: no previous frame
        prev = np.concatenate([seg[:1], prev])
    # The board colour is whatever most of the frame is (a dark board, or a light one).
    bg = np.median(seg.reshape(len(seg), -1), axis=1)[:, None, None]
    ink = np.abs(seg - bg) > INK
    move = np.abs(seg - prev) > MOVE
    out = {}
    for name, (x0, x1, y0, y1) in BANDS.items():
        ys, xs = slice(int(y0 * H), int(y1 * H)), slice(int(x0 * W), int(x1 * W))
        out[name] = float(ink[:, ys, xs].mean() + MOTION_WEIGHT * move[:, ys, xs].mean())
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("srt")
    ap.add_argument("video")
    ap.add_argument("-o", "--out", help="default: overwrite the input .srt")
    ap.add_argument("--report", action="store_true", help="print every cue that moved, with its scores")
    args = ap.parse_args()

    f = frames(args.video)
    blocks = parse(pathlib.Path(args.srt).read_text(encoding="utf-8-sig"))
    moved = 0
    for blk in blocks:
        a, b = (secs(s) for s in blk[1].split("-->"))
        blk[2] = re.sub(r"^\{\\an\d\}", "", blk[2])
        sc = band_scores(f, a, b)
        where = "top" if sc["bottom"] > BUSY and sc["top"] * MARGIN < sc["bottom"] else "bottom"
        blk[2] = TAG[where] + blk[2]
        if where != "bottom":
            moved += 1
            if args.report:
                print(f"{blk[1].split(' --> ')[0]}  bottom {sc['bottom']:.3f}  top {sc['top']:.3f}  {ascii(blk[2][6:46])}")
    out = pathlib.Path(args.out or args.srt)
    out.write_text("".join("\n".join(b) + "\n\n" for b in blocks), encoding="utf-8")
    print(f"{moved} of {len(blocks)} subtitles moved to the top -> {out}")


if __name__ == "__main__":
    main()
