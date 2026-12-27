# VoxCPM 2 on KVM4

[VoxCPM](https://github.com/OpenBMB/VoxCPM) — a tokenizer-free TTS / voice-cloning model
(`openbmb/VoxCPM2`, 2B parameters) — deployed through the Hostinger VPS Docker API, the
same pattern as `server/compose/gods-eye-view/`: that API does not build from a remote git
context, so a plain `python:3.11-slim` image clones the pinned upstream commit into a named
volume on first boot and installs it there.

**No build step at deploy time.** `docker-compose.yml`'s `content` is sent to
`POST /api/vps/v1/virtual-machines/1231216/docker` with `project_name: "voxcpm"`, and
`VOXCPM_HOST`/`VOXCPM_BASICAUTH` go in `environment` (8192-char limits apply to both, same
as GEV; this project is far under them since it needs no inline camera/provider packs).

## Hardware reality

KVM4 is 4 vCPU / 16 GB RAM, **no GPU**, shared with every other stack on the box (ragflow,
litellm, pp-docengine, …). VoxCPM2's own README asks for CUDA ≥ 12.0 and ~8 GB VRAM. Neither
exists here. `app.py --device auto` resolves through `cuda → mps → cpu`
(`src/voxcpm/model/utils.py:resolve_runtime_device`), so it falls back to CPU cleanly — but
CPU inference of a 2B-parameter model is **slow**: expect tens of seconds to a couple of
minutes per generation, not real-time. `mem_limit: 12g` on the container keeps a heavy run
from starving the other services on the box; it does not make it fast.

If low-latency TTS is ever needed, this is the wrong box for it — point VoxCPM at a GPU
instance instead.

## Confirmed working, with a real limit

A short sentence (~10 words, 10 diffusion steps) generates real audio reliably in a couple
of minutes, verified end-to-end via an in-container self-test (`VOXCPM_SELFTEST=1`; see the
compose file) that hits `127.0.0.1:8808` directly, bypassing Traefik/TLS/this session's
proxy — the public HTTPS route doesn't hold up for a long-lived SSE response (see below).

A longer sentence (~50 words, 358 diffusion steps at the model's default step count)
**repeatedly crashed the container partway through** (around step 38/358, every attempt)
and restart-looped under `restart: unless-stopped`, burning real CPU on the shared box every
few minutes until it was stopped. The exact failure point was never pinned down with a clean
traceback — no kernel OOM line reached the log, unlike the `mem_limit: 8g` crash below — but
it is consistent with the full model + denoiser stack outgrowing available memory partway
through a long CPU-only diffusion run. `VOXCPM_SELFTEST` defaults to `0` so a plain redeploy
doesn't retrigger that loop. **Longer-form generation on this box is not reliable yet** —
treat anything past a short sentence as unproven until this is revisited (more memory
headroom, a lower `dit_steps`, or real GPU hardware).

The public endpoint is also fragile for anything long-lived: Gradio's SSE result stream
(`GET /gradio_api/call/generate/{event_id}`) doesn't survive this session's agent-proxy for
a multi-minute connection, and VoxCPM's own Starlette app crashes outright on a client
disconnecting mid-stream (`RuntimeError: Caught handled exception, but response already
started.`, uncaught, kills PID 1) — so a dropped browser tab mid-generation can take the
whole container down. That's an upstream robustness gap, not something fixed here.

## What's pinned and why

Upstream commit `300e4260b509066151d623dc9c0aa922cf82232b` (2026-12-25). GEV's compose
already taught this lesson once: tracking a fast-moving upstream `HEAD` broke its sed
patches when the repo moved under it. Bumping the pin here means re-reading the new
`app.py`'s CLI flags before changing the commit, not just swapping the SHA.

There is no official inference Dockerfile upstream — only `docker/Dockerfile`, which builds
the **LoRA training** web UI (`lora_ft_webui.py`, port 7860), not the inference demo
(`app.py`, port 8808). This compose targets `app.py` directly.

## Endpoint

`https://voxcpm.srv1231216.hstgr.cloud/` — Basic Auth, credentials generated at deploy time
and not committed. The Gradio UI's "Generate" button is also exposed as a Gradio API
endpoint (`api_name="generate"`); there is no separate REST server. For an OpenAI-compatible
`/v1/audio/speech` endpoint, upstream's README points to a third-party project
(`vllm-omni`), not shipped here.

## Model weights

`openbmb/VoxCPM2` downloads from Hugging Face lazily, on first generation, into
`HF_HOME=/home/voxcpm/models` (a named volume, so it survives redeploys of the app code
volume). No exact on-disk size is published; budget several GB.

## Capabilities and potential use cases

VoxCPM2 is a tokenizer-free, context-aware TTS model, not a fixed-voice narrator:

- **Text-to-speech from a text prompt alone** — no reference audio required; the model
  infers a voice from the `control_instruction` and text itself.
- **Voice cloning from a reference clip** (`reference_wav` + `use_prompt_text`/`prompt_text`
  in the Gradio API) — clone a specific speaker's voice from a short sample rather than
  pick from a fixed voice bank.
- **Denoising** (`denoise` flag, backed by the ZipEnhancer model via `funasr`/`modelscope`)
  — cleans a noisy reference clip before cloning from it; this is the part that loaded
  eagerly at startup and drove the memory/version chasing in this deployment.
- **Configurable generation** — `cfg_value` (classifier-free-guidance strength),
  `do_normalize`, `dit_steps` (diffusion step count, which is what made the long-sentence
  test so slow and ultimately unstable here), and `seed` for reproducibility.

Realistic use cases **given this box's CPU-only, short-sentence-only reality**: short
voiceover lines, notification/alert audio, prototyping a cloned voice before deciding
whether to invest in GPU hardware, or batch-generating short lines offline (queued, not
interactive) where a couple of minutes of latency per line is acceptable. It is **not**
currently fit for: real-time or interactive TTS, long-form narration (audiobooks, full
scripts), or anything a dropped connection could leave in a half-finished state, given the
crash-on-disconnect behavior above.
