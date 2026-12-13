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
- **Agreed 10 Dec:** match by phone number plus name, as mother or father.
- **Open:** whether CamDigiKey login returns phone and name (OPEN Q1); how to compare names written differently.
- **Would change if:** CamDigiKey returns nothing that appears on a birth notice.

## D8. Security is real; only outside systems are stand-ins (10 Dec)
- **Picked:** real workflow checks and secure coding in everything we build. Rules in `docs/SECURITY.md`.
- **Rejected:** faking or simulating security for the demo.
- **Why:** team lead's call.
- **Would change if:** nothing expected.

## D9. No CamDX gateway of our own; institution calls are signed (10 Dec)
- **Picked:** each service signs its requests with its own Ed25519 key. Organisers' CamDX goes in front.
- **Rejected:** building a mutual-TLS gateway imitating CamDX; unauthenticated calls between mocks.
- **Why:** CamDX is simulated by organisers, but our endpoints still must know who is calling (D8).
- **Would change if:** their CamDX simulation already proves the caller's identity to us.

## D10. Malware scan comes last (10 Dec)
- **Picked:** file type and size checks first; ClamAV only if time allows.
- **Rejected:** ClamAV from the start.
- **Why:** not a demo must-have.
- **Would change if:** judging criteria weigh it.

## D11. Audit log outlives the case (10 Dec)
- **Picked:** at case close delete identity reference and tracking numbers; keep request ID, action, institution or role, time.
- **Rejected:** deleting audit entries too (proposal section 10 wording).
- **Why:** abuse can still be traced with no family data kept.
- **Would change if:** a legal rule on retention says otherwise.

## D12. Suspend a commune by server command (10 Dec)
- **Picked:** a command on the backend that blocks tokens for that commune. Must-have.
- **Rejected:** full admin page first.
- **Why:** demo must show it; a command adds no web attack surface.
- **Would change if:** judges need to see it in the UI.

## D13. GDI redeems the token with FirstSteps before releasing (10 Dec)
- **Picked:** GDI calls `redeem`; backend checks not withdrawn and unused, marks used, in one transaction.
- **Rejected:** GDI checking and marking the token alone.
- **Why:** GDI alone cannot know the parent withdrew after the token was issued.
- **Would change if:** GDI cannot call FirstSteps; then block withdraw while a token is live.
- **Note:** not in the proposal. Claude added it; team lead confirmed on 10 Dec.

## D14. Browser talks only to the web app (10 Dec)
- **Picked:** Next.js forwards `/api` and `/commune-api`. Only port 3000 is published.
- **Rejected:** publishing each service with CORS.
- **Why:** same origin allows strict cookies; internal routes stay unreachable.
- **Would change if:** organisers' simulations must call our backend from outside.

## D15. Per-request Content Security Policy, so Next.js caching is off (10 Dec)
- **Picked:** nonce-based CSP in `web/src/proxy.ts`; `cacheComponents` removed.
- **Rejected:** static pages with `'unsafe-inline'` scripts.
- **Why:** Next.js docs say nonces need dynamic rendering and do not work with partial prerendering.
- **Would change if:** page speed becomes a problem in the demo.

## D16. SQLite for the fake GDI and commune databases (10 Dec)
- **Picked:** one SQLite file each, in its own Docker volume. FirstSteps keeps PostgreSQL.
- **Rejected:** more PostgreSQL servers or shared databases.
- **Why:** no extra server to run; separate files show data staying at its source. Team lead agreed.
- **Would change if:** the organisers provide a GDI or commune simulation.

## D17. Design documents in Markdown with Mermaid diagrams (10 Dec)
- **Picked:** `docs/ARCHITECTURE.md`, `DESIGN.md`, `TECHNOLOGY.md`, with Mermaid diagrams and a short summary for judges.
- **Rejected:** picture files for diagrams.
- **Why:** GitHub draws Mermaid; easy to change. Team lead agreed.
- **Would change if:** the pitch needs pictures; then export them from Mermaid.

## D18. Follow the MVP build plan: one server (11 Dec)
- **Picked:** `FirstSteps_MVP_Build_Plan.pdf`. One FastAPI server in `mvp/`, mocks beside it.
- **Rejected:** continuing the Docker / Next.js / PostgreSQL / Redis skeleton.
- **Why:** team lead's call; far smaller to finish and demo. Replaces D1, D9, D14, D15, D16.
- **Would change if:** organisers require something the single server cannot do.

## D19. Python's built-in sqlite3, not SQLAlchemy (11 Dec)
- **Picked:** `sqlite3` with bound parameters.
- **Rejected:** SQLAlchemy.
- **Why:** Windows blocked one of its compiled files on the demo laptop. SECURITY.md rule 2's aim
  (no SQL built from values) is still met.
- **Would change if:** moving to PostgreSQL after the hackathon.

## D20. No token redeem call back to FirstSteps (11 Dec)
- **Picked:** GDI keeps its own used-token list; FirstSteps refuses withdrawal while a token is live.
- **Rejected:** the redeem step (D13), which is not in the build plan.
- **Why:** this is D13's stated fallback, and keeps the demo log short.
- **Would change if:** parents must be able to withdraw during those 5 minutes.

## D21. Web app rebuilt in plain HTML/JS from the prototype (11 Dec)
- **Picked:** same look (its stylesheet, fonts, artwork), new code. Demo screen at `/`, full portal at `/portal`.
- **Rejected:** Next.js; the prototype's source is not available.
- **Why:** one server, no build step.
- **Would change if:** nothing expected.

## D22. Remove the first skeleton (11 Dec)
- **Picked:** delete the Docker/Next.js skeleton and its design documents; merge the MVP into `main`.
- **Rejected:** keeping both.
- **Why:** team lead agreed. Two versions would confuse the team and judges; history keeps the old one.
- **Would change if:** nothing expected.


## D23. MOI data from the organisers' CamDX sandbox (12 Dec)
- **Picked:** the GDI mock is replaced by a MOI release point (`mvp/mocks/moi.py`). It still checks
  our consent token, then reads `https://sbh-api.tsc.gov.kh` MOI routes only, with the team's
  bearer token from `mvp/.env`. Tracking number = MOI `BIRTH-NOTICE-NNNN`; parent = `PERSON-NNNN`.
  Commune duplicate check reads MOI birth records. GDI renamed MOI everywhere ("MOI" on screen:
  "MoI" reads as "Mol" in our font).
- **Rejected:** keeping invented families; calling MOH routes (team lead: MOI only).
- **Why:** team lead: the goal is to show data exchange through the organisers' API.
- **Would change if:** organisers open write routes or a consent-checking route.

## D24. Team mock data fills sandbox gaps (12 Dec)
- **Picked:** `mvp/data/moi_supplement.json`: invented mother (`TEAM-PERSON-0001`, CHEA Sophary),
  time/weight/place of birth, nationality, address, `tonle-bassac` ↔ `GEO-AREA-0003`. Marked `*`
  and "added by team" on screen. Marriage stays missing so the upload path shows.
- **Rejected:** using sandbox person SOK Dalin (PERSON-0031) as the mother: no record links her.
- **Why:** sandbox birth notices name one parent; certificate needs both. Mentor allowed mock data.
- **Would change if:** organisers add a second parent or these fields.

## D25. Keep our simulated CamDX and CamDigiKey login (12 Dec)
- **Picked:** FirstSteps ↔ commune ↔ MOI release point still go through our simulated CamDX;
  login flow unchanged, personas are sandbox people (PERSON-0007 OUK Kosal, PERSON-0001 MAO Socheata).
- **Rejected:** redesigning login to the wiki's eKYC flow (sign-up form, AuthAssertion, Consent shape).
- **Why:** team lead: stick to our flow; the sandbox has no route for these hops.
- **Would change if:** organisers provide a CamDigiKey simulation.

## D26. Sandbox fails closed, tests use a stand-in (12 Dec)
- **Picked:** no token, sandbox down or token refused → clear error, nothing released, officer can
  retry. Tests run against `tests/fake_sandbox.py` serving `data/sandbox_copy.json`;
  `tests/test_live_sandbox.py` hits the real sandbox only when `mvp/.env` has the token.
- **Rejected:** falling back to saved replies at demo time.
- **Why:** team lead accepted this suggestion; backup is a recording.
- **Would change if:** venue network is unreliable and judges accept the offline page.

## D27. Four demo scenarios and the unnamed baby (12 Dec)
- **Picked:** accounts 1 CHAN Vichet (normal, team notice 9001), 2 OUK Kosal (no marriage record),
  3 SENG Raksmey (wrong child: Kosal's number), 4 TEP Socheata (team notice 9002, baby unnamed).
  Duplicate shown by requesting scenario 1's child again: a request may be repeated once the earlier
  one is ready or collected. Unnamed baby: MOI release adds a `child_name:<notice>` gap; parent types
  the name after the check; commune reviews; no certificate without a name. Ported from the team's
  `firststeps-unnamed-newborn.patch` (written for the old GDI version, so not applied as is).
- **Rejected:** a document upload for the name; the officer typing it.
- **Why:** team lead's scenarios and answers.
- **Would change if:** the legal naming rules differ (not checked).

## D28. One 3-minute demo run, no officer screen (12 Dec)
- **Picked:** one account, MEAS Visal with twins (9003/9004). Story in one run: wrong number refused
  by MOI → **Fix number** (new request, new approval) → MOI releases with two gaps (no marriage
  record, second twin unnamed) → parent sends both → ready for collection. Twins' mother is team
  mock `TEAM-PERSON-0006`, so MOI has no marriage record. Other four accounts hidden from sign-in
  (`"hidden": true` in personas.json), kept for tests.
- **Picked:** no officer pane. `demo.js` plays the officer by calling the commune mock's existing
  officer API (1.5 s per step, auto-accepts what the parent sent). Commune mock code unchanged.
  Data exchange log kept as proof of the flow.
- **Picked:** pitched as a mobile app, shown as a web app in a phone frame. Simulated push banner
  (refused / action needed / ready), generic text, no family data. No SIMULATED tag on the
  banner itself (team lead: keep it realistic); the header says the mobile app is simulated.
- **Rejected:** a server-side "load sample requests" endpoint; real web push (needs HTTPS).
- **Why:** 3-minute slot. Mentor: change only our own system, not the commune's.
- **Would change if:** judges want to see the officer's side (portal.html?view=officer still works).

## D29. Consent fields in MOI's names; published message schemas (12 Dec)
- **Picked:** consent token `fields` lists MOI sandbox fields (`subject:Entity.field`, `ext_` =
  team mock), not our labels (`parent_identity`…). MOI release reads them, releases only listed
  fields, refuses unknown ones (401 token_invalid). Reply format unchanged, so the commune is untouched.
- **Picked:** `app/messages.py` (Pydantic) defines every FirstSteps message; `make_schemas.py`
  publishes JSON Schema 2020-12 to `mvp/docs/schemas/`; test fails on drift. No new library.
- **Rejected:** keeping labels and publishing a legend only (option A).
- **Why:** criterion C1.4 (10%). Team lead: organisers said MOI-side mocks may be adjusted; MOI
  must build a consent-checked release anyway, so it should speak MOI's own vocabulary.
- **Would change if:** MOI publishes its own field codes or a release API.
- **Update 13 Dec:** address is organiser data now (MOI residence + MOP area code list), field
  `parent:Residence.area_id`. MOI reads MOP through the CamDX sandbox: a cross-ministry exchange.

## D30. Commune "accept request" replaces our simulated duplicate check (13 Dec)
- **Picked:** commune mock step `POST /commune/cases/{id}/accept` → status `acknowledged`
  ("The commune office accepted your request"). Token only after it. No MOI read at that step.
- **Rejected:** simulating the commune's duplicate check.
- **Why:** team lead: it is the commune's internal workflow; we do not know how they check or what
  they need, so simulating it adds a feature to their system. If asked: "that is the commune's job".
  Side effect: a stranger always reaches MOI's parent check, so the "Already issued" leak is gone.
- FirstSteps still accepts `duplicate` / `conflict` if a commune reports them.

## D31. FirstSteps refuses a child whose certificate this parent already got (13 Dec)
- **Superseded by D33 the same day; removed from the code.**
- **Picked:** on `POST /api/requests`, FirstSteps looks at this parent's own earlier requests. If any
  tracking number is in one that reached `ready` or `collected` (any commune) → 409 `issued_before`.
  Nothing goes to the commune or MOI. Exchange log shows a red "not sent" row (`via: not_sent`),
  never a fake CamDX call.
- **Parent sees** (team lead, 13 Dec): the existing wrong-number text, "Check your tracking number...".
  Own code, so the officer's `already_issued` text stays. Uses only stored identity reference, tracking IDs and status.
- **Rejected:** commune mock rejecting "already issued" automatically in the background.
- **Why:** tracking numbers run in order, so a commune check before MOI's parent-child match tells a
  stranger a certificate exists (the leak D30 closed). A check after MOI's match releases data only
  to throw it away. Keeps D30: the commune's own duplicate check is still not simulated.
- **Limit:** misses certificates issued at the counter and requests by the other parent (different
  identity reference). Checking across parents would bring the leak back.

## D32. MOI checks the tracking number first; the log shows the decision (13 Dec)
- **Picked:** inside `POST /moi/release`: (1) sandbox birth notices for this parent; (2) team birth
  notices only for numbers the sandbox lacks; (3) a decision row, "verified" or "rejected. Nothing
  fetched, nothing sent" (`via: check`, no call); (4) only if verified, registry and team data reads.
- **Rejected:** a separate verify endpoint (needs a second token or a non-consuming check).
- **Why:** team lead: the log must show verification before any data fetch. Log stays newest on top.

## D33. MOI refuses a child it has already released data for (13 Dec)
- **Removed by D35 the same day.**
- **Picked:** MOI remembers each tracking number it released data for (memory, cleared on demo
  reset). In `POST /moi/release`, after the parent check passes, a number seen before -> 409
  `already_requested`, log row "MOI: already requested for this child. Nothing fetched, nothing
  sent". Commune closes the case as `duplicate`; parent sees "Request closed. This child was
  already requested". Every request goes FirstSteps -> CamDX -> commune -> CamDX -> MOI.
- **Rejected:** D31 (FirstSteps refused locally, "not sent" row): team lead: every request must go
  through CamDX and MOI decides. Also rejected: reading sandbox birth registrations (extra call).
- **Why order matters:** a stranger fails the parent check first and gets "not verified", so
  "already requested" never tells anyone else that a child has a certificate.
- **Limits:** a release whose certificate is never issued still blocks the child (pilot: commune
  reports "closed without certificate"). Births registered in the sandbox before the demo are not
  checked. FirstSteps' own "already open" guard (same parent, same commune) stays.

## D34. Public website for judges on Vercel, browser-only (13 Dec)
- **Picked:** https://firststeps-demo.vercel.app, built by `scripts/build-web.sh` from
  `mvp/app/static`, deployed by `scripts/deploy-web.sh`. One screen: the parent portal is the home
  page; no exchange log, no reset, no officer switch. A simulated officer (`auto-officer.js`) works
  each case in the background. PIN and tracking numbers are typed by hand (no sample PIN shown).
  Each new tab starts fresh (sessionStorage). Same flow and MOI checks as the server, run by
  `mock.js` with the copied sandbox data plus team mock data. "Simulated" labels stay.
- **Rejected:** the Python server on Vercel: functions run as many copies with no shared memory, a
  read-only disk (`/tmp` per copy) and keys made per copy (Vercel docs, read 13 Dec). Needs a
  hosted database first: after the hackathon.
- **Limit:** browser imitation: no real HTTP between services, no signatures, no live sandbox.
  The laptop server (with the log screen) stays the real demo.

## D35. No duplicate check, so demo numbers can be reused (13 Dec)
- **Picked:** removed MOI's "already requested" check (D33) and the commune mock's "one certificate
  per child" guard at Issue, on the server and the website. A child may be requested and issued
  again. Kept: parent-child check (wrong number or not your child → "not verified", nothing
  released) and FirstSteps' "already open" guard (same parent, same commune, request in progress).
- **Why:** team lead: the correct demo numbers must work again in one session.
- **If asked:** "Duplicate certificates are the commune's own check (D30), not simulated."
