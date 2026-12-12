# Security rules

Security here is real. Only the outside systems (CamDigiKey, CamDX, MOI, hospital,
commune) are stand-ins. Our process, workflow and code are built as if they were not.

## 1. Workflow: every step is checked

| Step | Check | Done by | Built? |
|---|---|---|---|
| Login | Identity from CamDigiKey, response verified; new session ID | FirstSteps | simulated login; new session ID: yes |
| New request | Input format, max 4 children | FirstSteps | yes |
| New request | Rate limit | FirstSteps | no |
| Approve | Fresh PIN confirmation; signed approval names parent, children, commune, fields | FirstSteps | PIN simulated in the browser; signed approval: yes |
| Case arrives | Sender verified | commune | yes (simulated CamDX) |
| Duplicate check | No certificate or earlier request, in any commune | commune | yes |
| Token request | Caller is the named commune; not withdrawn; approval in date | FirstSteps | yes |
| Token request | Commune not suspended | FirstSteps | no |
| Data release | Token signature, audience, expiry, sender, one use; parent matches each child | MOI release point | yes |
| Reply | MOI signature, same request ID, fresh, accepted once | commune | yes |
| Upload | Listed item only; size; real file type; passed on, not kept | FirstSteps | yes |
| Timeline | Parent sees only own requests; status only, never MOI data | FirstSteps | yes |
| Case close | Delete parent identity and tracking numbers; keep audit entries | FirstSteps | no |

## 2. Secure coding rules

1. Validate every input with a strict schema. Reject unknown fields.
2. SQL values are always passed as parameters. No SQL built from strings.
3. Check ownership on every read and write, not just login.
4. Fail closed. An error or timeout in a check means "no".
5. Use the `cryptography` library and a maintained JWS library. No home-made crypto.
6. Pin the expected algorithm (EdDSA) when verifying. Never trust the token's own header.
7. Never log tracking numbers, identity references, tokens, cookies, PINs or file contents.
8. Error messages say nothing an attacker can use.
9. No secrets in code or git. Keys are generated on first run and ignored by git.
10. Put text on the page as text, never as HTML. Do not loosen the Content Security Policy to silence an error.
11. Every security check gets a test that proves the bad case is rejected.

## 3. Process

- Before every push: `bash scripts/check.sh` must pass.
- A second person reads any change to signing, tokens, sessions or upload code.
- Adding a package: check it is the real, maintained one; pin the version.
- Test data is invented. No real person's data, ever.
- Secret committed by mistake: change the secret first, then clean up.

## 4. Tested

`bash scripts/check.sh` runs the tests in `mvp/tests/`: forged, expired, replayed and
misdirected tokens; a browser posing as an institution; reading another parent's or
commune's case; missing CSRF token; bad input and bad uploads; no family data in the
parent view or the exchange log.

## 5. Not yet

- HTTPS. Needed before running on a server; then add HSTS.
- Rate limits, malware scan, officer passwords.
- Encryption of identity references and tracking numbers in the database.
- Deleting identity data when a case closes. Suspending a commune.
