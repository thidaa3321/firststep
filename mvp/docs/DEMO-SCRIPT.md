# Demo script (3 minutes, one run)

**Before you start:** check `mvp/.env` has the CamDX sandbox token. Run `python run.py`, open
http://localhost:8000 in Chrome or Edge, make the window full screen (F11), press **Reset demo**.

The screen shows the parent's phone (the FirstSteps mobile app, simulated in the browser) and the
data exchange log. There is no officer screen: the commune's steps run by themselves in the
background (simulated officer, about 1.5 s per step). Its current step shows above the log.

Sample PIN **246810** is filled in automatically: just press the button.

## The account

Only **MEAS Visal** is on the sign-in screen. Twins, `BIRTH-NOTICE-9003` and `9004` (team mock
births). The mother is team mock data, so MOI holds no marriage record. The second twin has no
name yet. Wrong number to type: `BIRTH-NOTICE-9005` (does not exist).

## The run

| Time | Do | Say |
|---|---|---|
| 0:00 | Point at the QR countdown | "Parents sign in with CamDigiKey. The code changes every 30 seconds." |
| 0:10 | **MEAS Visal** → **Confirm identity** → **New request**. Both twins' numbers are filled in: change the second to `BIRTH-NOTICE-9005` → **Review request** | "Twins. One request, one approval for both. Say he mistypes one number." |
| 0:30 | Tick → **Approve with PIN** → **Approve** | "He sees exactly what will be shared, with whom, and approves once." |
| 0:40 | Watch the log; the pop-up arrives: **Please check your request** | "The commune accepts the request, asks FirstSteps for a 5-minute token, asks MOI. MOI cannot match one number to him, so it releases nothing at all, for either child." Point at the red **404 REFUSED** line |
| 1:00 | Tap the pop-up → **Fix number** → change `9005` back to `9004` → **Review request** → tick → **Approve with PIN** → **Approve** | "He fixes the number. A new approval, because each approval covers exact numbers." |
| 1:25 | Watch the log; pop-up: **Action needed** | "Now MOI releases the data: parents, IDs, the first twin's name. Two things are missing: MOI has no marriage record, and the second twin has no name yet." Click the **Ask MOI: check tracking number, then release data** line to show the masked token |
| 1:45 | Type the name (e.g. `MEAS` / `Chantha`) → tick → **Send name for review** | "The baby was not named at the hospital. He names him now." |
| 2:05 | Marriage certificate: tick → **Demo: send sample certificate** | "Only the missing piece. He confirms it is correct before it is sent." |
| 2:20 | Watch the log; pop-up: **Ready to collect** → tap it | "The commune accepts and issues two certificates. He gets a pickup code and visits once." |
| 2:40 | Point at the log | "Every call between institutions went through CamDX. FirstSteps never held the family's records." |

## If a judge asks

| Ask | Answer |
|---|---|
| "Where is the officer?" | "The commune's system is theirs, not ours. Here its steps are simulated. In real life an officer reviews and issues." |
| "Is it a mobile app?" | "The prototype is a web app shown as a phone. The real one is a mobile app, or part of an app parents already use, such as CamDigiKey." |
| "Not their child?" | Same as the wrong number: MOI gives one answer for "no such number" and "not your child", and releases nothing. |
| "Stolen token?" | Each token works once and for 5 minutes; MOI refuses a reused one (automated tests, not on screen). |
| "Khmer?" | The **ខ្មែរ** button on the phone. |

## If something goes wrong

1. Press **Reset demo** and start again.
2. Red text above the log, "MOI (CamDX sandbox) did not answer" or `moi_unavailable`: the sandbox
   or the venue network is down. Nothing was released. It retries every 8 s; if it keeps failing,
   play the backup recording.
3. Red text says `moi_access_refused`: the token in `mvp/.env` is wrong or expired.
4. Server broken: stop it (Ctrl+C), run `python run.py` again.
5. Server will not start: double-click `app/static/index.html`. Same clicks, offline, using a
   saved copy of the sandbox records. Say it is the offline backup.
