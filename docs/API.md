# How the parts talk (API contract v0.1)

Status: **replaced on 11 Dec.** The MVP endpoints are in `mvp/README.md`. Kept for reference.
Change this file first, then the code.

## Services

| Service | Reachable by | Role |
|---|---|---|
| `web` (port 3000) | browser | Parent screens, commune dashboard screens. Only public port. |
| `backend` | web, commune, gdi | FirstSteps API and signer |
| `commune` | web, backend, gdi | Simulated commune office |
| `gdi` | commune, backend | Mock GDI registry, seeded with birth notices |
| `db`, `redis` | backend only | |

The browser talks only to `web`, which forwards:

- `/api/*` to `backend` `/api/*`
- `/commune-api/*` to `commune` `/api/*`

`/institution/*` routes are **never** forwarded to the browser.

## Common rules

- JSON only, except uploads. Unknown fields are rejected.
- Errors: `{"error": {"code": "snake_case", "message": "Safe text"}}`. No stack traces, no echo of input.
- IDs are random (UUID v4). Times are UTC ISO 8601.

## Formats

| Field | Rule (proposed; change once the organisers show theirs) |
|---|---|
| `tracking_number` | `^[A-Z0-9-]{6,32}$` |
| children per request | 1 to 5, no duplicates |
| `commune_id` | `^[a-z0-9-]{3,32}$` |
| upload | PDF, JPEG or PNG, max 5 MB, checked by content not file name |

## Lifetimes (proposed)

| Thing | Lifetime |
|---|---|
| Parent session, idle | 15 minutes |
| Approval | 30 days |
| Use-token | 5 minutes, one use |
| Institution request signature | 60 seconds, one use |

## Request status

```
awaiting_approval -> submitted -> checking -> awaiting_items -> with_officer
                                          \-> with_officer -> ready_for_collection -> collected
Ends: rejected, withdrawn, expired
```

- Withdraw is allowed in `awaiting_approval`, `submitted`, `checking`, and only until GDI releases data.
- `rejected` reasons: `already_issued`, `notice_not_matched`, `wrong_area`, `officer_rejected`.
- `notice_not_matched` covers both "no such tracking number" and "not your child".

## Parent API (session cookie)

Cookie: `HttpOnly`, `Secure`, `SameSite=Strict`. New session ID at login.
Every `POST` also needs header `X-CSRF-Token`.

| Method and path | Body | Returns |
|---|---|---|
| `POST /api/auth/start` | none | `{login_id, qr_payload, expires_in}` |
| `POST /api/auth/complete` | `{login_id}` | sets cookie; `{csrf_token}` |
| `POST /api/auth/logout` | none | 204 |
| `GET /api/me` | | `{display_name, csrf_token}` |
| `GET /api/requests` | | own requests only |
| `POST /api/requests` | `{tracking_numbers: [..], commune_id}` | 201 `{request_id, status, fields_to_share: [..]}` |
| `POST /api/requests/{id}/approve` | `{approval_proof}` | `{status: "submitted"}` |
| `GET /api/requests/{id}` | | `{request_id, status, reason, missing_items: [..], timeline: [{status, at}]}` |
| `POST /api/requests/{id}/withdraw` | none | `{status: "withdrawn"}`, or 409 if data already released |
| `POST /api/requests/{id}/items/{item_code}` | file | 202 |

Someone else's request ID returns **404**, same as an unknown one.

`auth/*` and `approval_proof` are placeholders until we see the organisers' CamDigiKey.

## Institution API (signed requests)

Every call carries `Authorization: Bearer <JWS>`, signed with the caller's own
Ed25519 key. Claims: `iss` (caller), `aud` (receiver), `iat`, `exp`, `jti`,
`body_sha256`, `method`, `path`. The receiver checks all of them, rejects a
reused `jti`, and checks the caller is allowed to call that route.
The organisers' CamDX simulation goes in front of this on Saturday.

| From -> to | Method and path | Body | Returns |
|---|---|---|---|
| backend -> commune | `POST /institution/cases` | `{request_id, tracking_numbers}` | 202 |
| backend -> commune | `POST /institution/cases/{request_id}/withdrawn` | none | 204 |
| backend -> commune | `POST /institution/cases/{request_id}/items` | file + `item_code` | 202 |
| commune -> backend | `POST /institution/requests/{request_id}/token` | `{officer_ref}` | `{use_token, expires_at}` |
| commune -> backend | `POST /institution/requests/{request_id}/status` | `{status, reason?, missing_items?}` | 204 |
| commune -> gdi | `POST /institution/releases` | `{request_id, use_token}` | GDI-signed JWS of `{request_id, children, gaps}` |
| gdi -> backend | `POST /institution/tokens/{jti}/redeem` | `{request_id}` | 204, or 409 |

`redeem` is how "withdraw" and "one use" stay true: the backend, in one database
transaction, checks the request is not withdrawn and the token is unused, then
marks it used. GDI releases nothing unless it gets 204.

## Use-token (JWS, EdDSA)

`iss`=`firststeps`, `aud`=`gdi`, `jti`, `iat`, `exp`, `request_id`, `commune_id`,
`parent_ref`, `tracking_numbers`, `fields`.

What GDI compares against the birth notice to match the parent is **not decided**
(depends on what CamDigiKey login returns).

## Commune dashboard API (officer session)

| Method and path | Does |
|---|---|
| `POST /api/login` | Named officer account |
| `GET /api/cases` | This commune's queue only |
| `POST /api/cases/{id}/open` | Duplicate and area check, get token, fetch from GDI, verify GDI signature |
| `POST /api/cases/{id}/issue` | Mark ready for collection |
| `POST /api/cases/{id}/reject` | With reason |

## Suspend a commune

A command run on the backend server, not a web endpoint. A suspended commune
gets 403 `commune_suspended` when asking for a token.
