# 07.12.2026 — CoQ-PP_26-173 and the CC042601 packaging date carried into the DocEngine

The user asked (07.12.2026): *"If this certificate of quality is not added in the certificate register and certificate
creation features of the document engine please add it there also"*, then *"Ok proceed with it"*.

## What was done

| Step | Result |
| --- | --- |
| letta-stack PR #91 merged to `main` | `22ac7bc`. It carries CoQ-PP_26-173, CC042601's packaging date and the DD082601 curing IPC memo; CI was 7/7 green |
| Engine database snapshot (KVM4) | `/opt/wwf-deploy/pp-docengine-db_pre-coq173_202612071544.sql.gz` (gzip valid) |
| Desk clone `/opt/wwf-deploy/desk/letta-stack` | `61c75c0` → `22ac7bc`. Shallow fetch, then `checkout -B main FETCH_HEAD`; the clone had no local changes. Anonymous fetch works because the repository is public |
| `tools/import_desk_register.py --apply --replace` (no `--force`), run in `pp-docengine` | CoQ 173, of which 92 sent and frozen, 76 draft, 5 withdrawn, 46 superseded. iCoA 158, QCSP 58, lots 90. The replace guard found no engine work to lose |

## Checked in the live engine

- `/certs?q=CoQ-PP_26-173` and `/certs/lots/P060472` list -173 as a draft, dated 26.08.2026, for JD032601 (Jelly Donuts).
- `/certs/registers/coq` has 173 rows. -173 is JD-I, 21.17 %, from ППК26139; -166 is CC042601, 14.90 %.
- `/certs/{id}/page` builds -173. The page carries 21.17, P060472, ППК26139, 26.08.2026, 477/0929/26 and 4374/2026.
- In the database, -166 shows iCoA issue 17.08.2026, and iCoA-PP_26-166 is dated 17.08.2026.
- The New Certificate wizard (`wizard_initials`) lists -173 as JD032601's initial.
- `/certs/{id}/check` gives one hard finding, `issuance_order`: 26.08.2026 sits between -105 and -106. This is the same
  out-of-order case as the desk's `ISSUANCE_ORDER_CHECK_2026-12-07.tsv`. That list is with the Head of QC, and nothing was renumbered.

## eCoA store: uploaded, not read

The three JD032601 certificates were downloaded on KVM4 from the link-shared Drive eCoA folder. Each was checked as a PDF of the expected size, then registered with `store.register_upload`:

| Certificate | Engine id | State |
| --- | --- | --- |
| CNP ППК26139 (19.08.2026) | `f30168d1-3372-4b45-9024-0b4904a4c590` | received |
| IPH-MB 477/0929/26 (04.08.2026) | `5d23988d-f3bc-4887-8aee-16c41d721a97` | received |
| IPH 4374/2026 (11.08.2026) | `0a03d428-92c0-4b72-a49c-026a437cb342` | received |

The engine's own two reads refused: `ECOA_READ_BASE_URL` and `ECOA_READ_API_KEY` are not configured in production.
The desk holds one read of each certificate. Sending it twice as "two reads" would fake the engine's two independent reads, so it was not sent.
Until the three are read and then verified by two different people (four-eyes), the wizard offers no eCoA for JD032601.

## The renderer, the same day

The KVM4 `gotenberg` container was restarted on the user's word while a Carlito-for-Calibri render was diagnosed.
The cause was this session's access to the renderer, not the renderer itself:
- `GOTENBERG_URL` answers 401 without credentials, so `pp_render` fell back to local LibreOffice.
- The kvm4-runner's `/file/write` and `/shell` run in two different containers, so the runner path could not find the file.

The memo PDF was rendered with the same conversion the runner path performs, with the DOCX passed inline in one `/shell` call.

Open Brain: `d2f2e5a8-94ac-4086-b433-728bbcf1b4cd` and the record of 09.12.2026 (`metadata.source = claude-code-desk`).
