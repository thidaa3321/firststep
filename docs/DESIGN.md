# System design

> **In short:** the parent approves once. The commune office gets a permission that
> works once and lasts minutes. GDI checks that permission, checks the parent really
> is the child's parent, and confirms with FirstSteps that the parent has not withdrawn.
> Only then does it release the data to the commune. The parent watches each step on a timeline.

Status labels: **Built** = exists and tested. **Planned** = designed, not built yet.
**Proposed** = Claude's suggestion, not yet reviewed by the team.
Every design below is **Planned** unless marked otherwise. Exact routes and message fields
are in [API.md](API.md).

## 1. Main flow

```mermaid
sequenceDiagram
    autonumber
    actor P as Parent
    participant FS as FirstSteps
    participant CDK as CamDigiKey
    participant C as Commune
    participant G as GDI

    P->>CDK: Scan QR, enter PIN
    CDK-->>FS: Parent identity
    P->>FS: Tracking number for each child
    FS-->>P: Fields that will be shared
    P->>FS: Approve, confirm with PIN
    Note over FS: Signs the approval and keeps it
    FS->>C: New case: request ID and tracking numbers
    Note over C: No certificate issued yet?<br/>Child born in this area?
    C->>FS: Ask for a one-time token
    Note over FS: Caller is the named commune?<br/>Not suspended? Not withdrawn?<br/>Approval still valid?
    FS-->>C: Token, valid 5 minutes, one use
    C->>G: Request ID and token
    Note over G: Token signed by FirstSteps?<br/>Sent by the named commune?<br/>Parent matches each birth notice?
    G->>FS: Redeem the token
    Note over FS: One database transaction:<br/>not withdrawn, not used, mark used
    FS-->>G: OK
    G-->>C: Signed parent and child data, list of gaps
    Note over C: Checks GDI signature,<br/>same request ID, fresh
    C->>FS: Status: with officer
    Note over C: Officer reviews and issues
    C->>FS: Status: ready for collection
    FS-->>P: Timeline shows each step
    P->>C: One visit: ID check, collect certificate
```

Each office-to-office call goes through CamDX and is signed by the caller (section 7).

## 2. Missing item flow

Runs when GDI does not hold an item, for example a marriage certificate.

```mermaid
sequenceDiagram
    actor P as Parent
    participant FS as FirstSteps
    participant C as Commune
    participant G as GDI

    G-->>C: Data and gaps: marriage certificate
    C->>FS: Status: awaiting items, marriage certificate
    FS-->>P: Timeline asks for that item only
    P->>FS: Upload the file
    Note over FS: Listed item only?<br/>Size under 5 MB?<br/>Real file type PDF, JPEG or PNG?
    FS->>C: Forward the file
    Note over FS: Delete the file
    C->>FS: Status: with officer
    Note over C: Officer checks the document is genuine
```

**Proposed item codes:** `marriage_certificate`, `mother_birth_certificate`,
`father_birth_certificate`. GDI reports a gap when its register has no matching record.

## 3. Withdraw

The parent can withdraw until GDI releases the data. The redeem step makes this hold
even if a token was already issued (decision D13).

```mermaid
sequenceDiagram
    actor P as Parent
    participant FS as FirstSteps
    participant C as Commune
    participant G as GDI

    alt Withdraw before release
        P->>FS: Withdraw
        FS->>C: Case withdrawn
        FS-->>P: Status: withdrawn
        C->>G: Token sent earlier, still in date
        G->>FS: Redeem the token
        FS-->>G: Refused: withdrawn
        Note over G: Releases nothing
    else Withdraw after release
        P->>FS: Withdraw
        FS-->>P: Refused: data already released
    end
```

## 4. Request status

```mermaid
stateDiagram-v2
    [*] --> awaiting_approval: parent enters tracking numbers
    awaiting_approval --> submitted: parent approves
    submitted --> checking: commune receives case
    checking --> with_officer: nothing missing
    checking --> awaiting_items: GDI reports a gap
    awaiting_items --> with_officer: item uploaded
    with_officer --> ready_for_collection: officer issues
    ready_for_collection --> collected: parent collects

    checking --> rejected: already issued, not matched or wrong area
    with_officer --> rejected: officer rejects

    awaiting_approval --> withdrawn: parent withdraws
    submitted --> withdrawn: parent withdraws
    checking --> withdrawn: only before GDI releases data

    awaiting_approval --> expired: never approved
    awaiting_items --> expired: approval runs out

    rejected --> [*]
    withdrawn --> [*]
    expired --> [*]
    collected --> [*]
```

- **Proposed:** which states can expire. The rest comes from [API.md](API.md).
- When a request reaches an end state, the case closes and its personal data is deleted
  (section 6).

## 5. Security checks the demo must show

| Attack | Where it is stopped | What the user sees |
|---|---|---|
| Replayed token | Redeem: token already used. GDI also refuses a reused token ID. | Commune: "token already used" |
| Wrong tracking number | GDI: no notice, or parent does not match | Parent: "not matched", same text for both cases |
| Suspended commune | FirstSteps refuses the token | Commune: "commune suspended" |
| Certificate already issued | Commune duplicate check | Parent: "rejected, already issued" |

Test data for each one is in [TEST-DATA.md](TEST-DATA.md).

## 6. Data model

### GDI (Built)

`birth_notices` follows the form in Annex 1 of Prakas 4772. Only the main columns are shown.
Full list: `mocks/gdi/models.py`.

```mermaid
erDiagram
    persons ||--o{ birth_notices : "mother of"
    persons ||--o{ birth_notices : "father of"
    persons ||--o{ marriages : "husband in"
    persons ||--o{ marriages : "wife in"

    persons {
        string person_id PK
        string surname
        string given_name
        string sex
        date date_of_birth
        string phone
        string birth_certificate_number "empty means GDI lacks it"
    }
    marriages {
        string certificate_number PK
        string husband_id FK
        string wife_id FK
        date married_on
    }
    birth_notices {
        string tracking_number PK
        string notice_number UK
        string health_facility_code
        string baby_surname "empty if unnamed"
        string baby_given_name
        string baby_sex
        int weight_grams
        string birth_type "single, twin and more"
        date date_of_birth
        time time_of_birth
        string birth_commune
        string mother_surname
        string mother_given_name
        string mother_phone
        string father_surname
        string father_given_name
        string father_phone
        string mother_person_id FK
        string father_person_id FK
    }
```

### Commune (Built)

```mermaid
erDiagram
    communes ||--o{ officers : employs
    communes ||--o{ birth_certificates : issued
    communes ||--o{ cases : receives
    cases ||--|{ case_children : includes

    communes {
        string commune_id PK
        string name
    }
    officers {
        string username PK
        string display_name
        string commune_id FK
        string password_hash "empty means cannot log in"
    }
    birth_certificates {
        string certificate_number PK
        string tracking_number UK
        string commune_id FK
        string child_surname
        string child_given_name
        date date_of_birth
        date issued_on
    }
    cases {
        string request_id PK
        string commune_id FK
        string status
        string reason
        datetime received_at
    }
    case_children {
        string request_id PK
        string tracking_number PK
    }
```

### FirstSteps (Proposed)

PostgreSQL. No family records. Fields marked "encrypted" are encrypted before storing.

```mermaid
erDiagram
    requests ||--|{ request_children : covers
    requests ||--|| approvals : "approved by"
    requests ||--o{ use_tokens : issues
    requests ||--o{ timeline_events : shows
    requests ||--o{ missing_items : needs
    requests ||--o{ audit_log : "logged in"

    requests {
        uuid request_id PK
        string parent_ref "encrypted, deleted at close"
        string commune_id
        string status
        string reason
        datetime created_at
        datetime closed_at
    }
    request_children {
        uuid request_id PK
        string tracking_number PK "encrypted, deleted at close"
    }
    approvals {
        uuid request_id PK
        string signed_approval "JWS"
        datetime expires_at
    }
    use_tokens {
        string jti PK
        uuid request_id FK
        string commune_id
        datetime expires_at
        datetime used_at "set once by redeem"
    }
    timeline_events {
        int id PK
        uuid request_id FK
        string status
        datetime at
    }
    missing_items {
        uuid request_id PK
        string item_code PK
        datetime received_at
    }
    audit_log {
        int id PK
        uuid request_id "kept after close"
        string action
        string actor "office or role, never a person's data"
        datetime at
    }
    suspended_communes {
        string commune_id PK
        datetime suspended_at
    }
```

## 7. Approval, token and signed calls

| Item | Signed by | Holds | Lifetime | Kept at |
|---|---|---|---|---|
| Approval | FirstSteps | Parent reference, tracking numbers, commune, fields | 30 days, or until withdrawn | FirstSteps only |
| Use-token | FirstSteps | Request ID, commune, parent reference, tracking numbers, fields | 5 minutes, one use | Commune, briefly |
| Office-to-office call | The calling office | Caller, receiver, method, path, body hash, ID | 60 seconds, one use | Not kept |
| GDI reply | GDI | Request ID, children's data, gaps | Accepted once | Commune |

All signatures are Ed25519, in JWS format. The receiver always expects EdDSA and ignores
whatever algorithm the token itself claims. Signing keys stay out of git. Where they are
stored is not decided.

Why the split: a hacked commune holds nothing long-lived to steal. Queue time cannot expire
the approval.

```mermaid
stateDiagram-v2
    [*] --> issued: commune asks, all checks pass
    issued --> used: GDI redeems, request not withdrawn
    issued --> expired: 5 minutes pass
    issued --> refused: redeem finds request withdrawn
    used --> [*]: any second use is refused
    expired --> [*]
    refused --> [*]
```

## 8. Matching the parent to the child

The birth notice has no ID number. It has names and phone numbers (Prakas 4772, Praka 4).

**Rule (agreed 10 Dec):** GDI matches the logged-in parent to each birth notice by
**phone number plus name**, as mother or father.

- If any child does not match, the whole request is refused with `notice_not_matched`.
  The same answer is given for "no such tracking number", so nobody can probe numbers.
- **Not checked:** whether CamDigiKey login gives us the parent's phone number and name.
- **Not decided:** how to compare names written differently, for example spacing or
  Khmer versus Latin script.
