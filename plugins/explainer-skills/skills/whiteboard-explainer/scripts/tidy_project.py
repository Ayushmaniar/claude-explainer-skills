"""Free the disk space a finished whiteboard-explainer project no longer needs.

    python -I tidy_project.py <project>                 # dry run: list what would go, with sizes
    python -I tidy_project.py <project> --apply         # delete it
    python -I tidy_project.py <project> --video-only --apply
    python -I tidy_project.py <project> --also media_raw --also research/notion --apply

<project> is the folder that holds video/ (or the video folder itself, the one with Cargo.toml).

Default level ("tidy") keeps everything needed to change the video later without re-voicing it:
  out/<deliverable>.mp4 + .srt, src/ (incl. cues.rs), narration/*.py, audio/narration.wav,
  figs/, clips/, media/, tools/, Cargo.*, math.tex, STORYBOARD.md, HELPERS.md, research text notes.
It deletes the bulk: target/ (Rust build), work/ (helper copies), check/ (review images),
narration/cache/ (per-line takes), raw narration WAVs, draft renders and non-final files in out/,
__pycache__/ and *.log files.

--video-only keeps only the deliverables: they are moved to <project>/ and everything else in
<project> is deleted. A later change then means rebuilding from scratch.

Nothing is deleted without --apply, and never if no deliverable .mp4 is found.
Standard library only.
"""
import argparse
import os
import shutil
import stat
import sys

TIDY_DIRS_VIDEO = ["target", "check", "work", "narration/cache"]
TIDY_DIRS_PROJECT = ["work"]


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024


def is_link(p):
    return os.path.islink(p) or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def size_of(p, seen):
    """Bytes in p, not following links, counting each hardlinked file once."""
    total = 0
    if is_link(p):
        return 0
    try:
        st = os.lstat(p)
    except OSError:
        return 0
    if not stat.S_ISDIR(st.st_mode):
        key = (st.st_dev, st.st_ino)
        if st.st_ino and key in seen:
            return 0
        seen.add(key)
        return st.st_size
    for root, dirs, files in os.walk(p, followlinks=False):
        dirs[:] = [d for d in dirs if not is_link(os.path.join(root, d))]
        for f in files:
            total += size_of(os.path.join(root, f), seen)
    return total


def remove(p):
    if is_link(p):
        os.unlink(p) if os.path.islink(p) else os.rmdir(p)
        return

    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)

    if os.path.isdir(p):
        if sys.version_info >= (3, 12):
            shutil.rmtree(p, onexc=onerr)
        else:
            shutil.rmtree(p, onerror=onerr)
    else:
        try:
            os.remove(p)
        except PermissionError:
            os.chmod(p, stat.S_IWRITE)
            os.remove(p)


def find_video_dir(project):
    for cand in (os.path.join(project, "video"), project):
        if os.path.isfile(os.path.join(cand, "Cargo.toml")):
            return cand
    return None


def deliverables(video):
    """Final mp4s (those with a same-name .srt, else the newest mp4) and their srts."""
    out = os.path.join(video, "out")
    if not os.path.isdir(out):
        return []
    mp4s = [f for f in os.listdir(out) if f.lower().endswith(".mp4")]
    paired = [f for f in mp4s if os.path.isfile(os.path.join(out, f[:-4] + ".srt"))]
    if not paired and mp4s:
        paired = [max(mp4s, key=lambda f: os.path.getmtime(os.path.join(out, f)))]
    keep = []
    for f in paired:
        keep.append(os.path.join(out, f))
        srt = os.path.join(out, f[:-4] + ".srt")
        if os.path.isfile(srt):
            keep.append(srt)
    return keep


def tidy_targets(project, video, keep):
    t = []
    for d in TIDY_DIRS_VIDEO:
        t.append(os.path.join(video, d))
    if os.path.abspath(project) != os.path.abspath(video):
        for d in TIDY_DIRS_PROJECT:
            t.append(os.path.join(project, d))
    narr = os.path.join(video, "narration")
    if os.path.isdir(narr):
        t += [os.path.join(narr, f) for f in os.listdir(narr) if f.lower().endswith(".wav")]
    out = os.path.join(video, "out")
    if os.path.isdir(out):
        keepset = {os.path.abspath(k) for k in keep}
        t += [os.path.join(out, f) for f in os.listdir(out)
              if os.path.abspath(os.path.join(out, f)) not in keepset]
    for root, dirs, files in os.walk(project, followlinks=False):
        skip = {"target", "work", "node_modules", ".git"}
        for d in list(dirs):
            full = os.path.join(root, d)
            if d == "__pycache__":
                t.append(full)
                dirs.remove(d)
            elif d in skip or is_link(full):
                dirs.remove(d)
        t += [os.path.join(root, f) for f in files if f.lower().endswith(".log")]
    seen, uniq = set(), []
    for p in t:
        a = os.path.abspath(p)
        if a not in seen and os.path.lexists(a):
            seen.add(a)
            uniq.append(a)
    return uniq


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--apply", action="store_true", help="really delete (default: dry run)")
    ap.add_argument("--video-only", action="store_true", help="keep only the final mp4 + srt")
    ap.add_argument("--also", action="append", default=[],
                    help="extra path (relative to <project>) to delete, e.g. media_raw")
    a = ap.parse_args()

    project = os.path.abspath(a.project)
    video = find_video_dir(project)
    if not video:
        sys.exit(f"refusing: no Cargo.toml in {project} or {project}/video; not an explainer project")
    keep = deliverables(video)
    if not any(k.lower().endswith(".mp4") for k in keep):
        sys.exit(f"refusing: no final .mp4 in {os.path.join(video, 'out')}; render and deliver it first")

    print("keep (deliverables):")
    for k in keep:
        print(f"  {human(os.path.getsize(k)):>10}  {os.path.relpath(k, project)}")

    if a.video_only:
        keepset = {os.path.abspath(k) for k in keep}
        targets = [os.path.join(project, f) for f in os.listdir(project)
                   if os.path.abspath(os.path.join(project, f)) not in keepset]
    else:
        targets = tidy_targets(project, video, keep)
    for extra in a.also:
        p = os.path.abspath(os.path.join(project, extra))
        if not p.startswith(project + os.sep):
            sys.exit(f"refusing: --also {extra} is outside the project")
        if os.path.lexists(p) and p not in targets:
            targets.append(p)

    seen = set()
    for k in keep:  # kept files are not freed, so never count them
        size_of(k, seen)
    rows =[(size_of(p, seen), p) for p in targets]
    rows.sort(reverse=True)
    total = sum(s for s, _ in rows)
    print(f"\n{'delete' if a.apply else 'would delete'} ({'video-only' if a.video_only else 'tidy'}):")
    for s, p in rows:
        print(f"  {human(s):>10}  {os.path.relpath(p, project)}")
    print(f"  {'-' * 10}\n  {human(total):>10}  total")

    if not a.apply:
        print("\ndry run: nothing deleted. Add --apply to delete.")
        return

    if a.video_only:
        moved = []
        for k in keep:
            dst = os.path.join(project, os.path.basename(k))
            if os.path.abspath(k) != dst:
                if os.path.exists(dst):
                    sys.exit(f"refusing: {dst} already exists")
                shutil.move(k, dst)
            moved.append(dst)
        keepset = {os.path.abspath(m) for m in moved}
        targets = [os.path.join(project, f) for f in os.listdir(project)
                   if os.path.abspath(os.path.join(project, f)) not in keepset]
    else:
        targets = [p for _, p in rows]
    failed = []
    for p in targets:
        try:
            remove(p)
        except OSError as e:
            failed.append((p, e))
    for p, e in failed:
        print(f"  could not delete {p}: {e}")
    print(f"\ndone: freed about {human(total)}" + (f", {len(failed)} failures" if failed else ""))
    if a.video_only:
        print("left:", *moved, sep="\n  ")


if __name__ == "__main__":
    main()
