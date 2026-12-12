# LOG

## 2026-12-10: memory setup
- Read the proposal. Read the pitch deck and Prakas 4772 text. Only keyword-searched the
  two background reports. GDI leaflet is scanned and was not read.
- Got answers: code allowed before the event; organisers simulate CamDX and CamDigiKey;
  we simulate the commune dashboard; parent-child match via the birth notice.
- Created `CLAUDE.md`, `docs/memory/`, `scripts/update-state.sh`.
- Wrote task list in OPEN.md. No app code yet.
- Broke: nothing.

## 2026-12-10: merge, then task 1 (skeleton and API contract)
- Merged memory branch to main and pushed.
- Team lead: go, use the suggestions, and security must be real (D8 to D12).
- Built: Docker Compose with web, backend, commune, gdi, db, redis; security baseline for
  Python services and web; `docs/API.md`; `docs/SECURITY.md`; `make-env.sh`, `check.sh`.
- Added beyond the proposal: token redeem step (D13).
- Tested: `check.sh` passes (11 tests, no known vulnerabilities); all containers healthy;
  routing, headers, ports and network isolation checked by hand.
- No business features yet.
- Broke: Docker Desktop self-update killed the engine mid-download (see Hard-won facts).
- Team lead: always discuss before building (CLAUDE.md rule 1).

## 2026-12-10: fake GDI and commune databases
- Team lead asked for them; SQLite agreed (D16).
- GDI birth notice table follows the Prakas Annex 1 form. Six notices, ten parents, four marriages.
- Commune: two communes, two officers (no passwords), one already-issued certificate.
- Tested: 21 tests pass; both load in Docker; restart keeps data; reset works.
- Broke: nothing.

## 2026-12-10: architecture, design and technology documents
- Team lead agreed: Mermaid diagrams, keep redeem step (D13), match parent by phone plus name (D7),
  summary for judges.
- Wrote `docs/ARCHITECTURE.md`, `DESIGN.md`, `TECHNOLOGY.md`, `docs/README.md`. 11 diagrams.
- Tested: every diagram rendered with mermaid-cli 12.2.0 (using Edge) and looked at.
- Proposed, not reviewed: FirstSteps tables, missing-item codes, which states can expire.
- Broke: nothing.

## 2026-12-11: built the MVP
- Team lead: follow the new build plan, build frontend and backend, no prototype source exists.
- Built `mvp/`: FirstSteps API, simulated CamDX, commune and GDI mocks, signed tokens, web app
  rebuilt from the prototype site, split demo screen, offline backup, README, data dictionary,
  demo script. Decisions D18-D21.
- Tested: 42 end-to-end tests pass, also after a fresh install in an empty folder. Demo clicked
  through in headless Edge three times in a row; duplicate, not-your-child, collect, withdraw,
  wrong PIN, Khmer, offline backup also run.
- Not tested: a real phone, other browsers, a second laptop, Khmer wording by a reader.
- Found: submission is 11:45-12:00 Sunday, not 13:00.
- Broke: Windows blocked a SQLAlchemy file; switched to sqlite3.

## 2026-12-11: fixes, cleanup, merge to main
- "GDI released nothing" was made-up tracking numbers, not a bug. The form now starts with the
  parent's sample numbers and a refusal says what to do.
- Added a "Collected" counter; tightened auto-refresh.
- Removed the old skeleton (D22) and merged `mvp` into `main`.


## 2026-12-12: MOI data from the organisers' CamDX sandbox
- Read the judging criteria PDF. Gaps: deck, C1.4 interoperability/DPI wording, backup recording.
- Read sbh-api.tsc.gov.kh/openapi.json and the sbh-wiki pages; downloaded the public dataset
  (SHA-256 matched). Sandbox: read-only GET, bearer token per team, MOI routes under /moi/open-api/v1.
- Found: only one unregistered birth in the sandbox (BIRTH-NOTICE-0007, father PERSON-0007, child
  PERSON-0060); birth notices name one parent; no nationality, address, time or weight.
- Built D23-D26. 48 tests pass, 3 live tests skipped (no token yet). Checked screens in headless
  Edge against the stand-in sandbox, online and offline.
- Not tested: the real sandbox (no token). The API's id format (`PERSON-0007` vs the dataset's
  `DEMO-PERSON-0007`) and field names come from the spec, not a live call.
- Broke: nothing.
- Later 12 Dec: team token added to `mvp/.env`. Live tests pass (ids are `PERSON-0007`,
  `BIRTH-NOTICE-0007`, not the dataset's `DEMO-` form). `data/sandbox_copy.json` matches the live
  records exactly. Full officer flow run in Edge against the live sandbox: all 6 sandbox calls 200.
  Token found in no log, page or server output.

## 2026-12-12: four demo scenarios, unnamed baby
- Built D27. Team mock births 9001/9002 for real sandbox couples; `data/sandbox_copy.json` refreshed
  from live replies. 57 tests pass. All four scenarios run live against the sandbox; name form and
  officer review checked in Edge.
- Found: scenario 3 shows "Already requested" instead of "Not verified" if Kosal's request for the
  same number is still open. Demo script now says Reset before each scenario. See OPEN.
- Broke: nothing.
