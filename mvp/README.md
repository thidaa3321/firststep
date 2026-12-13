# FirstSteps

**One approval, one birth certificate.** A parent approves once on their phone, the commune
gets the data it needs from MOI through CamDX, and the parent visits once to collect.

CamDX Hackathon 2026 · Loch Thida, Mao Sophanit, Thy Dayuth

> MOI data is read live from the **organisers' CamDX hackathon sandbox** (synthetic, read-only).
> Where the sandbox holds nothing, the team added **mock data**, marked "added by team" on screen.
> CamDigiKey and the exchange between FirstSteps and the commune are **simulated**. The commune
> system is a **mock**. Nothing connects to a live government system.

## Run it

Needs Python (tested with 3.14). From this `mvp` folder:

```bash
python -m venv .venv
.venv\Scripts\activate           # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env
python run.py
```

Put the team's CamDX sandbox token in `.env` after `CAMDX_TOKEN=`. The file is git-ignored.
Without a token the officer sees "No CamDX sandbox token is set" and nothing is released.

Open **http://localhost:8000** (use Chrome or Edge).

| Page | What it shows |
|---|---|
| http://localhost:8000 | Demo screen: parent's phone and the live data exchange log. The commune officer's steps run automatically in the background (simulated officer in `app/static/demo.js`, calling the commune's existing officer API) |
| http://localhost:8000/portal | The parent portal full size (not linked from the demo screen) |
| `app/static/index.html` opened as a file | **Offline backup** if the server will not start. Browser-only imitation, no security |

Restarting the server, or pressing **Reset demo**, starts again from nothing.

Tests: `pip install -r requirements-dev.txt`, then `pytest`. They use a local stand-in for the
sandbox (`tests/fake_sandbox.py`), so they need no token or network. `tests/test_live_sandbox.py`
also checks the real sandbox when `.env` has the token.

## Data flow

```mermaid
flowchart LR
    P[Parent's phone] -->|sign in: SIMULATED CamDigiKey| FS
    P -->|tracking numbers + approval| FS[FirstSteps<br/>keeps approval and status only]
    FS -->|1. new case| C[Commune system<br/>MOCK]
    C -->|2. ask for token| FS
    FS -->|3. signed token: 5 minutes, one use| C
    C -->|4. token| G[MOI release point<br/>checks the token]
    G -->|5. signed data + what is missing| C
    C -->|6. status| FS
    FS -->|timeline, no family data| P
    G -->|read: birth notices, people,<br/>ID documents, marriages| X[(CamDX sandbox, MOI routes<br/>ORGANISERS, synthetic)]
    C -->|read: birth already registered?| X
    S[(Gaps: mother, time and weight at birth,<br/>nationality, address<br/>TEAM MOCK DATA)] --> G
```

Arrows between FirstSteps, the commune and the MOI release point are real HTTP requests through
our simulated CamDX. Arrows to the sandbox are real HTTPS calls to `https://sbh-api.tsc.gov.kh`
with the team's bearer token. All of them appear live in the log, with ids and names masked.

## Real or simulated

| Part | State |
|---|---|
| Web app, FirstSteps API | **Built** |
| Mobile app | Simulated: the web app is shown in a phone frame. Pitched as a mobile app (or part of an app parents already use) |
| Push notifications | Simulated: a banner at the top of the phone when the parent must act (refused, something missing) or the certificate is ready. No family data in the text |
| Ed25519 signed consent record, consent token and MOI reply | **Built** |
| Token checks: signature, expiry, one use, right commune, parent matches child | **Built** and tested |
| Sessions, access control, input and upload checks | **Built** and tested |
| CamDigiKey login and PIN | Simulated. The sample PIN never leaves the browser |
| Sign-in QR code | Simulated. A new code every 30 seconds, with a seconds countdown; each code carries its expiry time. Nobody scans it in the demo |
| Parent confirms before sending a missing item | **Built**: a "make sure everything is correct" tick box gates the send button; editing clears the tick |
| MOI data: birth notices, people, ID documents, birth and marriage records | **Live** from the organisers' CamDX sandbox, MOI routes only. Read-only, synthetic |
| MOI data the sandbox does not hold | **Team mock data** (`data/moi_supplement.json`), marked on screen |
| CamDX between FirstSteps and the commune | Simulated: real HTTP calls with an `X-Road-Client` header that a browser cannot forge. The sandbox has no route for this |
| Commune system | Mock with its own keys. In the demo its officer steps run automatically: `demo.js` calls the mock's officer API, the commune mock itself is unchanged. A real officer reviews and issues |
| MOI checking our consent token | Ours. The sandbox is read-only and cannot check consent |
| Writing the new birth record back to MOI | Not possible: the sandbox is read-only. Certificates issued in the demo are kept by the commune mock |
| Hospital sending birth notices | The sandbox's birth notices stand in for this |
| HTTPS, rate limits, malware scan, officer passwords | Planned, needed before any pilot |

The mocks run in the same program as FirstSteps. Each module loads only its own keys, but a
real deployment puts them on separate systems.

## Who holds which key

| Key pair | Private key | Public key | Proves |
|---|---|---|---|
| FirstSteps | FirstSteps | MOI | The token came from FirstSteps and was not changed |
| MOI | MOI | Commune | The reply came from MOI and was not changed |

Keys are created on first run in `keys/` and are never committed. The CamDX sandbox token is in
`.env` only, sent only to the sandbox, and never logged.

## Endpoints

| Caller | Endpoint | Does |
|---|---|---|
| Parent | `POST /api/auth/demo-login`, `/api/auth/logout`, `GET /api/me` | Simulated CamDigiKey session |
| Parent | `POST /api/requests`, `GET /api/requests`, `GET /api/requests/{id}` | Approve and follow a request |
| Parent | `POST /api/requests/{id}/withdraw`, `/uploads`, `/child-name` | Withdraw; send a missing document; give a name for an unnamed baby |
| Commune → FirstSteps | `POST /api/requests/{id}/consent-token`, `/status` | Get a token; report progress (`duplicate` after MOI answers `already_requested`) |
| FirstSteps → commune | `POST /commune/cases`, `/commune/cases/{id}/uploads`, `/child-name`, `/withdrawn` | Deliver a case; forward a document or baby's name (FirstSteps keeps no copy) |
| Commune → MOI | `POST /moi/release` | Exchange a token for data. MOI checks the token; then that each tracking number names this parent (else 404 `notice_not_verified`); then that it has not already released data for that number, for any parent or commune (else 409 `already_requested`); only then reads the CamDX sandbox. Strangers never reach the second check |
| MOI, commune → CamDX sandbox (organisers) | `GET /moi/open-api/v1/people/{id}`, `/people/{id}/birth-notices`, `/people/{id}/identity-documents`, `/people/{id}/civil-records`, `/people/{id}/residences`, `/civil-records?record_type=BIRTH&birth_notice_id=…`; `GET /mop/open-api/v1/geo-areas` (Ministry of Planning area code list) | Read-only MOI and MOP data, `Authorization: Bearer` team token |
| Officer | `POST /commune/demo-login`, `GET /commune/cases` | Officer session and queue |
| Officer | `POST /commune/cases/{id}/accept`, `fetch`, `review`, `issue`, `collect` | Work a case (accept = take the request on; the commune's own duplicate checks are not simulated) |
| Demo screen | `GET /api/camdx-log`, `POST /api/demo/reset` | Log and reset |

### Message schemas

Every message FirstSteps sends or receives has a published JSON Schema in `docs/schemas/`
(generated from `app/messages.py` by `python make_schemas.py`; a test fails if they drift).
FirstSteps builds each outgoing message through its schema and refuses incoming ones that do not
match.

| Schema | From → to | Endpoint |
|---|---|---|
| `new-case` | FirstSteps → commune | `POST /commune/cases` |
| `child-name` | FirstSteps → commune | `POST /commune/cases/{id}/child-name` |
| `document-forward` | FirstSteps → commune | `POST /commune/cases/{id}/uploads` (multipart) |
| `status-update` | commune → FirstSteps | `POST /api/requests/{id}/status` |
| `consent-token-reply` | FirstSteps → commune | reply to `POST /api/requests/{id}/consent-token` |
| `consent-token` | FirstSteps → MOI (carried by the commune) | claims inside the signed token sent to `POST /moi/release` |

**Consent fields use MOI's own names.** The token's `fields` claim lists the exact MOI sandbox
fields the parent approved, as `subject:Entity.field` (e.g. `parent:Person.dob`,
`parent:CivilRecord[MARRIAGE].certificate_ref`). Fields the sandbox does not hold (team mock)
start with `ext_`. MOI releases only the fields listed and refuses a token with a field it does not
know. Full list and meaning: `docs/DATA-DICTIONARY.md`.

## Files

```
app/main.py         one server: pages, API, mocks
app/firststeps.py   FirstSteps API: sessions, requests, consent, tokens
app/messages.py     message schemas FirstSteps sends and receives; consent field list
app/camdx.py        simulated CamDX: HTTP client, caller proof, masked log
app/sandbox.py      client for the organisers' CamDX sandbox (bearer token, fails closed)
app/signing.py      Ed25519 signatures
app/static/         the web app
mocks/commune.py    commune mock (holds only MOI's public key)
mocks/moi.py        MOI release point: token check, then sandbox data plus team mock data
docs/schemas/       published JSON Schemas (generated by make_schemas.py)
data/               communes, demo personas, team mock data, copy of sandbox records for tests
tests/              end-to-end tests, including the attacks that must fail
docs/               data dictionary, demo script
```

## Datasets

| Data | Who made it | Where |
|---|---|---|
| Birth notices, people, ID documents, birth and marriage records | **Organisers**: CamDX hackathon sandbox v1.0, synthetic | Read live from `https://sbh-api.tsc.gov.kh`, MOI routes |
| Copy of the records the demo uses, for tests and the offline backup | **Organisers**: live sandbox replies saved 12 Dec | `data/sandbox_copy.json` |
| Mother of `BIRTH-NOTICE-0007`; new babies on `BIRTH-NOTICE-9001`, `9002` and twins on `9003`, `9004` (twins' mother `TEAM-PERSON-0006`, second twin unnamed); time and weight at birth, place name, nationality, address, one lost ID number, commune ↔ area link | **Team**, invented. Ids start with `TEAM-` | `data/moi_supplement.json` |
| Communes, demo personas | **Team**. Persona names are copied from the sandbox | `data/communes.json`, `data/personas.json` |

The event mentor agreed that the team may add mock data where the sandbox has gaps (12 Dec).
See [docs/DATA-DICTIONARY.md](docs/DATA-DICTIONARY.md).

## AI-generated and pre-existing work

| Component | How it was made | When |
|---|---|---|
| Visual design prototype: layout, stylesheet (`prototype.css`), artwork (`stork.webp`), wording | AI-assisted (ChatGPT Sites) | Before the event |
| Server, mocks, signing, tests, web app code, these documents | AI-generated with Claude Code, directed by the team | 11 Dec 2026, before the event |
| MOI data read live from the organisers' CamDX sandbox; team mock data for its gaps; GDI renamed MOI | AI-generated with Claude Code, directed by the team | 12 Dec 2026, during the event |
| Other work during the event | _Fill in on 12–13 Dec_ | |

Open-source libraries: FastAPI, Uvicorn, httpx, PyJWT, cryptography, python-multipart, segno.
Fonts: DM Sans, Kantumruy Pro. Icon shapes from Lucide.
