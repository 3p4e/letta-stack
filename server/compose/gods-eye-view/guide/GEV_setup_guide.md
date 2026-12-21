# God's Eye View — setting up the remaining providers

Strip with screenshots: `GEV_keys_setup_strip.png`. URL `https://gev.srv1231216.hstgr.cloud/`, user `gev`.

## What already works (no key needed)
Typed chat (NVIDIA NIM, OpenRouter fallback, Gemini), flights/ADS-B and other keyless layers, 81 cameras (12 North Macedonia roads.org.mk, 69 Slovenian DRSI via nap.si).

## Keys you create yourself (one account each)
| Layer | Where | Variable |
| --- | --- | --- |
| 3D globe terrain/imagery | ion.cesium.com → Sign up → Access Tokens → Create token | `CESIUM_ION_TOKEN` |
| Live traffic | developer.tomtom.com → Sign in → Keys → new key with the Traffic API | `TOMTOM_API_KEY` |
| Street-level photos | mapillary.com/developer → Get an access token → register app → Client Token | `MAPILLARY_CLIENT_TOKEN` |
| Flights, higher limits | opensky-network.org account → API client | `OPENSKY_CLIENT_ID`, `OPENSKY_CLIENT_SECRET` |
| Voice | OpenAI key (the ones in `1.APIs.md` are revoked) or a Gemini key (set) | `OPENAI_API_KEY`, `GEMINI_API_KEY` |
| Ships | **aisstream.io closes on 31 December 2026**; no replacement without your own AIS receiver (AISHub) | `AISSTREAM_API_KEY` |

## Put a key on the server
1. hpanel.hostinger.com → VPS `srv1231216` → Docker → Docker Manager.
2. Project `gods-eye-view` → Edit → Environment.
3. Add each key as its own line `NAME=value`. Keep every line already there (`GEV_HOST`, `GEV_BASICAUTH`, `NIM_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `SI_CAMS`, `MK_CAMS`).
4. Deploy and wait about two minutes. Sign in again.

If Claude redeploys through the API it re-sends the environment it was given: tell it the keys you added, or it overwrites them.

## Cameras: what is and is not possible
- Slovenia: state-road snapshots included (CC BY-SA 4.0). DARS motorway cameras are not reachable from the build host.
- Flanders: the Vlaams Verkeerscentrum shows camera video, but its player says "Content embedding is niet toegelaten op deze site", so GEV cannot show it. Not added.
- Brussels, Wallonia: no public image feed found.
- Belgium street level: Panoramax photos (built into GEV; not checked in the UI).
- Kočani, Skopje: no municipal feed found; Skopje's Safe City cameras are police enforcement cameras.
