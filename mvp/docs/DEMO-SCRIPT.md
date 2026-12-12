# Demo script (5 minutes)

**Before you start:** check `mvp/.env` has the CamDX sandbox token. Run `python run.py`, open
http://localhost:8000 in Chrome or Edge, make the window full screen (F11), press **Reset demo**.

Sample PIN everywhere: **246810**

| Time | Do | Say |
|---|---|---|
| 0:00 | Slide | The problem: several documents, repeat visits |
| 0:45 | Phone: **OUK Kosal** → PIN → **Confirm identity** | "Kosal just had a baby. He signs in with CamDigiKey, simulated here." |
| 1:15 | **New request** → **My birth notices** → **Review request** → tick the box → **Approve with PIN** → PIN → **Approve** | "One approval. He sees exactly what will be shared." |
| 1:45 | Officer: open the case → **Run duplicate check** → **Fetch from MOI** | "The commune asks MOI through CamDX: no birth record exists. Then a 5-minute, one-use token, and MOI answers." Point at the **CamDX sandbox** lines in the log: "these are live calls to the organisers' sandbox." |
| 2:30 | Point at the certificate data, then the phone | "Father, child and ID come from MOI. The pink stars are our mock data where the sandbox has gaps. MOI has no marriage record, so Kosal is asked for that one item. Nothing else." |
| 2:45 | Phone: **Send sample certificate**. Officer: **Accept document** → tick the box → **Issue certificate(s)** | "Kosal visits once, with this code." |
| 3:30 | Officer: **Replay used token** → click the red log line | "If someone steals that token and tries again, MOI refuses." |
| 4:00 | Slides | What is built, what is simulated, impact, how it rolls out |

## If a judge asks to see more

| Ask | Show |
|---|---|
| "What if it is not their child?" | Reset → **MAO Socheata** → **Another family's child** → approve → officer checks and fetches → MOI releases nothing |
| "A made-up number?" | Any parent → **A made-up number** → same refusal, same wording |
| "What about a second certificate?" | Reset → **MAO Socheata** → **My birth notices** → approve → duplicate check finds her child's MOI birth record |
| "Can the parent change their mind?" | Approve, then **Withdraw approval** before the officer fetches |
| "Khmer?" | The **ខ្មែរ** button |

The sandbox has only one family whose child is not registered yet (Kosal), so the full path
works once per **Reset demo**.

## If something goes wrong

1. Press **Reset demo**.
2. Officer sees "MOI (CamDX sandbox) did not answer": the sandbox or the venue network is down.
   Nothing was released. Try once more, then play the backup recording.
3. Officer sees "refused our team token": the token in `mvp/.env` is wrong or expired.
4. Server broken: stop it (Ctrl+C), run `python run.py` again.
5. Server will not start: double-click `app/static/index.html`. Same clicks, offline, using a
   saved copy of the sandbox records. Say it is the offline backup.
