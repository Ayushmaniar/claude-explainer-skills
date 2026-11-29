# Local TTS benchmarks and history

All numbers are from one RTX 4070 Laptop GPU (8 GB, ~60 W cap) on Windows 11 with nothing else on the
GPU. "4x realtime" means 10 s of audio takes 2.5 s to generate. Your numbers will differ.

## 2026-10-10: first survey

### Voices compared

The same three lines (`eval/lines.txt`) were rendered with each voice and scored with `voice_metrics.py`.

| Voice | Pitch sd | 90% pitch range | Pace | Pauses | Verdict |
|---|---|---|---|---|---|
| Kokoro 82M `af_heart` 1.08x (CPU, kokoro-onnx) | 2.94 st | 9.4 st | 170 wpm | 15 | Clear but flat and robotic |
| Chatterbox (MIT), default voice | – | – | fast | few | Lively but rushed |
| Qwen3-TTS 1.7B CustomVoice `Ryan` (PyTorch) | – | – | – | – | Good; lost to Aiden on the metrics |
| Qwen3-TTS 1.7B CustomVoice `Aiden` (PyTorch, bf16) | 5.80 st | 19.7 st | 161 wpm | 18 | Most natural on paper |
| Qwen3-TTS 0.6B CustomVoice `Aiden` | 5.73 st | 19.3 st | 146 wpm | 19 | About as natural |
| **GGUF Q8_0 Aiden (qwentts.cpp)** | 5.62 st | 17.9 st | 152 wpm | 18 | **Picked by ear: champion** |
| GGUF Q4_K_M Aiden | 5.31 st | 18.7 st | 137 wpm | 18 | A bit flatter and slower |

The pace numbers for the rows other than Kokoro and Q8_0 were measured with an undercounted word total
and rescaled by 90/61.

### Speed: PyTorch Qwen3-TTS

Measured on 8 real script lines.

| Model (bf16, sdpa) | 1 line per call | 4 lines per call | 8 lines per call |
|---|---|---|---|
| 1.7B CustomVoice | 0.49x, 4.4 GB | 1.62x, 5.8 GB | 1.82x, 7.4 GB |
| 0.6B CustomVoice | 0.48x, 2.5 GB | 1.64x, 3.8 GB | 2.18x, 5.7 GB |

PyTorch Qwen is bound by per-step overhead (Python and kernel launches), not by GPU math. That is why the
0.6B model is no faster than the 1.7B one unbatched, and why batching gave 3.3x. Quantizing inside
PyTorch would not help.

### Speed: GGUF via qwentts.cpp

Same 8 lines, whole process including model loading.

| Weights | Size | Overall | Excluding load | Load |
|---|---|---|---|---|
| Q8_0 | 2.0 GB | 4.1x | 6.3x | ~8 s cold |
| Q4_K_M | 1.2 GB | 5.4x | 6.6x | ~3 s |

That is 8–13x faster than PyTorch one line at a time. An 18.5-minute narration built in 4.5 minutes,
versus ~37 minutes with PyTorch.

### Sources

- Engine: github.com/ServeurpersoCom/qwentts.cpp (MIT).
- Weights: Hugging Face `Serveurperso/Qwen3-TTS-GGUF`.
- Base models: `Qwen/Qwen3-TTS-12Hz-{1.7B,0.6B}-CustomVoice` (Apache-2.0).
- Speakers: aiden, dylan, eric, ono_anna, ryan, serena, sohee, uncle_fu, vivian. Aiden and Ryan are the
  native English ones.

### Setup notes, in case a PyTorch engine is needed

- **PyTorch:** install it from the CUDA index (`--index-url https://download.pytorch.org/whl/cu124`).
  Otherwise pip on Windows installs the CPU-only build.
- **Qwen:** use `attn_implementation="sdpa"` (flash-attn does not build on Windows).
  `generate_custom_voice` accepts lists for batching. It prints a harmless SoX warning.
- **Chatterbox:** needs `setuptools<81` because its watermarker imports `pkg_resources`.

## 2026-11-02: web survey

- **VoxCPM2**: 2B, Apache-2.0, 30 languages, 48 kHz, voice design and cloning. The official bf16 estimate
  (~8 GB) is tight on an 8 GB GPU; a GGUF build through audio.cpp (CUDA, Windows) fits.
  https://huggingface.co/openbmb/VoxCPM2 · https://github.com/0xShug0/audio.cpp
- **Phonon** (Gradium, Oct 2026): 31m English (~64 MB q8, Apache-2.0) and 40m (~75 MB, CC BY-NC, gated).
  Windows x64 CLI. Strong CPU fallback candidate. https://gradium.ai/blog/release-phonon-open-weight
- **OmniVoice**: multilingual, cloning/design; GGUF available, but the GGUF card lists CC-BY-NC-4.0.
  https://github.com/k2-fsa/OmniVoice
- **Breeze TTS 2**: expressive voice direction; officially 12 GB minimum, Linux; research/noncommercial
  weights and outputs. Not a drop-in for 8 GB Windows.
- **Fish Audio Drama 3**: 35B-A3B, needs ≥48 GB FP8 NVIDIA on Linux/WSL; restrictive licence.
- **Higgs TTS 3**: ~4B, research/noncommercial licence.
- Artificial Analysis' arena ranks Drama 3 and Breeze TTS 2 highly, but hosted multi-voice results are
  not a controlled comparison with a local Aiden Q8_0 setup.

## 2026-11-02: local VoxCPM2 / Phonon 31m trials

Four identical English passages (everyday narration, dialogue, technical explanation, raw numbers),
seed 42, no retakes, each turned into a side-by-side comparison video.

| Setup | Speed (observed wall time) | Notes |
|---|---|---|
| Aiden, qwentts.cpp Q8_0 via say.py | ~2.1x | champion |
| VoxCPM2 Q8_0, audio.cpp v0.9.3 CUDA, steps 10, guidance 2, mem_saver | ~2.4x (excl. 5.6 s voice setup) | peak ~7.0 GB VRAM; synthetic reference voice |
| Phonon 31m-en Q8, ptts v0.6.0, Miles preset, CPU 4 threads | ~5.1x | runs on the CPU |

Short practical observations, not a controlled benchmark. An unprompted Whisper large-v3-turbo pass
got the first three passages right for every setup; each setup slipped on one number in the last
passage. Windowed-autocorrelation pitch stats (not comparable to the pYIN table above): Aiden sd 4.99 /
range 16.3 st, VoxCPM2 3.37 / 11.0 st, Phonon 4.01 / 12.2 st.

**Listening decision:** Aiden preferred over both. Champion and settings unchanged.

## 2026-11-28: web survey (window ~2026-10-15 onwards)

No local trial yet; nothing found is proven to beat Aiden. Sources fetched on 2026-11-28.

- **Ming-3.0-tts-0.5B** (inclusionAI, ~2026-10-19 per secondary sources): ~1.5B params stored in bf16
  (~3 GB safetensors), MIT, US/UK preset voices plus cloning and voice design. Artificial Analysis'
  open-weights arena: Elo 1179, #4 (Phonon 31m, which Aiden beat by ear, sits at 1107; Qwen3-TTS is
  not on that board). Seed-TTS-en WER 1.58% vs 1.24% for Qwen3-TTS 1.7B-Base (vendor table). PyTorch
  only, tested by the vendor on datacenter GPUs: expect PyTorch-level speed, not qwentts.cpp's.
  **The first candidate for a local trial.** https://huggingface.co/inclusionAI/Ming-3.0-tts-0.5B
- **ZONOS3-Mini** (Zyphra, 2026-11-09): 800M MoE (~100M active), Apache-2.0 weights, a C++/ggml
  runtime (CPU/CUDA/Vulkan), 27 voices, up to 10 min per generation. Quality evidence is only Zyphra's
  own index; Windows CUDA support undocumented. Second choice. https://huggingface.co/Zyphra/ZONOS3-Mini
- **Reverb-TTS** (Software Mansion, ~Nov 2026): 297M, very low WER, but CC BY-NC 4.0 weights. Skip
  except as a non-commercial CPU fallback. https://huggingface.co/software-mansion/Reverb-TTS
- Drama 3 (Elo 1280) and Breeze TTS 2 (1231) still lead the arena; reasons to skip them are unchanged.
  No new releases found for IndexTTS, VibeVoice, Kyutai, Spark, Orpheus, Dia, Higgs, Kokoro or Chatterbox.
- **Engine:** qwentts.cpp still has no releases or prebuilt Windows binaries. Nov 16-17 commits fuse
  the talker's QKV projections (F16 cache for flash attention) and run the codec's causal conv1d as
  an implicit GEMM: rebuild at or after commit 2edb35f and re-measure speed. No new Qwen3-TTS weights
  since January.

## 2026-11-28: local trials

- **Ming-3.0-tts-0.5B** (official repo, its pinned deps: torch 2.6.0 cu124, transformers 4.46.3; voices
  `UK_George` and a FREEFORM instruction asking for Aiden's style): about one minute per ~10 s sentence,
  **~0.17x realtime**, GPU at ~21% (Python-bound on Windows, PyTorch SDPA). About 25x slower than Aiden, so
  it was dropped before the listening test. Speed is a hard filter: measure it first.
- **qwentts.cpp rebuilt at 2edb35f** (Nov 16-17: fused QKV with an F16 flash-attention cache, codec conv1d as an
  implicit GEMM). 20 real narration lines (~128 s of speech), seed 42, old and new builds alternating, 3 rounds,
  idle GPU, on AC power in High performance mode. Warm runs: old 55.6-56.3 s (2.3x realtime), new 52.1-53.1 s
  (2.4-2.5x): **about 7% faster**. Unprompted Whisper word match on the same output: 0.950 new vs 0.949 old, the
  same quality. The new build is in use; the old one is kept in `build-old-51512f1/`.
  Note: both builds ran at ~2.4x on this 20-line batch, below the ~4x measured on a full 18-minute narration in
  October (model loading weighs more on a short batch; not investigated further).

## 2026-11-28: transcription for the voice pipeline

- **Word timing**: Qwen3-ForcedAligner-0.6B vs prompted Whisper large-v3-turbo word timestamps, on 150 cached
  clips (985 s) from three past videos, scored against audio onsets right after pauses (~490 word starts):
  aligner mean abs error 23 ms (p90 40 ms, no bias), Whisper 73 ms (p90 145 ms, median 55 ms early; 60 ms even
  after removing the bias). 6x realtime on a shared GPU. Now the default in the whiteboard template.
- **Audit**: 10 clips voiced with planted slips. Whisper large-v3-turbo (unprompted) dropped both doubled words
  ("the the", "and and"); Parakeet TDT 0.6B v2 and v3 reported them. All three caught "Joe Bench", "hell",
  "When Pooter". v3 writes numbers as words, matching the script. ~3x realtime on a CPU via onnx-asr.
