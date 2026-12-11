# OPEN

## Waiting on the team lead

- [ ] Try the MVP (`cd mvp && ../.venv/Scripts/python run.py`) and say what to change.
- [ ] Commit and push `mvp/` so the team can get it (not committed on 11 Dec).

## Next, in order (submit Sun 11:45)

| # | Task | Owner |
|---|---|---|
| N1 | Find one sourced figure on birth registration for the opening slide | Thida |
| N2 | Update the deck: problem, users, value, data-flow picture (`mvp/docs/data-flow.png`), data dictionary, built vs simulated, pilot path | Thida |
| N3 | Run the MVP on a second laptop from the README | Dayuth |
| N4 | Second person reads signing, token and session code (SECURITY.md section 3) | Dayuth |
| N5 | Check the Khmer wording on screen | Sophanit |
| N6 | Fill in "work during the event" in `mvp/README.md` | All |
| N7 | Rehearse `mvp/docs/DEMO-SCRIPT.md` three times | All |

Not built (decided to skip): rate limits, commune kill switch, HTTPS, officer passwords.

## Waiting on organisers (Sat 12 Dec)

- Q1. What does the CamDigiKey login return, and how do we verify it?
- Q2. Does CamDigiKey support per-action approval with a PIN?
- Q3. How does the CamDX simulation authenticate institutions?
- Q4. Judging criteria, and what exactly to submit.

## Open, not blocking the MVP

- Does real GDI store the tracking number, and which parent records does it hold?
- Ministry of Interior authorisation for GDI to release parent data.
- Official Khmer text of Prakas 4772 not checked against the English copy.

## Blockers

None.

## Go-live (demo) checklist

- [ ] Docker started early on demo day, no update pending
- [x] Fresh start with one command works (11 Dec)
- [x] Demo data seeded (11 Dec)
- [x] Login to "ready for collection" runs end to end (11 Dec)
- [x] Missing item reported, uploaded, reviewed (11 Dec)
- [x] Replayed token rejected on screen (11 Dec)
- [x] Wrong tracking number rejected on screen (11 Dec)
- [ ] Works with organisers' CamDigiKey and CamDX
- [ ] Backup recording in case the live demo fails
- [ ] No secrets in git
- [ ] Submitted before Sun 11:45
