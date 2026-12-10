# DECISIONS

## D1. Stack
- **Picked:** Next.js + TypeScript + Tailwind; FastAPI + Pydantic + SQLAlchemy; PostgreSQL; Redis; Docker Compose.
- **Rejected:** no alternatives recorded in the proposal.
- **Why:** fast to build; strict validation; row locks make "mark used and release" atomic.
- **Would change if:** organisers require another stack, or setup eats too much time.

## D2. Long approval stays at FirstSteps; commune gets a short use-token
- **Picked:** signed approval held by FirstSteps; single-use token lasting minutes.
- **Rejected:** giving the commune the approval itself.
- **Why:** a compromised commune holds nothing long-lived; queue time does not expire approvals.
- **Would change if:** organisers' CamDX simulation cannot do the token request step.

## D3. Ed25519 signatures, JWS tokens
- **Picked:** Python `cryptography` library.
- **Rejected:** no alternatives recorded.
- **Why:** small, fast; GDI only needs FirstSteps' public key.
- **Would change if:** organisers mandate another signature scheme.

## D4. FirstSteps stores no family records
- **Picked:** only identity reference, tracking IDs, status, audit metadata.
- **Rejected:** a central copy of family data.
- **Why:** CamDX principle (data stays at source); small breach impact.
- **Would change if:** nothing expected.

## D5. Use the organisers' simulated CamDX and CamDigiKey (10 Dec)
- **Picked:** their simulations. Until we have them, a thin stand-in behind an adapter.
- **Rejected:** relying on our own full copies.
- **Why:** organisers will provide them.
- **Would change if:** they are missing or unusable on 12 Dec.

## D6. We simulate the commune dashboard (10 Dec)
- **Picked:** our own simulated officer dashboard.
- **Rejected:** waiting for a commune system from others.
- **Why:** team lead's call.
- **Would change if:** organisers provide one.

## D7. Parent-child match uses the birth notice in GDI (10 Dec)
- **Picked:** look up the notice by tracking number, compare its parent info with the logged-in parent.
- **Rejected:** depending on a parent ID number on the notice.
- **Why:** GDI receives the notice from the hospital with tracking number, child and parent info.
  Praka 4 of Prakas 4772 lists parent names and mother's/father's phone, but no ID number.
- **Open:** which field we compare depends on what CamDigiKey login returns (see OPEN Q1).
- **Would change if:** CamDigiKey returns nothing that appears on a birth notice.
