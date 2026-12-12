# Demo script (5 minutes)

**Before you start:** check `mvp/.env` has the CamDX sandbox token. Run `python run.py`, open
http://localhost:8000 in Chrome or Edge, make the window full screen (F11), press **Reset demo**.

Sample PIN everywhere: **246810**. **Press Reset demo before each scenario.** The scenarios share
birth notices, so an open request from one can change what the next one shows.

## The four accounts

| # | Account | Birth notice | What it shows |
|---|---|---|---|
| 1 | **CHAN Vichet** | `BIRTH-NOTICE-9001` (new baby, team mock) | Normal: parents, IDs and marriage all from MOI. No gaps, certificate straight away |
| 2 | **OUK Kosal** | `BIRTH-NOTICE-0007` (sandbox) | Missing info: MOI has no marriage record, parent uploads it |
| 3 | **SENG Raksmey** | `BIRTH-NOTICE-0007` (Kosal's child) | Wrong child: MOI finds the notice is not hers and releases nothing |
| 4 | **TEP Socheata** | `BIRTH-NOTICE-9002` (new baby, team mock) | Baby not named yet: after the check, the commune asks the parent for the name |

## Main run

| Time | Do | Say |
|---|---|---|
| 0:00 | Slide | The problem: several documents, repeat visits |
| 0:45 | Phone: **CHAN Vichet** → PIN → **Confirm identity** → **New request** → **My birth notices** → **Review request** → tick → **Approve with PIN** → PIN → **Approve** | "One approval. He sees exactly what will be shared." |
| 1:15 | Officer: open the case → **Run duplicate check** → **Fetch from MOI** → tick → **Issue certificate(s)** | "The commune asks MOI through CamDX. Everything is there: parents, IDs, marriage. Certificate issued, one visit." Point at the **CamDX sandbox** lines in the log |
| 1:45 | Phone: **New request** for the same number again. Officer: **Run duplicate check** | "Ask twice and the commune sees a certificate already exists." |
| 2:15 | **Reset demo** → **OUK Kosal** → request → officer: check → fetch | "MOI has no marriage record, so Kosal is asked for that one item." |
| 2:45 | Phone: **Send sample certificate**. Officer: **Accept** → tick → **Issue certificate(s)** | "Only the missing piece, nothing else." |
| 3:15 | **Reset demo** → **TEP Socheata** → request → officer: check → fetch. Phone: type the name → **Send name for review**. Officer: **Accept** → issue | "The baby had no name on the birth notice. The parent names her later; the officer reviews it." |
| 4:00 | Slides | What is built, what is simulated, impact, how it rolls out |

## If a judge asks to see more

| Ask | Show |
|---|---|
| "What if it is not their child?" | Reset → **SENG Raksmey** → **My birth notices** (Kosal's number) → approve → officer checks and fetches → MOI releases nothing |
| "A made-up number?" | Any parent → **A made-up number** → same refusal, same wording |
| "Stolen token?" | After any fetch: officer **Replay used token** → click the red log line |
| "Can the parent change their mind?" | Approve, then **Withdraw approval** before the officer fetches |
| "Khmer?" | The **ខ្មែរ** button |

## If something goes wrong

1. Press **Reset demo**.
2. Officer sees "MOI (CamDX sandbox) did not answer": the sandbox or the venue network is down.
   Nothing was released. Try once more, then play the backup recording.
3. Officer sees "refused our team token": the token in `mvp/.env` is wrong or expired.
4. Server broken: stop it (Ctrl+C), run `python run.py` again.
5. Server will not start: double-click `app/static/index.html`. Same clicks, offline, using a
   saved copy of the sandbox records. Say it is the offline backup.
