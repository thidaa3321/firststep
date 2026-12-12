# OPEN

## Waiting on the team lead

- [ ] Try the MVP (`cd mvp && ../.venv/Scripts/python run.py`) and say what to change.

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
| N8 | Record the full demo as a backup (criteria accept captured evidence) | All |
| N9 | Re-render `mvp/docs/data-flow.png`: it still shows GDI and invented data | Thida |
| N10 | Deck slide on interoperability and DPI (criterion C1.4, 10%) | Thida |
| N11 | Khmer check now includes new strings: MOI = ក្រសួងមហាផ្ទៃ, "added by team" note, persona stories | Sophanit |
| N12 | Click through the new 3-minute run in Edge (`mvp/docs/DEMO-SCRIPT.md`); Khmer check of the push texts, **Fix number**, "Submitted" (បានដាក់ស្នើ) and "Please use the correct tracking number" | Thida, Sophanit |

Not built (decided to skip): rate limits, commune kill switch, HTTPS, officer passwords.

## Waiting on organisers

- Optional: will the sandbox get a second parent on birth notices?
- Answered 12 Dec: judging criteria and submission list (`CamDX_Applicant_Judging_Criteria.pdf`);
  CamDX = bearer-token sandbox (wiki); CamDigiKey and signatures not required by the criteria.

## Open, not blocking the MVP

- **Privacy gap (decide):** the commune's duplicate check runs before MOI checks that the child is
  the parent's. So a stranger who enters another family's number sees "Already issued" or
  "Already requested", not "Not verified". That tells them the number is real, which breaks the
  rule "same message for not found and not your child". Possible fix: show the parent a neutral
  status for duplicate/conflict, or let MOI check ownership first.

- Real MOI: does it hold both parents on a birth notice, nationality and address?
- Sandbox has one unregistered family, so the full demo path works once per reset.
- After an officer verifies a missing document, record it in the registry so no parent supplies it twice (planned, not built).
- Ministry of Interior authorisation for GDI to release parent data.
- Official Khmer text of Prakas 4772 not checked against the English copy.

## Blockers

None.

## Go-live (demo) checklist

- [x] Fresh start with one command works (11 Dec)
- [x] Demo data seeded (11 Dec)
- [x] Login to "ready for collection" runs end to end (11 Dec)
- [x] Missing item reported, uploaded, reviewed (11 Dec)
- [x] Replayed token rejected (11 Dec). Removed from the screen on 12 Dec (team lead); still enforced and tested
- [x] Wrong tracking number rejected on screen (11 Dec)
- [x] Works against the organisers' CamDX sandbox with our token (12 Dec)
- [ ] Backup recording in case the live demo fails
- [ ] No secrets in git
- [ ] Submitted before Sun 11:45
