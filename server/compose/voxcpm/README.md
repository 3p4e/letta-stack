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
minutes per generation, not real-time. `mem_limit: 8g` on the container keeps a heavy run
from starving the other services on the box; it does not make it fast.

If low-latency TTS is ever needed, this is the wrong box for it — point VoxCPM at a GPU
instance instead.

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
