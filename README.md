# FirstSteps

One approval, one birth certificate. CamDX Hackathon 2026.

A parent approves once on their phone, the commune gets the data it needs from GDI
through CamDX, and the parent visits once to collect the certificate.

> Demo with invented data. CamDigiKey and CamDX are simulated; the commune system and GDI are mocks.

## Run it

```bash
cd mvp
python -m venv .venv
.venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open http://localhost:8000.

## Read next

| Document | What it covers |
|---|---|
| [mvp/README.md](mvp/README.md) | Data flow, what is real and what is simulated, endpoints, datasets, AI declaration |
| [mvp/docs/DATA-DICTIONARY.md](mvp/docs/DATA-DICTIONARY.md) | Every field, its source and who receives it |
| [mvp/docs/DEMO-SCRIPT.md](mvp/docs/DEMO-SCRIPT.md) | The 5-minute demo, click by click |
| [docs/SECURITY.md](docs/SECURITY.md) | Security rules and what is covered |

## Before every push

```bash
bash scripts/check.sh      # secrets, tests, vulnerability scan (Git Bash on Windows)
```
