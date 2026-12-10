# PLAN: what was asked for

Source: `FirstSteps_Proposal.pdf` (draft, 10 Dec 2026) plus the team lead's answers on 10 Dec.

## Goal

A working MVP for the hackathon.

## Dates

- Code may be written before the event (team lead, 10 Dec).
- Sat 12 Dec, 09:45: rules and judging criteria announced.
- Sun 13 Dec, 12:00: feature freeze. 13:00: submit. 13:30: present.

## In scope

| Component | What it does | Who provides it |
|---|---|---|
| Parent web app | CamDigiKey login, request for 1+ children with a tracking number each, status timeline, missing-item upload, withdraw | We build |
| FirstSteps backend | Sessions, rate limits, signer for approvals and use-tokens, database of requests and status | We build |
| Commune dashboard | Case queue, duplicate check, review, issue, status updates | We simulate |
| GDI | Verifies token, parent and children; returns approved fields and gaps | We mock |
| Hospital feed | Seeds birth notices with tracking numbers into GDI mock | We mock |
| CamDigiKey, CamDX | Parent identity; exchange between institutions | Organisers' simulation |
| Admin page | Monitoring, audit log, suspend a commune, key rotation | Only if time allows |

## Must work in the demo

1. Login to "ready for collection", end to end.
2. Gap path: missing item reported, uploaded, reviewed.
3. Visible rejection of: a replayed token, a wrong tracking number, a suspended commune.

## Out of scope

- Live government systems.
- Production key management in a hardware security module.
- Fee payment.
- Changes to commune registration books or certificate format.

## Key behaviour

- Withdraw is allowed until GDI releases the data.
- Request is rejected if a certificate was already issued.
- Use-token: lasts minutes, works once, bound to commune, request, children and fields.
- Uploads: check type, size, malware; forward to commune; delete from FirstSteps.
- Khmer and English labels.
