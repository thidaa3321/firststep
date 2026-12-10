# OPEN

## Waiting on the team lead

- [ ] "Go" to start building.
- [ ] Approve audit log retention (DRAFTS).
- [ ] Approve skipping our own mTLS gateway and doing the malware scan last (DRAFTS).
- [ ] Confirm the suspend switch is a must-have (DRAFTS).
- [ ] How much build time at the event? Pitch deck notes say about 7 hours
      (Day 1 13:00-15:30 and 16:00-17:30, Day 2 09:00-12:00). Proposal plans morning to evening.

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

None. Note: Docker was installed but not running on 10 Dec.

## Tasks, in blocking order

Owners follow the proposal. "Needs" = must be done first.

### Before Saturday
| # | Task | Owner | Needs |
|---|---|---|---|
| T1 | Repo skeleton, Docker Compose, `.gitignore` | Dayuth | go |
| T2 | API contract: endpoints and message shapes between web, backend, commune, GDI | Dayuth, Sophanit | go |
| T3 | Test data: families, twins, a missing item, an already-issued case | Thida | - |
| T4 | Read CamDigiKey integration guide; list what login returns | Thida | - |
| T5 | Backend: request, approval, status, timeline, withdraw | Dayuth | T1, T2 |
| T6 | GDI mock with seeded birth notices, parent-child match, gaps | Dayuth | T2, T3 |
| T7 | Signer and single-use token; GDI verifies it | Dayuth | T5, T6 |
| T8 | Parent screens: login (stand-in), new request, timeline, withdraw | Sophanit | T2 |
| T9 | Commune dashboard: queue, duplicate check, review, issue, status push | Sophanit, Dayuth | T5, T7 |
| T10 | End-to-end happy path working | All | T7, T8, T9 |
| T11 | Missing-item upload, forward, delete | Sophanit, Dayuth | T10 |
| T12 | Rejections: replayed token, wrong tracking number, suspended commune | Dayuth | T10 |

### Saturday
| # | Task | Owner | Needs |
|---|---|---|---|
| T13 | Get rules, judging criteria, simulations; adjust scope | Thida | 09:45 |
| T14 | Swap stand-ins for organisers' CamDigiKey and CamDX | Dayuth, Sophanit | T10, T13 |

### Finish
| # | Task | Owner | Needs |
|---|---|---|---|
| T15 | Khmer and English labels, rate limits, polish | Sophanit, Dayuth | T11, T12 |
| T16 | Demo script, update pitch deck, rehearse | Thida | T10 |
| T17 | If time: ClamAV, admin page | Dayuth | T15 |
| T18 | Freeze Sun 12:00, submit 13:00 | All | everything |

## Go-live (demo) checklist

- [ ] Fresh start with one command works
- [ ] Demo data seeded
- [ ] Login to "ready for collection" runs end to end
- [ ] Missing item reported, uploaded, reviewed
- [ ] Replayed token rejected on screen
- [ ] Wrong tracking number rejected on screen
- [ ] Suspended commune rejected on screen
- [ ] Works with organisers' CamDigiKey and CamDX
- [ ] Backup recording in case the live demo fails
- [ ] No secrets in git
- [ ] Submitted before Sun 13:00
