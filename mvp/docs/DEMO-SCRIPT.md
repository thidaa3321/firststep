# Demo script (5 minutes)

**Before you start:** run `python run.py`, open http://localhost:8000 in Chrome or Edge,
make the window full screen (F11), press **Reset demo**.

Sample PIN everywhere: **246810**

| Time | Do | Say |
|---|---|---|
| 0:00 | Slide | The problem: several documents, repeat visits |
| 0:45 | Phone: **Sok Dara** → PIN → **Confirm identity** | "Dara just had twins. He signs in with CamDigiKey, simulated here." |
| 1:15 | **New request** → **My birth notices** → **Review request** → tick the box → **Approve with PIN** → PIN → **Approve** | "Two babies, one approval. He sees exactly what will be shared." |
| 1:45 | Officer: open the case → **Run duplicate check** → **Fetch from GDI** | "No certificate exists anywhere. The commune gets a 5-minute, one-use token, and GDI answers." Point at the log, then at the coloured source tags |
| 2:30 | Point at the phone | "GDI has no marriage record, so Dara is asked for that one item. Nothing else." |
| 2:45 | Phone: **Send sample certificate**. Officer: **Accept document** → tick the box → **Issue certificate(s)** | "Two certificates. Dara visits once, with this code." |
| 3:30 | Officer: **Replay used token** → click the red log line | "If someone steals that token and tries again, GDI refuses." |
| 4:00 | Slides | What is built, what is simulated, impact, how it rolls out |

## If a judge asks to see more

| Ask | Show |
|---|---|
| "What if it is not their child?" | Reset → **Chan Maly** → **Another family's number** → approve → officer checks and fetches → GDI releases nothing |
| "What about a second certificate?" | Reset → **Lim Sophea** → **My birth notices** → approve → duplicate check catches it |
| "Can the parent change their mind?" | Approve, then **Withdraw approval** before the officer fetches |
| "Khmer?" | The **ខ្មែរ** button |

## If something goes wrong

1. Press **Reset demo**.
2. Still broken: stop the server (Ctrl+C), run `python run.py` again.
3. Server will not start: double-click `app/static/index.html`. Same clicks, offline.
   Say it is the offline backup.
