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

## 2026-12-12: confirm before sending, timeline colours, rotating QR
- Parent must tick "I have checked that everything is correct" before sending a name or document;
  editing the name clears the tick. Timeline: green done, yellow waiting, red problem, grey withdrawn.
  Sign-in QR rotates every 30 s with a seconds countdown.
- Checked in Edge against the live sandbox. Found and fixed: our `.name-request input` rule stretched
  the checkbox.

## 2026-12-12: removed the replay-attack demo
- Team lead: remove the "Security test: replay attack" box and its function from the web app.
  Removed the box, the commune `/replay` endpoint and the offline version. MOI still refuses a used
  token; `test_used_token_is_refused` checks it directly. Sample-number box text removed earlier;
  quick-fill buttons removed with it, waiting on the team lead whether to restore them.

## 2026-12-12: twins account, quick-fill buttons back
- Account 5 MEAS Visal (PERSON-0062): team mock twins 9003/9004; wife SENG Raksmey and marriage
  CERT-3000 from MOI; her expired ID filled with TEAM-DOC-0061. Ran live: two certificates.
- Quick-fill buttons restored, labelled only with their numbers (team lead: remove text, not function).

## 2026-12-12: log shows CamDX on every hop; PIN auto-filled; number buttons removed
- Team lead: every institution routes through CamDX and the log must show it. Audit: all 9 calls
  between FirstSteps, commune and MOI already used our simulated CamDX; MOI data reads used the
  organisers' CamDX sandbox. Log lines now read "A → CamDX → B" / "A → CamDX sandbox → MOI registry".
- Sample PIN pre-filled. Quick-fill number buttons removed (auto-fill kept), at team lead's request.


## 2026-12-12: one-run demo (D28)
- Demo screen: phone + log only; simulated officer in `demo.js` runs the commune steps. Push banner
  in the parent app. **Fix number** on a refused request. Twins data: team mother, no marriage,
  second twin unnamed. Only MEAS Visal on sign-in.
- Ran: 60 tests pass; `check.sh` passes; offline backup played end to end in Node; real `demo.js`
  officer loop run in Node against the live server and sandbox: refused ~6 s, gaps ~5 s after the fix,
  ready ~3 s after sending. Not yet clicked through in a real browser.
- Team lead feedback: refused-request text now "Please use the correct tracking number from your
  child's birth notice"; no "Simulated push" tag on the banner; a closed request's timeline shows
  only the closing line; "Bring your identification" removed from the pickup box.
- Team lead: status "Received" renamed "Submitted"; first timeline line "...request submitted".
  Sign-in card shows the name only. Branches: GitHub has only `main` (mvp deleted); local
  `setup-memory` kept at the team lead's request.

## 2026-12-12: interoperability (D29)
- Consent token names MOI fields; MOI releases per field; JSON Schemas published; mapping table
  with ISO 8601 / ISO 5218 / ISO 3166 in DATA-DICTIONARY (5218 and 3166 mapped, not sent yet).
- Ran: 69 tests pass (9 new); offline data unchanged after regeneration; live run against the
  sandbox: same timings, log shows the 17 field names, ids masked.
- Log: one line per call; MOI's registry reads indented under the commune's "Request data from
  MOI" (sent/reply order kept on the server as seq/end_seq). Two-lines-per-call tried first;
  team lead found it ugly.

## 2026-12-13: addresses from the sandbox; mock data in the log
- Sandbox openapi.json: route names are operationIds (`moiGetPerson`…), no titles. Log label
  "MOI: read person" → "MOI: person record"; "parent's birth notices" → "child's birth notice (check parent)".
- Found `/people/{id}/residences` (area_id) and MOP `/mop/open-api/v1/geo-areas` (code list GEO-0.2,
  Khmer + English, commune → district → province). Parent address now from these; team text only
  when no residence. Consent field `parent:Residence.area_id` replaces `parent:Person.ext_address`.
- MOI logs one local line "Team mock data (local file)" under the release: field names and counts only.
- Ran: 68 flow tests + 3 live pass; offline replay ok; live run: Visal's address from sandbox.
- 13 Dec: duplicate check dropped (D30); commune "accept request" in its place. 5 duplicate tests
  removed; schema regenerated; offline replay ok.
