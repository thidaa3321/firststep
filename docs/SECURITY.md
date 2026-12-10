# Security rules

Security here is real. Only the outside systems (CamDigiKey, CamDX, GDI, hospital,
commune) are stand-ins. Our process, workflow and code are built as if they were not.

## 1. Workflow: every step is checked

| Step | Check | Done by | Task | Built? |
|---|---|---|---|---|
| Login | Identity from CamDigiKey, response verified; new session ID | backend | T8, T14 | no |
| New request | Input format, max 5 children, rate limit | backend | T5 | no |
| Approve | Fresh PIN confirmation; signed approval names parent, children, commune, fields | backend | T7 | no |
| Case arrives | Signature of sender; certificate not already issued; right area | commune | T9 | no |
| Token request | Caller is the named commune, not suspended; not withdrawn; approval in date | backend | T7, T12 | no |
| Data release | Token signature, audience, expiry, sender; parent matches each child | gdi | T6, T7 | no |
| Data release | Redeem succeeds (unused, not withdrawn). Anything else: release nothing | gdi, backend | T7 | no |
| Reply | GDI signature, same request ID, fresh, accepted once | commune | T9 | no |
| Upload | Listed item only; size; real file type; forwarded then deleted | backend | T11 | no |
| Timeline | Parent sees only own requests; status only, never GDI data | backend | T5 | no |
| Case close | Delete parent identity and tracking numbers; keep audit entries | backend | T5 | no |

## 2. Secure coding rules

1. Validate every input with a strict schema. Reject unknown fields.
2. Database access only through SQLAlchemy with bound parameters. No SQL built from strings.
3. Check ownership on every read and write, not just login.
4. Fail closed. An error or timeout in a check means "no".
5. Use the `cryptography` library and a maintained JWS library. No home-made crypto.
6. Pin the expected algorithm (EdDSA) when verifying. Never trust the token's own header.
7. Never log tracking numbers, identity references, tokens, cookies, PINs or file contents.
8. Error messages say nothing an attacker can use.
9. No secrets in code or git. They come from `.env`.
10. No `dangerouslySetInnerHTML`. Do not loosen the Content Security Policy to silence an error.
11. Every security check gets a test that proves the bad case is rejected.

## 3. Process

- Before every push: `bash scripts/check.sh` must pass.
- A second person reads any change to signing, tokens, sessions or upload code.
- Adding a package: check it is the real, maintained one; pin the version.
- Test data is invented. No real person's data, ever.
- Secret committed by mistake: change the secret first, then clean up.

## 4. Already in place

Tested by `bash scripts/check.sh`:

- Python services: security headers, request size limit, generic errors,
  rejected input not echoed back, API docs off by default.

Checked by hand in the running containers on 10 Dec:

- Web: per-request Content Security Policy, anti-framing and no-sniff headers.
- Only the web port is published, on this machine only (`127.0.0.1`).
- Database and Redis need passwords and are reachable only by the backend.
- Containers run our code as a non-root user.
- `/institution` and `/docs` return 404 from the browser side.

## 5. Not yet

- HTTPS. Needed before running on a cloud server; then add HSTS.
- Rate limits (T15). Malware scan (T17).
- Encryption of identity references and tracking numbers in the database (T5).
