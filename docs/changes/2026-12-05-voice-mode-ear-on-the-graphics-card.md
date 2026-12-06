# Voice Mode, the Ear on the graphics card · 5 December 2026

Released in [v1.102.0-beta.1](2026-12-05-v1.102.0-beta.1.md): this work follows v1.101.0 ([release record](2026-12-03-v1.101.0.md))
and days 4 and 5 ([change record](2026-12-04-voice-mode-days-4-5.md)).

After days 4 and 5 were pushed, Angela asked to fix the gap found on the way: the Ear never
wrote words down on the graphics card. Her decisions: NVIDIA's cuBLAS 12 goes into her voice
files, and it is downloaded on this computer to measure the real gain. How to use it:
[Voice Mode](../voice-mode.md).

## The cause

faster-whisper runs on ctranslate2 4.8.0, built for CUDA 12: on the graphics card it needs
`cublas64_12.dll` (and `cublasLt64_12.dll`). Nothing gave it that: this computer has the CUDA
13 toolkit, and her voice files brought only CUDA 13 libraries, for Kokoro. Every first
recognition on the card failed with *"Library cublas64_12.dll is not found or cannot be
loaded"*, and the Ear went on with the processor, in source and installed builds, in both
editions.

## Decisions

* **The graphics card is a boost, never a requirement.** Only a computer with an NVIDIA card
  and her voice files listens on the card. Without either, the Ear listens on the processor
  exactly as before; nothing has to be turned on or off.
* **cuBLAS 12 goes into her voice files** (Angela's choice): NVIDIA's `nvidia_cublas_cu12`
  12.9.2.10 wheel from PyPI, 553 MB, pinned to PyPI's SHA-256. Her own voice grows from about
  1.5 GB to about 2.1 GB.
* **Beside the pack, not inside it.** It is unpacked into
  `%LOCALAPPDATA%\Tlamatini\voice_packages\her_voice_ear`: the speaking worker puts every
  NVIDIA folder inside `her_voice` on its own path, and two cuBLAS versions must not meet in
  one process.

## What changed

* `agent/voice_packs.py`: version 2 of her voice files, with the cuBLAS 12 wheel; an earlier
  version downloads only what it lacks (its unpacked wheels and model files stay); `ear_dir`,
  `needed_bytes` and `ear_dll_dirs` (the folders the Ear loads from, only when her voice
  files are installed); the install waits, at most 60 s, while Windows' antivirus still holds
  a new file, instead of throwing a finished download away.
* `agent/voice_mode_runtime.py`: the listening worker gets `TLAMATINI_EAR_DLL_DIRS` and those
  folders first on its `PATH`, logs which library it has, and starts again once when her
  voice files' cuBLAS 12 arrives while it runs.
* `agents/whisperer/voice_ear_worker.py`: asks Windows to report a library that cannot be
  loaded instead of showing its "Bad Image" box (`quiet_loader_errors`), then loads cuBLASLt
  and cuBLAS 12 by full path before faster-whisper starts (`load_ear_libraries`).
* `static/agent/js/voice_mode_config.js`: her voice files are described as about 2.1 GB, for
  an NVIDIA graphics card: her own voice, and faster listening.
* `agent/test_voice_packs.py`: the new pin, version 1 to 2, the Ear's folder, the worker's
  environment and restart, the libraries loaded by full path, no box from Windows, and the
  wait for a held file.

## Seen along the way

* **A Windows box stopped a test.** The first test of a damaged library loaded a fake
  `cublas64_12.dll` through Windows' own loader, and Windows showed its *"Bad Image"* box
  (0xc000012f); the test waited until Angela clicked OK. The test now uses a stand-in, and the
  Ear asks Windows not to show that box: a broken library is reported, and the Ear listens on
  the processor.
* **Windows' antivirus held new files.** In one test run, moving a folder that had just been
  unpacked failed with *"Access is denied"* once in each edition, at random: the antivirus was
  still reading the new libraries, and the install threw the finished download away. It now
  waits.

## Checks

* Unit tests, visible console, both editions: 246 tests each, ruff and ESLint, all passing
  (5 December, 00:27). The run before the wait was added failed one test in each edition with
  *"Access is denied"*.
* A deliberately broken cuBLAS file, loaded through Windows' real loader with the Ear's
  setting, was refused in 0.00 s with no box, in both editions.
* The real update on this computer: her voice files went from version 1 to 2 in 37 s (553 MB
  from PyPI, checked against its SHA-256); `her_voice_ear` holds `cublas64_12.dll` (102.5 MB)
  and `cublasLt64_12.dll` (668.7 MB).
* The gain, with the worker's own Recognizer, the Whisperer model "base", on an RTX 4070,
  median of 5 runs, the same words both ways:

  | Sentence | Graphics card | Processor (before) | Faster |
  |---|---|---|---|
  | 3.1 s of speech | 78 ms | 782 ms | 10.0× |
  | 9.8 s of speech | 172 ms | 891 ms | 5.2× |

  The processor used 4 threads, as the Ear does on this computer. The sentences were English,
  made with Windows' own voice.

## Not checked yet

* A live Talk session in the browser with the Ear on the card (the measurement used the
  worker's own code, not a whole session).
* Larger Whisperer models: only "base" was measured.
* An installed (frozen) build: no build was made.
* The Mic button, the Whisperer agent and Video-Analyzer also use faster-whisper; this change
  does not give them cuBLAS 12, so they still go on with the processor after the card's first
  failure.
