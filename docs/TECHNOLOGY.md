# Technology

> **In short:** a Next.js web app in front, Python FastAPI services behind it,
> PostgreSQL and Redis for FirstSteps, SQLite for the fake offices, and Docker so
> the whole system starts with one command. Everything is free and open source.

Status labels: **In use** = installed and running. **Planned** = chosen, not used yet.
**Not chosen** = still to decide.

## 1. Layers

```mermaid
flowchart TB
    subgraph L1["Web app: browser and Next.js server"]
        ui["Next.js 16, React 19,<br/>TypeScript, Tailwind CSS"]
    end
    subgraph L2["Services"]
        py["Python 3.13, FastAPI,<br/>Pydantic, Uvicorn"]
        sign["Ed25519 signatures, JWS<br/>cryptography library"]
    end
    subgraph L3["Data"]
        pg[("PostgreSQL 17<br/>FirstSteps")]
        rd[("Redis 8<br/>sessions, limits")]
        sl[("SQLite<br/>fake GDI, fake commune")]
    end
    subgraph L4["Runs on"]
        dc["Docker Compose<br/>one laptop or one cloud server"]
    end

    ui --> py
    py --> sign
    py --> pg
    py --> rd
    py --> sl
    L1 ~~~ L2 ~~~ L3 ~~~ L4
```

## 2. Choices

| Layer | Choice | Version | Why | Status |
|---|---|---|---|---|
| Web framework | Next.js, App Router | 16.5.1 | One codebase for parent screens and commune dashboard; mobile friendly | In use |
| UI library | React | 19.3.1 | Comes with Next.js | In use |
| Language (web) | TypeScript | 5 | Catches mistakes before running | In use |
| Styling | Tailwind CSS | 4.3.3 | Fast to build screens | In use |
| Python version | Python | 3.13 in containers | Stable, supported by all packages below | In use |
| API framework | FastAPI | 0.166.0 | Quick to build; strict input checks | In use |
| Input checks | Pydantic | comes with FastAPI | Rejects bad and unknown fields | In use |
| Server | Uvicorn | 0.56.0 | Runs FastAPI | In use |
| Database access | SQLAlchemy | 2.1.10 | Safe queries with bound parameters; works with SQLite and PostgreSQL | In use (fake offices) |
| FirstSteps database | PostgreSQL | 17 | Transactions make "check, mark used, release" one step | Running, no tables yet |
| PostgreSQL driver | | | | Not chosen |
| Fake office databases | SQLite | built into Python | Just a file; no extra server (D16) | In use |
| Sessions, rate limits | Redis | 8 | Fast counters with expiry | Running, not used yet |
| Redis client | | | | Not chosen |
| Signatures | Ed25519 with `cryptography` | | Small, fast; GDI needs only our public key | Planned |
| JWS tokens | | | Must support EdDSA and let us fix the expected algorithm | Not chosen |
| File type check | | | Check real content, not the file name | Not chosen |
| Malware scan | ClamAV | | Only if time allows (D10) | Planned, last |
| Tests | pytest, httpx | 9.2.0, 0.29.0 | Python tests, including security tests | In use |
| Vulnerability scans | pip-audit, npm audit | | Run before every push | In use |
| Containers | Docker Compose | Compose 5.5, engine 29.10 | Whole system starts with one command | In use |
| Base images | python:3.13-slim, node:24-alpine, postgres:17-alpine, redis:8-alpine | | Small official images | In use |

## 3. Differences from the proposal

| Proposal said | We do | Why | Decision |
|---|---|---|---|
| Our own CamDX gateway with mutual TLS | No gateway of our own. Each office signs its calls; organisers' CamDX goes in front. | Organisers simulate CamDX | D9 |
| ClamAV malware scan | File type and size checks first; ClamAV only if time allows | Not a demo must-have | D10 |
| Automatic API documentation for every service | Turned off by default. Set `ENABLE_DOCS=true` to see it. | Do not publish a map of our API | D8 |
| One database | PostgreSQL for FirstSteps, a separate SQLite file for each fake office | Shows data staying at its source | D16 |
| Fast cached pages | Per-request security policy, so Next.js caching is off | The two cannot be used together | D15 |
| GDI marks the token used | GDI redeems the token with FirstSteps, which also checks for withdrawal | Withdraw must stop a release | D13 |
| Audit data deleted at case close | Audit log kept, with no family data in it | Abuse can still be traced | D11 |

## 4. Development machine

Python 3.14 and Node 24 on the laptop, Git Bash on Windows. Containers use their own
versions above. Setup steps are in the [README](../README.md).
