# God's Eye View on KVM4
Upstream: https://github.com/bilawalsidhu/gods-eye-view (Node 24 Vite app, port 4173). The compose runs the `node:24` image and clones upstream at a pinned commit (1d92040) at start, because the NIM and proxy-gate patches are sed edits against that exact source (the Hostinger Docker API does not start containers from a remote git build context).
Deployed via the Hostinger VPS Docker API as project `gods-eye-view` (host-network Traefik, `letsencrypt`).
URL `https://gev.srv1231216.hstgr.cloud`, basic-auth user `gev` (password held by the Head of QC, not in the repo).

## Project environment (set in hPanel → VPS → Docker manager → `gods-eye-view` → environment; never commit values)
- Required: `GEV_HOST`, `GEV_BASICAUTH` (apr1 hash, `$` doubled).
- Typed chat: a small router (`chat-router.mjs`, started in the container on 127.0.0.1:4180) tries NVIDIA NIM first (`NIM_API_KEY`, nemotron-3.5-lightning, then qwen4-35b) and falls back to OpenRouter free models (`OPENROUTER_API_KEY`) on timeout, 401/402/403/404/408/429 or 5xx. Image requests go to nemotron-3.5-super-vl (NIM, then OpenRouter). `OPENAI_CHAT_MODEL=auto` (default); a model ending `:free` goes straight to OpenRouter. At start-up the compose patches `server/providers/openai/chat.js` to call the router. Voice (OpenAI Realtime / Gemini Live) and the HUD summary (Responses API) are not covered; they need `OPENAI_API_KEY` or `GEMINI_API_KEY`.
- Data-provider keys (all optional, passed through): `AISSTREAM_API_KEY`, `CESIUM_ION_TOKEN`, `TOMTOM_API_KEY`, `MAPILLARY_CLIENT_TOKEN`, `OPENSKY_CLIENT_ID`/`_SECRET`, `GOOGLE_MAPS_API_KEY`, `GOOGLE_MAPS_SERVER_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`.
- Cameras: `CCTV_SOURCES_JSON` = the minified `cctv_sources.north_macedonia.json` (12 HLS feeds published on roads.org.mk's live-webcast page; the Hostinger API caps compose content at 8192 characters, so the pack rides in the environment).

NIM test of 21.12.2026 (plain chat + tool call): working — nemotron-3.5-lightning-30b-a3b, nemotron-3-nano-omni-30b-a3b-reasoning, nemotron-3.5-super-vl-120b-a12b, qwen4-35b-a3b, inkling-2-mini/small, laguna-xs-2.1 (tools only). 404 or timeout: the rest.
