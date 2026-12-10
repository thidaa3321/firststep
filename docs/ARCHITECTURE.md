# System architecture

> **In short:** FirstSteps sits between the parent and the government offices. It holds
> the parent's approval and the status of the request, never the family's records.
> The commune office asks GDI for the data through CamDX, using a one-time permission
> that FirstSteps issues. Each office keeps its own data.

Status labels: **Built** = exists and tested. **Planned** = designed, not built yet.
How the parts behave step by step is in [DESIGN.md](DESIGN.md). Tools and versions are in
[TECHNOLOGY.md](TECHNOLOGY.md).

## 1. Who talks to whom

```mermaid
flowchart LR
    parent(["Parent<br/>phone browser"])
    officer(["Commune officer"])

    subgraph org["Provided by organisers"]
        cdk["CamDigiKey<br/>proves who the parent is"]
        camdx["CamDX<br/>secure exchange between offices"]
    end

    subgraph ours["FirstSteps - we build"]
        web["Web app<br/>parent screens and<br/>commune dashboard"]
        api["Backend API and signer<br/>approvals, one-time tokens,<br/>status"]
    end

    subgraph fake["Government offices - we fake"]
        commune["Commune office<br/>cases, issued certificates"]
        gdi["GDI registry<br/>birth notices, parents,<br/>marriages"]
        hospital["Hospital feed<br/>test birth notices"]
    end

    parent --> web
    officer --> web
    parent -. "QR scan and PIN" .-> cdk
    cdk -. identity .-> api
    web --> api
    web --> commune
    api <--> camdx
    camdx <--> commune
    camdx <--> gdi
    gdi ~~~ hospital
    hospital -- "birth notices" --> gdi

    classDef built fill:#e0f2ec,stroke:#0f6e56
    classDef mock fill:#ecebfd,stroke:#5b4fc9
    classDef external fill:#f1efe8,stroke:#7a7468
    class web,api built
    class commune,gdi,hospital mock
    class cdk,camdx external
```

| Part | Provided by | Job | Holds | Status |
|---|---|---|---|---|
| Web app | We build | Parent screens and commune dashboard. Passes requests on to the backend and commune. | Nothing | Skeleton built, screens planned |
| Backend API and signer | We build | Login session, requests, approvals, one-time tokens, status timeline | Identity reference, tracking numbers, status, audit log | Skeleton built, features planned |
| Commune office | We fake | Duplicate and area check, review, issue, status updates | Cases, issued certificates, officer accounts | Database built, features planned |
| GDI registry | We fake | Checks the token, matches parent to child, releases approved fields, lists gaps | Birth notices, parent records, marriages | Database built, features planned |
| Hospital feed | We fake | Loads test birth notices into GDI | Nothing | Built, as a seed file |
| CamDigiKey | Organisers | Parent login with QR scan and PIN | Parent identity | Planned: connect on Saturday |
| CamDX | Organisers | Proves which office is calling, encrypts, logs | Message metadata only | Planned: connect on Saturday |

Until Saturday, we use simple stand-ins for CamDigiKey and CamDX. Each sits behind one
adapter, so swapping in the organisers' version changes one place.

## 2. Deployment (Docker)

Everything starts with `docker compose up -d --build` on one machine.

```mermaid
flowchart TB
    browser(["Browser"]) -- "127.0.0.1:3000<br/>only published port" --> web

    subgraph frontend["Network: frontend"]
        web["web<br/>Next.js"]
    end

    subgraph exchange["Network: exchange - internal, no internet"]
        backend["backend<br/>FastAPI"]
        commune["commune<br/>FastAPI"]
        gdi["gdi<br/>FastAPI"]
    end

    subgraph data["Network: data - internal, no internet"]
        db[("db<br/>PostgreSQL")]
        redis[("redis<br/>Redis")]
    end

    gdidb[("gdi.db<br/>SQLite volume")]
    communedb[("commune.db<br/>SQLite volume")]

    web -- "/api/*" --> backend
    web -- "/commune-api/*" --> commune
    backend <--> commune
    backend <--> gdi
    commune <--> gdi
    backend --> db
    backend --> redis
    gdi --> gdidb
    commune --> communedb
```

**Built, checked by hand on 10 Dec:**

- Only the web app has a port, and only on this machine (`127.0.0.1`).
- `backend` and `commune` sit on both `frontend` and `exchange`. `gdi` is on `exchange` only,
  so the web app cannot reach it.
- `db` and `redis` sit on `data`, which only `backend` joins. Both need passwords.
- `exchange` and `data` have no internet access.
- Our containers run as non-root users, with no extra Linux privileges, and the Python
  containers use a read-only file system.
- The web app forwards only `/api/*` and `/commune-api/*`. Paths starting with
  `/institution` (calls between offices) and `/docs` return 404 from the browser.

**Planned:** on Saturday the organisers' CamDX goes between `backend`, `commune` and `gdi`.

## 3. Where data lives

| Data | Lives in | Who can read it | Status |
|---|---|---|---|
| Birth notices, parent records, marriages | GDI database | GDI only. Released to the commune on a valid token. | Built |
| Issued certificates, cases | Commune database | Commune only | Built |
| Parent identity reference, tracking numbers, status, timeline | FirstSteps database | Backend. Parent sees own requests only. | Planned |
| Audit log: request ID, action, office or role, time | FirstSteps database | Backend, admin | Planned |
| Login sessions, rate-limit counters | Redis | Backend | Planned |
| Uploaded missing items | Passes through backend, then deleted | Commune | Planned |

**Rules (from [SECURITY.md](SECURITY.md)):**

- FirstSteps never stores the family's records. GDI's data goes to the commune only.
- When a case closes, FirstSteps deletes the identity reference and tracking numbers.
  The audit log stays, with no family data in it.
- Logs never contain tracking numbers, identity references, tokens, PINs or file contents.

## 4. Trust boundaries

| Boundary | Rule | Status |
|---|---|---|
| Browser to web app | Nothing from the browser is trusted. Strict input checks, per-request Content Security Policy, secure cookies. | Headers built, rest planned |
| Web app to backend | The web app only forwards. All checks happen in the backend. | Built (forwarding) |
| Office to office | Every call is signed by the caller's own key. The receiver checks who is calling and what they may call. | Planned |
| Parent identity | Comes only from CamDigiKey, verified by the backend. | Planned |

## 5. Built vs planned

| Built and tested | Planned |
|---|---|
| Docker setup, networks, ports | Parent screens and commune dashboard |
| Security headers, size limit, safe errors | Login with CamDigiKey |
| Fake GDI and commune databases with test data | Approvals, one-time tokens, redeem step |
| Checks before every push (`scripts/check.sh`) | Parent matching, gaps, uploads |
| | Status timeline, withdraw, suspend a commune |
| | Connection to the organisers' CamDigiKey and CamDX |
