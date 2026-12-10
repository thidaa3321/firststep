# DRAFTS: proposed, NOT built, not yet approved

## Audit log retention
- **Proposal:** at case close, delete identity reference and tracking numbers. Keep audit
  entries holding only request ID, action, which institution or role, and time.
- **Reason:** abuse can still be investigated, with no family data kept.
- **Note:** proposal section 10 says audit metadata is deleted at case close, so its wording would change.

## No CamDX gateway of our own (no mutual TLS work)
- **Proposal:** use the organisers' CamDX simulation. Before then, call mocks directly through an adapter.
- **Reason:** the proposal's mTLS gateway only imitates CamDX, which organisers will simulate.

## Malware scan last
- **Proposal:** check file type and size first. Add ClamAV only if everything else works.
- **Reason:** not one of the three demo must-haves.

## Suspend-commune as a simple switch
- **Proposal:** one flag that makes FirstSteps refuse tokens to that commune. No full admin page.
- **Reason:** the demo must show a suspended commune rejected, but the admin page is "if time allows".

## Repo layout
- **Proposal:** `web/`, `backend/`, `mocks/`, `docker-compose.yml`.
- **Reason:** `scripts/update-state.sh` looks for these. Change both together.
