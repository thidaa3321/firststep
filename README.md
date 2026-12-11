# FirstSteps

One approval, one birth certificate. CamDX Hackathon 2026.

**The working MVP is in [`mvp/`](mvp/README.md).** Start there.

The rest of this page describes the older skeleton, which is no longer used.

## Run the old skeleton

Needs Docker, Python and Node. Use Git Bash on Windows.

```bash
bash scripts/make-env.sh          # once: creates .env with random passwords
docker compose up -d --build      # start everything
```

Open http://localhost:3000. Stop with `docker compose down`.

## Develop

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # Linux/Mac: .venv/bin/python
(cd web && npm ci)
bash scripts/check.sh             # run before every push
```

## Layout

| Path | What |
|---|---|
| `web/` | Next.js: parent screens and commune dashboard |
| `backend/` | FirstSteps API and signer |
| `mocks/` | Simulated commune office and GDI |
| `shared/` | Security baseline used by all Python services |
| `docs/API.md` | How the parts talk |
| `docs/SECURITY.md` | Security rules |
| `docs/TEST-DATA.md` | Test families, and how to reset them |
| `docs/memory/` | Project memory. Start with `STATE.md` and `OPEN.md` |
