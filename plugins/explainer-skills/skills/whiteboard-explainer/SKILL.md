---
name: whiteboard-explainer
description: Make a long-form (5-20 min) narrated explainer video of a paper, article or concept in a hand-drawn whiteboard style — every label, underline, circle and figure is drawn exactly on the word that names it, built up slide by slide, with the paper's own figures annotated on screen, chapter chips, and a hard multiple-choice quiz only where one earns its place. Once the user approves the video, it deletes the build files and keeps the video. Use whenever the user asks for an explainer video, a video about a paper/arXiv link/blog post/concept, or "a video like the last one". Built with fframes (Rust; 1.3+ adds three.js-style 3D shots) plus the local-tts skill for the voice.
---

# Whiteboard explainer videos

The core of the style: **the voice and the picture move together.** Everything is drawn, written,
underlined and circled as it is said, and every slide is built up progressively. Read
`references/style-guide.md` before writing the storyboard; it holds the colours, the rules for
words on screen, progressive disclosure, the sync timing table and the whole-video structure.

**Start every video from `template/`** (copy it, don't start from scratch): copy this skill's
`template/` to `<project>/video/`, then `source env.sh && cargo build --release`. The binary is
`target/release/explainer` (`explainer.exe` on Windows; `R ...` in env.sh runs it). The template is a
~95 s demo ("binary search in about a minute") with four scenes to copy from; `template/README.md` has
every command. Run the Python scripts from the project folder as `python -I narration/<x>.py` with
numpy, soundfile, librosa, faster-whisper, onnx-asr and pillow installed (see Requirements for the aligner). What is in it:
- `src/kit.rs`: the drawing kit (hand-drawn strokes, `hand`/`note` text, `underline`, `circle`,
  `arrow`, `stamp`, `counter`, `Card` for paper figures with `mark`/`ring`/`spot`/`zoom`, `camera`,
  `shrink_aside`, icons). Use it whole.
- `src/lib.rs`: scene dispatch, chapter chips with the 0.1 s dip, image table, `SceneCues`
  (`c.w(beat, "word")` = when a word is spoken). Demo scenes: `s_intro.rs` (cold open, title, outro
  recap), `s_idea.rs` (a slide built on spoken words), `s_figure.rs` (figure card with
  ring/mark/note/spot and a zoom), `s_quiz.rs` (the `mcq` quiz with a trap stamp; delete it when
  the video has no quiz).
- `src/objs.rs`: reusable objects (`mcq`, `grid`, `token`, `vecbar`, `hbar`, `code_panel`,
  `chat_card`, `quote_card`, `axes`/`trace`, `vec_arrow`, `photo`, ...) plus a "this video" section:
  put each video's recurring objects there so every scene draws them identically.
- `src/t3d.rs` (optional): immediate-mode cubes and `View3` for tensor/array 3D insets.
- `narration/`: `script.py` (scenes → beats, `PAUSE` for quizzes), `tts.py` (voice settings; finds the
  local-tts `say.py`), `build_vo.py` (voice + per-line cache + pause shaping + tempo + forced word
  alignment by `align_words.py` → `audio/narration.wav`, `src/cues.rs`), `words.py` (checks every
  `c.w(...)` key, missing dispatch arms and leftover placeholders; writes WORDS.md), `est_cues.py`
  (provisional cues and a silent track before the voice exists), `audit_vo.py` / `tts_try.py`
  (pronunciation audit), `make_srt.py` (subtitles with a DISPLAY map, OVERRIDE and `--review`),
  `glitch.py` (final-file check).
- `math.tex` → `src/math.rs`: the video's formulas, typeset (see "Formulas" below).
- `tools/`: `prep_figs.py` (writes `src/figs.rs` from `figs/*.png`), `font_metrics.py`, `make_demo_fig.py`, `lowprio.py` (run a job at idle priority).
- `media/`: the fonts. Only media files may sit at its top level (`include_media_dir!` panics on
  others), so the licence texts live in `media/licenses/`.
- `HELPERS.md`: the brief to give every scene helper (rules, file map, build-and-check loop).
- `STORYBOARD.md`: the demo's storyboard, showing the level of detail helpers need.
- `THIRD_PARTY.md`: font, fframes and FFmpeg licences.

## Requirements

- **Rust** (stable) and **fframes 1.3.0** from crates.io (pinned in `template/Cargo.toml`; check its
  licence terms for your use).
- **FFmpeg shared libraries** (FFmpeg 7+ "shared" build) and **LLVM/libclang** for the fframes build.
  `template/env.sh` reads `FFMPEG_DIR` and `LIBCLANG_PATH`; on Windows also put FFmpeg's `bin` on PATH,
  for both cargo and the built binary (without the DLLs it exits 127 silently when piped).
- **Python 3.10+** with `numpy`, `faster-whisper` and `onnx-asr[cpu,hub]` (the audit's Parakeet v3).
- **The word aligner**, Qwen3-ForcedAligner-0.6B (`qwen-asr`, Apache-2.0), in its own environment
  pointed to by `ALIGN_PYTHON`; setup in `template/README.md`. On ~150 clips from three past videos
  it put word starts within 23 ms of the audio on average (90% within 40 ms); prompted Whisper
  managed 73 ms (90% within 145 ms) and ran ~55 ms early, so labels landed before their words.
  Without it build_vo.py falls back to Whisper and says so.
- **Node 18+** for formulas only (`scripts/tex2rs.cjs`; run `npm install --prefix <skill>/scripts` once).
- The **local-tts** skill (same plugin) for the voice. A GPU helps a lot; everything also runs on a CPU.

## fframes version and the official skill

New videos use **fframes 1.3.0**. Checked on 2026-11-28:
- **Don't use 1.4.0** (crates.io, 2026-11-02). It has no `3d` or `lottie` feature and no
  `ctx.render_svgr` (3D moved to a separate, different `fframes-3d` crate), and it doesn't even build
  until `fframes-media` and `fframes-media-dir-macro` are pinned to `=1.4.0`.
- **1.4.2 is the real successor, still a release candidate.** `1.4.2-rc.11` built and rendered the
  template and `references/three_d_example.rs` with **no code changes** (the demo rendered in 24.7 s
  vs 28.6 s on 1.3, 0 glitches; the 3D test on the GPU in 3.6 s). It needs a newer Rust than 1.95
  (tested with 1.100.1). When 1.4.2 is released, bump the three version strings and run the same
  checks: inspect, a full render, `glitch.py`, a frame of a 3D shot.

The creator's official skill, `fframes-video`, covers the general API
and changes with every release, so read it for anything this skill doesn't cover: its `SKILL.md`, then
`references/api.md`, `audio.md`, `design.md` and `3d.md`. Install it with
`npx skills add https://fframes.studio -g -a claude-code -y` (ask the user to run it if your
permissions block installs); the same files are in github.com/dmtrKovalenko/fframes under
`skills/fframes-video/`. This skill keeps only what is specific to this style: the look, the pipeline
and the lessons below. When the two disagree on rendering, the gotchas below win.

New in 1.3 and worth using:
- **3D shots** (`fframes::three_d`): see the next section.
- **Sharper checks**: `frame 3s --crop x,y,w,h` (a zoomed crop in video pixels, for touching strokes
  and small labels), `frame --ids` (outlines and names every element with an `id`), `strip 2s,5s,9s`
  (chosen times side by side) and `inspect --pops` (finds things that pop in or out in one frame). `--pops` checks the frames, not the encoded mp4, so still run
  `glitch.py` on the final file.
- **Lottie**: feature `lottie`, `frame.play_lottie(ctx, "x.json", LottieOptions { .. })` for a
  ready-made animated icon. Hand-drawn kit strokes stay the default; use Lottie only when it matches
  the whiteboard look.
- `include_media_dir!(pub struct M, "media", stereo)` keeps stereo files stereo.

## 3D shots in a whiteboard video

Use 3D only when depth or a moving camera *is* the explanation: a stack of layers that one lifts out
of, tensor shapes, a memory hierarchy, a physical device, a loss surface, a paper figure card that
tilts in. Text, labels, charts and arrows stay hand-drawn SVG. Keep it to one or two 3D moments per
chapter: the video is still a whiteboard. `references/three_d_example.rs` is a 4 s test (a turning
layer stack with a lifting layer, a hand label pinned to it, a paper card drawn in svgr on a 3D plane).

- `fframes = { version = "=1.3.0", features = ["compile-time-svgtree", "cli", "3d", "wgpu"] }`.
  **The 3D works with the CPU frame renderer**: with `wgpu` the 3D renders on the GPU and is read
  back (120 frames at 1080p: 1.4 s on an RTX 4070 Laptop, 4.2 s with `Renderer::cpu()`). When the GPU is
  busy, switch the renderers to `.cpu()` (the example reads `FF_3D=cpu`) and nothing else changes.
  The wgpu types may need `#![recursion_limit = "256"]` in main.rs.
- Board look: `Background::Transparent` over the kit's `BG` rect, `Material::shadow_catcher` floor,
  `ToneMapping::Neutral` so the kit palette stays true, and
  `Material::standard(c).roughness(0.45).clearcoat(0.4)` for chunky objects that read at strip size.
- **Hand labels on 3D objects**: `camera.project(scene.local_to_world(id, local), w, h)` gives the
  pixel inside the inset; add the inset's `x`/`y`. Draw the label with the kit, on the trigger word.
- **Paper figures in 3D**: `ctx.render_svgr(svgr!(..), w, h)` → `Texture::from_image(&img)` on a
  `Geometry::plane` with `Material::unlit(0xffffff)`. The same path puts a figure PNG on a card.
- An object that moves must stay inside its inset renderer's box, or it is cut off at the edge.
- Build the scene once in `new()`, clone and pose it per frame (see the official `3d.md`).
- **Tensor / array visuals**: immediate mode works well. The scene fn builds a `Vec<Cube>` from `t`
  each frame (positions are plain arithmetic, so blocks collapse, split, unroll, ghost-fill), renders
  an inset with one shared `rounded_box` geometry, and projects points for hand-drawn arrows. Write
  cube numbers on the front layer only and skip labels of faded cubes (alpha < 0.6) or they show
  through. A full `inspect` with 3D is slow (~10 min for 5,400 frames): run it in the background.
- Keep a pinned label clear of every object across the whole camera move (check a still at the
  shot's start and end), and start a 3D shot after a `shrink_aside` has finished, not during it.

## Formulas: typeset them like LaTeX

**Every formula on screen is typeset maths** (real fractions, square roots, Greek letters, subscripts
and superscripts), written on its word like a label. Keep handwriting for words and short labels;
write a formula out in words only when the words are the point ("avg of g", "loss goes down"). Code
stays monospace, copied from the source.

- Tool: `node <skill>/scripts/tex2rs.cjs math.tex src/math.rs` (from the video folder). It typesets
  each formula with MathJax and writes every glyph as a filled SVG path, so fframes needs no maths
  font and nothing falls back. Once per machine: `npm install --prefix <skill>/scripts` (or point
  `TEX2SVG_DIR` at a folder with `mathjax-full@3.2.2`). Re-run it after every change to `math.tex`.
- `math.tex`: one formula per line, `name: TeX`, no escaping; `name` becomes `crate::math::NAME`.
  `\class{tag}{..}` marks a part. Keep operators outside the classes so TeX spaces them:
  ```
  adam_m: \class{a}{m \leftarrow \beta_1 m} + \class{b}{(1-\beta_1)\, g}
  adam_step: \class{a}{p \leftarrow p - \alpha_t} \frac{\class{a}{m}}{\class{b}{\sqrt{v}+\epsilon}}
  ```
- Kit (`src/kit.rs`, "LaTeX formulas"; the template's Figure scene uses all three):
  - `math(t, t0, &F, x, y, size, color, al, tint)` writes it left to right from `t0` at the speed of
    `hand`; `x`,`y` are the anchor and baseline, like `hand`.
  - `math_by(t, &F, x, y, size, color, al, tint, &[("a", t_a), ("b", t_b)])` writes the tagged parts
    on different words. An untagged glyph (a `+`, a fraction bar) joins the part on its right, so in
    `\frac{\class{a}{m}}{\class{b}{..}}` the bar comes with the denominator.
  - `math_part(&F, "b", x, y, size, al) -> Option<(x, y, w, h)>`: a part's box, for an `underline`,
    `circle` or arrow on its word. Also `math_static`, `math_w`, `math_end`.
  - `tint = &[("lg", YELLOW)]` colours a tag; `\color{#hex}{..}` bakes a colour in.
- Sizes: maths at ~1.15× the `hand` size beside it looks the same height (hand 40 → maths 46). A
  `\frac` is ~2.3 em tall: give a fraction row ~100 px. TeX strokes are thin on a dark board, so the
  kit outlines every glyph by `MATH_BOLD` (1.1 px) in its own colour.
- Use the source's notation (θ, α, β₁, ε) on screen and words in the narration ("beta one"). Use
  `\text{..}` with plain ASCII only: the tool stops on characters the TeX fonts lack.

## Workflow

1. **Research** the source into `research/paper_notes.md`: every number with its table/page, plus
   wording hazards (percent vs points etc.). Extract the paper's figures as images (`figs/`, white
   cards in the video). Show the paper's own diagrams and figures on screen. When the sources have no
   picture for an idea and a kit drawing can't do it justice, an image-generation tool (if you have
   one, and the user agrees) is the last resort: order is source figures → kit drawings → generated
   images. Ask for one simple, uncluttered subject on a plain background, show it on a white card
   captioned "illustration" (never "Figure N"), and check it matches the narration.
2. **Script** (`narration/script.py`): ~150 wpm, 1 sentence per beat, spelled for the voice ("Swee
   Bench", "T zero", numbers in words). Cold open with the most surprising number → title + paper
   card → roadmap → chapters → verdict poster reusing the same objects drawn earlier → fine print →
   outro. Quizzes are optional (see the next point). Check the length after the voice
   build; trim lines or raise `TEMPO` (1.06 works) rather than rushing.
   - **Quizzes are optional, and the default is none.** Add one only where it passes the test in
     style guide section 6: a reasoning question about something the video built up to, that a viewer who
     understood gets right and one who didn't gets wrong. Most videos need 0-2. Never add quizzes to
     reach a number, and never one per chapter. If the user asked for quizzes, or the video is study
     material for them (a lecture recap, their own code), aim for 2-3. Tell the user in the plan how
     many you chose and where. Each quiz is a hard, accurate multiple choice: four options whose wrong
     ones are real misconceptions, exactly one defensible answer. Write `research/quiz_keys.md` (every
     option justified with a page/table ref, derived numbers computed in Python) and check it before
     building the voice.
   - **Teach, don't summarise.** Build each idea from zero with a worked example in real numbers.
     Define every term in the line that introduces it and shrink jargon to an everyday thing ("a node
     is just one job"). Start most beats with a connecting word ("So,", "Now,", "But") so the turns are
     audible. Stay near 150 wpm: the drawing needs time.
   - **Introduce every symbol properly before it is used**; repeat a short reminder in the line that
     uses it.
   - **Make it sound like a person, not AI.** Read `references/natural-narration.md` before writing,
     then run `python -I scripts/aispeak_scan.py <project>/narration/script.py`. Fix staged run-ups
     ("Here's the crux"), not-X-but-Y reframes, quotable closers and self-answered questions before
     building the voice.
   - Avoid colon-fragment lines ("First: ...", "Three benchmarks."): the voice pauses there and the
     next line sounds abrupt. A scene's first word alone ("Probe.") may be swallowed: write "Next, probe.".
     Give "Thanks for watching!" its own beat.
3. **Storyboard** (`STORYBOARD.md`): per scene, which element appears on which trigger word, its rough
   position (x, y), size and colour, which figure/crop, and the recurring objects + colour meanings.
   Concrete enough to implement, not design. Reserve the chip area (top-left).
4. **Voice**: `narration/build_vo.py` voices through the local-tts skill's `say.py`, found via
   `LOCAL_TTS_SAY`, then `~/.claude/skills/local-tts/`, then `~/.claude/plugins/**`, and aligns every
   word with the forced aligner (`ALIGN_PYTHON`; check it prints "aligning N lines with
   Qwen3-ForcedAligner", not the Whisper fallback). GPU busy? `GGML_BACKEND=CPU` and `ALIGN_DEVICE=cpu`. Cached per line; rewording a line
   forces a new take. `shape()` caps each silence inside a clip by the punctuation before it
   (0.14 s none, 0.24 `,`, 0.3 `:;`, 0.42 `.?!`), with 0.5 s between lines (0.7 after a question).
   **Audit the voice before drawing scenes**: `audit_vo.py` transcribes every clip *without* the
   script (anything that knows the script hides mispronunciations) and diffs it against the script.
   It uses Parakeet TDT 0.6B v3 (onnx-asr, ~3x realtime on a CPU): in a test with planted slips,
   Whisper silently dropped doubled words ("the the", "and and") that Parakeet reported. Ignore US spellings and homophones; fix real misreads, testing fixes with `tts_try.py`
   (inside the whole sentence: a name can be fine alone and garbled mid-line). Known misreads are in
   the local-tts skill's gotchas. Re-run the audit after every re-voice (Qwen occasionally doubles a
   word, "the the"; only a verbatim transcriber like Parakeet shows it). Voice not ready yet? `est_cues.py` writes provisional cues and a silent track, and
   scenes re-time themselves when build_vo.py overwrites both.
5. **Kit + 1-2 exemplar scenes** drawn by you and checked at full size, so helpers have a quality bar.
6. **Fan out scene groups to parallel subagents** (small, fast models with high reasoning effort do
   this well when the brief is tight; a stronger model is only needed for the exemplars). Put the
   recurring objects in `objs.rs` and fill in `HELPERS.md` first, with **absolute** paths to
   `research/`. Each helper works in its own copy of the project, with the build folder hardlinked:
   - **One copy per helper running at once, not one per group**: `work/slot1` .. `work/slotN` (N = how many
     helpers run together, at most ~6). Make each slot once: copy the project without `target/`, renders,
     `check/` and the narration cache, then `cp -al target work/slotK/target`. When a helper's group
     is merged, give the slot to the next group: replace the slot's `src/` with a fresh copy of the main
     `src/` (it now holds the merged scenes) and clear its `check/`. Keep the slot's `target/`, so the
     next build is incremental. Delete all of `work/` once the last group is merged.
   - **What a slot really costs**: the hardlinked files are shared with the main `target/`, so a slot
     only adds what its own builds write. After one build that was 108 MB, and ~330 MB each after a
     helper's full run. Explorer and most size tools count every hardlink in full, so each slot *looks*
     like ~1.8 GB (21 per-group copies looked like 46 GB, but used ~7 GB). Measure with `du -sh work`
     in Git Bash, which counts each file once.
   - Don't point all helpers at one shared `CARGO_TARGET_DIR`: cargo locks the folder, so their builds
     would queue one after another, and they would all overwrite the same `explainer` binary.
   - Each helper edits only its `src/s_<group>.rs` and checks it as in step 7. Merge by copying their
     `s_*.rs` back; diff other files first.
   - **Keep helpers fast.** Builds are the bottleneck: keep `[profile.release] incremental = true` +
     `codegen-units = 256` (rebuild ~50 s → ~25 s) and run at most ~4 helpers at once; give later groups
     to whoever finishes first. One group = 2 scenes of similar weight; split a quiz or a dense scene
     off. Budget: at most 3 build-and-look rounds per scene, then list leftover doubts instead of
     polishing. One targeted fix round per helper is cheap.
   - **Verify their facts**: check every on-screen number against paper_notes and compute every worked
     example (helpers have invented numbers, carries going the wrong way, and a demo that gave away a
     later quiz's answer). Check that photos match the narration.
   - **Review** every helper scene yourself (step 7, the lead's look), then send concrete fixes. Their
     common fault is bunching each phase into the top half in small type: give y-ranges and px sizes.
   - Model choice: with a tight brief, strong helpers at high effort (13 groups, 6-7 at once with
     `cargo build -j 2..3` each) needed fixes only for layout; smaller models needed more fact and
     layout review but were fine at 4 at once.
7. **Check** every scene: text checks first, then two looks at the final code (the author's and the
   lead's), each at the same few images below. Don't add more looks or routine images: they cost the
   time, and these already show every stage of the scene at full size.
   - **Text checks before any image** (seconds): the build has no warnings, `words.py` reports 0 bad
     cues, `inspect <Scene>` is clean or shows only entrances. Fix what they report before rendering
     anything; never spend a look on a problem they already name.
   - **The two images**: `strip <Scene> -n 12` (16 for a scene over ~40 s) and `frame "<Scene>@end"`,
     both at full scale. Judge contact sheets at their real scale: a half-size 2×2 tile made a full
     scene look half empty and led to a needless fix request. `@end` shows only the last stage: when a
     scene covers an earlier stage with a backdrop, shrinks it aside or zooms away from it, also render
     the frame just before that change, full size (`frame "<Scene>@<t>s"`, scene time). Otherwise the strip covers the
     build-up, so a blanket `@50%` frame adds nothing. Look for
     overlaps, text under ~32 px, the chip area, a half-empty canvas, empty stretches > 6-8 s and labels
     late vs the word. Zoom with `frame <t> --crop x,y,w,h` only on a spot those two images leave in
     doubt (a small label, strokes that may touch), never as a routine extra image.
   - **Author's look**: the helper (or you, for your own scenes) runs a build-and-look round after each
     batch of edits, at most 3. The last round renders `check/<scene>_strip.png` and
     `check/<scene>_end.png` after the last edit.
   - **Lead's look**: one per scene, on what will ship. Use the helper's two images when they are newer
     than its `s_<group>.rs` (`find check -newer src/s_<group>.rs`) and no shared file it builds on
     (kit.rs, objs.rs, cues.rs, math.rs, figs.rs) changed after the helper's copy was made. Otherwise
     render the two images again in the main project after merging. After a fix round, look again only
     at the scenes that changed.
   - **Whole video, once, after the last merge**: `inspect` and `inspect --pops` over everything (in
     the background; slow with 3D). Look only at the crops the pops warnings name.
8. **Prove every scene is drawn** before the final render: no scene still calls `crate::placeholder`
   (`grep -n "crate::placeholder" src/s_*.rs` prints nothing) and every scene in script.py has a
   dispatch arm in lib.rs. Keep the group list in HELPERS.md and tick each group off as it merges.
9. **Subtitles** (`python -I narration/make_srt.py out/<Video Name>.srt --review`, named like the
   mp4), then **render** with
   fframes' CPU renderer (see gotchas), wrapped in `timeout 1200`. An 18-minute video renders in
   ~3 min on a recent 8-core laptop. Run `python -I narration/glitch.py out.mp4` before handing it over.
10. **Place the subtitles** on the render: `python -I <local-tts skill>/scripts/place_srt.py
   "out/<Video Name>.srt" "out/<Video Name>.mp4"` (~20 s for 17 min). Each cue whose time span has a
   busy or moving bottom band (a quiz's options, a label being written low down) moves to the top with
   an `{\an8}` tag when the top is clearly quieter. `--report` lists the moved cues; burn a few in to
   check (`ffmpeg -ss T -i v.mp4 -vf subtitles=v.srt -frames:v 1 f.png`). Players that ignore the tag
   (YouTube) show the cue at the bottom as before.
11. **Deliver, then tidy up once the user approves.** A finished project is 3-10 GB, almost all of it build
   leftovers. When you hand the video over, give its path, the project's size, and one line: "When you're
   happy with it, I'll delete the build files and keep the video (frees ~N GB)." Get N from the dry run:
   `python -I <skill>/scripts/tidy_project.py <project>`. Nothing is deleted while the user may still ask
   for changes.
   - **When the user approves** ("looks good", "I'm happy", "that's final"), run
     `tidy_project.py <project> --apply` straight away and report what was freed. If they move on to
     something else without approving or asking for changes, ask once whether the video is final.
   - **The default (tidy)** deletes `target/`, `work/`, `check/`, `narration/cache/`, raw narration WAVs,
     draft renders, `__pycache__` and logs. It keeps the mp4 + srt and a small rebuild kit: `src/` (with
     `cues.rs`), `narration/*.py`, `audio/narration.wav`, `figs/`, `clips/`, `media/`, `tools/`, research
     notes. With the kit, a later visual fix is a `cargo build` (a few minutes from cold) plus a render,
     and no new voice. A wording change re-voices the whole script, since the take cache is gone: re-run
     the audit.
   - Add `--also <dir>` for this project's raw downloads that `figs/` and `clips/` were made from
     (`media_raw/`, `source_clips/`, a paper dump): the dry run lists what's left. Never delete anything
     outside the project folder, and never the shared template or another project.
   - **`--video-only`** moves the mp4 + srt to the project folder and deletes everything else. Use it only
     when the user asks for just the video. Any later change then means a rebuild from scratch.
   - Record in the project's memory note which level was applied, so a later session knows what's left.

## Gotchas

- **Render the final video with fframes' built-in CPU frame renderer** (the template's default). The
  Skia/Vulkan video path was unreliable over long renders: `MaxPerformance` pasted bands of other
  frames into ~3% of frames and once deadlocked after the last frame; even `OnePipeline` pasted 1-px
  streaks into ~200 frames. Short ranges and single previews were clean, so it only shows on a full run.
- **glitch.py** flags pixels that change and snap back within 1-4 frames at 480x270. Rolling
  counters give ~20-30 harmless events; look at the flagged frames. Playing video clips trip it too.
- **When the GPU is busy** (a game, another render), everything still runs on the CPU:
  `GGML_BACKEND=CPU` for the TTS (~4x slower), Whisper on the CPU, the CPU frame renderer. On Windows
  run each job at IDLE priority (`SetPriorityClass(..., 0x40)`; children inherit it) with fewer
  threads (`WHISPER_THREADS`, `RAYON_NUM_THREADS`) so the other app stays smooth.
- **Fonts.** Excalifont lacks → ← ↑ ↓ ✓ ✗ ≈ ⋆ (the kit draws them as strokes) and ² ³ √ µ ± Σ θ ≠:
  the whole label then falls back to bold Inter and clashes. In a label write "n×n", "theta", "A and B
  differ"; anything that is a formula goes through `math` (see Formulas). `inspect` flags the
  fallback. "÷" is fine. JetBrains Mono lacks the return sign: show newlines as a pilcrow. It also
  turns touching punctuation into ligatures (`<|endoftext|>` became triangles, `->` an arrow, `==` one
  bar): the kit's `mono` draws such strings one character at a time, so keep using it rather than a
  raw `<text>`. Copy `media/` (fonts) into every new project or every label falls back.
- usvg trims leading spaces in text: offset x by their width (the kit's `txt` does this).
- Coloured handwriting on white paper cards has poor contrast: use paper inks (`P_RED`, `P_BLUE`…) or
  `note()` (text on a dark backdrop).
- Camera zooms on figures: fill ~0.8 of the frame, not more; keep annotation text 15-20 px in figure
  space so it isn't huge after the zoom. Clamp camera keys so the view never leaves the figure.
- **Covers must be fully opaque and full width.** A backdrop that hides an earlier stage of a slide at
  opacity 0.92-0.99 leaves ghost text on a black board, and a narrow one leaks dimmed strokes at the
  edges. Start a backdrop on its first new element's word, not the beat start, or the board sits empty.
- Windows console is cp1252: print `ascii()` of strings that may hold unicode, or
  `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` (`python -I` ignores PYTHONIOENCODING).
- Regexes with `\b` written through a bash heredoc or `python -c` can become backspace characters:
  write such files with a file-writing tool, or check for `chr(8)`.
- **Rewording a finished video**: if it was tidied (step 11), `cargo build` first and expect a full
  re-voice. Keep each scene's beat count and every trigger word's occurrence;
  `words.py` must report 0 bad cues. Re-voice only changed lines, re-audit them, look at a strip of
  every changed scene.
- **Subtitles without a display map**: take each line's text from the unprompted audit transcript
  (which already writes "95%", "RTX 3090"), fix names with regexes, and read every line once: it can
  also catch a word missing from the script.
- **Blog posts with videos**: download the post's figures and clips into `figs/` and `clips/`; draw a
  playing clip in a frame (fit, play from a trigger time, caption), and loop short clips by restarting
  them. A 40-minute render with clips takes ~30 min on a CPU.
- **Sources that need a login** (e.g. X threads) don't load for a plain fetch: find the linked posts by
  search, or read them through a browser tool. Interactive examples in a blog often live in its JS
  bundles: parse them as data in Python rather than running downloaded JS.
