"""Word start/end times of known text in audio, with Qwen3-ForcedAligner-0.6B (a forced aligner).

    python align_words.py jobs.json out.json        jobs: [{"wav": path, "text": "..."}], out: [[[word, start, end], ...], ...]

build_vo.py calls this through ALIGN_PYTHON (a Python with `pip install qwen-asr` and PyTorch), so the aligner's heavy
dependencies stay out of the main environment. On ~150 narration clips it put word starts within 23 ms of the audio on
average (90% within 40 ms), against 73 ms (90% within 145 ms, ~55 ms early) for prompted Whisper word timestamps.
ALIGN_DEVICE=cpu forces the CPU (default: CUDA when available).
"""

import json
import os
import sys
import warnings

warnings.filterwarnings("ignore")


def main() -> None:
    jobs_path, out_path = sys.argv[1], sys.argv[2]
    jobs = json.loads(open(jobs_path, encoding="utf-8").read())

    import soundfile as sf
    import torch
    from qwen_asr import Qwen3ForcedAligner

    dev = os.environ.get("ALIGN_DEVICE") or ("cuda:0" if torch.cuda.is_available() else "cpu")
    dtype = torch.bfloat16 if dev.startswith("cuda") else torch.float32
    fa = Qwen3ForcedAligner.from_pretrained("Qwen/Qwen3-ForcedAligner-0.6B", dtype=dtype, device_map=dev)
    out = []
    for n, job in enumerate(jobs):
        x, sr = sf.read(job["wav"], dtype="float32")
        if x.ndim > 1:
            x = x.mean(axis=1)
        res = fa.align(audio=(x, sr), text=job["text"], language="English")[0]
        out.append([[it.text, round(float(it.start_time), 3), round(float(it.end_time), 3)] for it in res])
        if n % 20 == 19:
            print(f"  aligned {n + 1}/{len(jobs)}", file=sys.stderr, flush=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main()
