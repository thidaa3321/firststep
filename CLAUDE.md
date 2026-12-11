# FirstSteps

One approval, one birth certificate. A parent approves once on their phone, the
commune office gets the parents' data from GDI through CamDX, and the parent
visits once to collect the certificate.

- **For:** CamDX Hackathon 2026 (Ministry of Economy and Finance, Techo Startup Center)
- **Users:** parents; commune officers
- **Deadline:** submit **Sun 13 Dec 2026, 11:45-12:00**. Presentations from 13:00.
  (Revised agenda v1; checked 11 Dec.) Slot: 5 min demo, 2 min questions.
- **Team:** Loch Thida (lead, security, pitch), Mao Sophanit (frontend), Thy Dayuth (backend)

## Start of every session

1. Read this file and `docs/memory/STATE.md`. Trust them over your own memory.
2. Check `docs/memory/OPEN.md` for blockers and the next task.

## Rules

1. **Always discuss before building.** Say what you plan to build and any design choices,
   then wait for "go". A "go" covers only what was discussed. A new design choice means
   discuss again. "Should we...?" is a question, not approval.
2. Never claim how a tool or library behaves without reading its docs or source. Say "not checked".
3. Test what you build. A fact found by running beats a fact read.
4. When something breaks, read the actual error before theorising.
5. Lost time to a surprise? Add it to "Hard-won facts" the same day.
6. Before ending a session:
   - run `bash scripts/update-state.sh`
   - update `OPEN.md`, `LOG.md`, `DECISIONS.md` if anything changed
   - `git add CLAUDE.md docs/memory scripts/update-state.sh && git commit -m 'Update memory'`

Keep answers short. Answer first.

## The app

All code is in `mvp/`. One FastAPI server, plain HTML/JS web app, commune and GDI mocks
beside it. Follows `FirstSteps_MVP_Build_Plan.pdf`. The first Docker/Next.js skeleton was
removed on 11 Dec (in git history up to `4fdf876`).

```
Parent browser ── simulated CamDigiKey login
      │
      v
FirstSteps ── simulated CamDX (real HTTP) ──> Commune mock ──> GDI mock
```

Flow: parent enters tracking number(s) and approves → commune checks no
certificate exists → commune gets a 5-minute token from FirstSteps → GDI verifies the
token and parent-child match → GDI returns approved fields and gaps → parent
uploads only missing items → officer issues → parent collects.

## Conventions

- **Run:** `cd mvp && ../.venv/Scripts/python run.py` -> http://localhost:8000
- **Before every push:** `bash scripts/check.sh` (it resets the demo data)
- **Demo script:** `mvp/docs/DEMO-SCRIPT.md`
- **Deploy:** laptop for now. A cloud VM needs HTTPS first.
- **Secrets:** keys are generated into `mvp/keys/` on first run. Keys stay out of git.
- **Security:** real, not simulated. Follow `docs/SECURITY.md` for all code.
- **Interfaces:** endpoint table in `mvp/README.md`. Change it before changing code.
- **Test data:** invented families only, in `mvp/data/`.

## Forbidden

- Connecting to live government systems.
- Storing family records in FirstSteps. Only identity reference, tracking IDs, status, audit metadata.
- Sending or logging the parent's PIN, session or CamDigiKey credentials. Logs hold metadata only.
- Releasing data on a used, expired or unverifiable token. Fail closed.
- Different error messages for "tracking number not found" and "not your child".

## Where things are

- Proposal: `FirstSteps_Proposal.pdf` (repo root, not in git yet)
- Other documents, one folder up (`../`, outside the repo):
  - `Cambodia_2026_Inter_Ministerial_Prakas_on_Notification_of_Live_Birth.pdf`
  - `FirstStep.pdf`, `FirstStep_Hackathon.pptx` (pitch deck)
  - `Cambodia-Digital-Social-Protection-Platform-Version-1.0.pdf`
  - `SNAPSHOT-OF-CIVIL-REGISTRATION-AND-VITAL-STATISTICS-SYSTEMS-OF-CAMBODIA_-...pdf`
  - `leafletgeneraldepartmentidentification00.00.2015.pdf` (scanned, no text layer)
- Documents: `docs/README.md` lists them. Re-render diagrams to check them before pushing.
- Memory: `docs/memory/` (PLAN, STATE, OPEN, DECISIONS, DRAFTS, LOG)

## Hard-won facts

Every bug or surprise that cost more than 30 minutes. Verified only.

Format: **Symptom** / **Real cause** / **Fix**

### Windows blocks a Python library file
- **Symptom:** `ImportError: DLL load failed while importing _util_cy: An Application Control policy has blocked this file.`
- **Real cause:** Windows on the lead's laptop blocked a compiled file inside SQLAlchemy.
- **Fix:** the MVP uses Python's built-in `sqlite3` instead (D19). After adding any package, run the tests on the demo laptop.

## Scripts

| Script | What it does |
|---|---|
| `scripts/update-state.sh` | Rewrites `docs/memory/STATE.md` from what is actually in the repo and on this machine. Run with `bash scripts/update-state.sh`. |
| `scripts/check.sh` | Secret-file check, tests, vulnerability scan. |
