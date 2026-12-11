# FirstSteps

**One approval, one birth certificate.** A parent approves once on their phone, the commune
gets the data it needs from GDI through CamDX, and the parent visits once to collect.

CamDX Hackathon 2026 · Loch Thida, Mao Sophanit, Thy Dayuth

> Everything here runs on one laptop with **invented data**. CamDigiKey and CamDX are
> **simulated**. The commune system and GDI are **mocks**. Nothing connects to a government system.

## Run it

Needs Python (tested with 3.14). From this `mvp` folder:

```bash
python -m venv .venv
.venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open **http://localhost:8000** (use Chrome or Edge).

| Page | What it shows |
|---|---|
| http://localhost:8000 | Demo screen: parent's phone, commune officer, live data exchange log |
| http://localhost:8000/portal | The parent portal full size |
| `app/static/index.html` opened as a file | **Offline backup** if the server will not start. Browser-only imitation, no security |

Restarting the server, or pressing **Reset demo**, starts again from nothing.

Tests: `pip install -r requirements-dev.txt`, then `pytest`.

## Data flow

```mermaid
flowchart LR
    P[Parent's phone] -->|sign in: SIMULATED CamDigiKey| FS
    P -->|tracking numbers + approval| FS[FirstSteps<br/>keeps approval and status only]
    FS -->|1. new case| C[Commune system<br/>MOCK]
    C -->|2. ask for token| FS
    FS -->|3. signed token: 5 minutes, one use| C
    C -->|4. token| G[GDI registry<br/>MOCK]
    G -->|5. signed data + what is missing| C
    C -->|6. status| FS
    FS -->|timeline, no family data| P
    H[(Hospital birth notices<br/>SYNTHETIC)] --> G
    R[(Parent and marriage records<br/>SYNTHETIC)] --> G
    I[(Certificates already issued<br/>SYNTHETIC)] --> C
```

Every arrow between FirstSteps, the commune and GDI is a real HTTP request through the
simulated CamDX, shown live in the log.

## Real or simulated

| Part | State |
|---|---|
| Web app, FirstSteps API | **Built** |
| Ed25519 signed consent record, consent token and GDI reply | **Built** |
| Token checks: signature, expiry, one use, right commune, parent matches child | **Built** and tested |
| Sessions, access control, input and upload checks | **Built** and tested |
| CamDigiKey login and PIN | Simulated. The sample PIN never leaves the browser |
| CamDX | Simulated: real HTTP calls with an `X-Road-Client` header that a browser cannot forge |
| Commune system, GDI registry | Mocks with their own keys |
| Hospital sending birth notices | Planned. We seed the notices |
| HTTPS, rate limits, malware scan, officer passwords | Planned, needed before any pilot |

The mocks run in the same program as FirstSteps. Each module loads only its own keys, but a
real deployment puts them on separate systems.

## Who holds which key

| Key pair | Private key | Public key | Proves |
|---|---|---|---|
| FirstSteps | FirstSteps | GDI | The token came from FirstSteps and was not changed |
| GDI | GDI | Commune | The reply came from GDI and was not changed |

Keys are created on first run in `keys/` and are never committed.

## Endpoints

| Caller | Endpoint | Does |
|---|---|---|
| Parent | `POST /api/auth/demo-login`, `/api/auth/logout`, `GET /api/me` | Simulated CamDigiKey session |
| Parent | `POST /api/requests`, `GET /api/requests`, `GET /api/requests/{id}` | Approve and follow a request |
| Parent | `POST /api/requests/{id}/withdraw`, `/uploads` | Withdraw; send a missing document |
| Commune → FirstSteps | `POST /api/requests/{id}/consent-token`, `/status` | Get a token; report progress |
| FirstSteps → commune | `POST /commune/cases`, `/commune/cases/{id}/uploads`, `/withdrawn` | Deliver a case |
| Commune → GDI | `POST /gdi/release` | Exchange a token for data |
| Officer | `POST /commune/demo-login`, `GET /commune/cases` | Officer session and queue |
| Officer | `POST /commune/cases/{id}/duplicate-check`, `fetch`, `review`, `issue`, `collect`, `replay` | Work a case |
| Demo screen | `GET /api/camdx-log`, `POST /api/demo/reset` | Log and reset |

## Files

```
app/main.py         one server: pages, API, mocks
app/firststeps.py   FirstSteps API: sessions, requests, consent, tokens
app/camdx.py        simulated CamDX: HTTP client, caller proof, masked log
app/signing.py      Ed25519 signatures
app/static/         the web app
mocks/commune.py    commune mock (holds only GDI's public key)
mocks/gdi.py        GDI mock (holds GDI private key, FirstSteps public key)
data/               synthetic records
tests/              end-to-end tests, including the attacks that must fail
docs/               data dictionary, demo script
```

## Datasets

All records in `data/` were **created by the team** and are invented. Phone numbers start with
`000`. Identifiers start with `SIM-`. No organiser-provided or external dataset is used.
The birth notice fields follow the 2026 inter-ministerial Prakas on live birth notification.
See [docs/DATA-DICTIONARY.md](docs/DATA-DICTIONARY.md).

## AI-generated and pre-existing work

| Component | How it was made | When |
|---|---|---|
| Visual design prototype: layout, stylesheet (`prototype.css`), artwork (`stork.webp`), wording | AI-assisted (ChatGPT Sites) | Before the event |
| Server, mocks, signing, tests, web app code, these documents | AI-generated with Claude Code, directed by the team | 11 Dec 2026, before the event |
| Work during the event | _Fill in on 12–13 Dec_ | |

Open-source libraries: FastAPI, Uvicorn, httpx, PyJWT, cryptography, python-multipart, segno.
Fonts: DM Sans, Kantumruy Pro. Icon shapes from Lucide.
