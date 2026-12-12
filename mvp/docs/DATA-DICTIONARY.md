# Data dictionary

Every field that moves, where it comes from, and who receives it. All values are synthetic.

- **MOI sandbox:** read live from the organisers' CamDX hackathon sandbox (`https://sbh-api.tsc.gov.kh`, MOI routes). Field names as in its `openapi.json` 0.4.0.
- **Team mock:** invented by the FirstSteps team where the sandbox holds nothing (`data/moi_supplement.json`). Marked with `*` and "added by team" on screen.

## Shared keys

These let the systems talk about the same thing.

| Key | Example | Used by |
|---|---|---|
| Birth notice tracking number = MOI `BirthNotice.id` | `BIRTH-NOTICE-0007` | Parent, FirstSteps, commune, MOI |
| Parent reference = MOI `Person.id` (from the simulated CamDigiKey login) | `PERSON-0007` | Login, FirstSteps, MOI |
| Request ID | random 32 characters | FirstSteps, commune, MOI |
| Commune code ↔ MOI area | `tonle-bassac` ↔ `GEO-AREA-0003` (team mock link) | FirstSteps, commune, MOI |

## Certificate data

Released by MOI to the commune named in the token, and to nobody else.

| Field | Source | Sandbox route or field | Needed for |
|---|---|---|---|
| Child name, sex | MOI sandbox (team mock for the new babies on notices 9001, 9002) | `/people/{child_id}`: `full_name`, `full_name_kh`, `gender` | The certificate |
| Child name when the notice has none | Parent, reviewed by the commune officer | not in MOI: `POST /api/requests/{id}/child-name` → commune | The certificate |
| Date of birth | MOI sandbox | birth notice `birth_date` | The certificate |
| Time and place of birth, birth weight | Team mock | not in the sandbox | The certificate |
| Father's name, date of birth | MOI sandbox | `/people/{parent_id}`: `full_name`, `dob` | The certificate |
| Father's ID number | MOI sandbox | `/people/{id}/identity-documents`: valid `NATIONAL_ID` `document_ref` | Identifying the parents |
| Nationality | Team mock | not in the MOI `Person` record | The certificate; identifying the parents |
| Address | MOI sandbox + MOP code list; team mock if no residence | `/people/{id}/residences` `area_id` → `/mop/open-api/v1/geo-areas` names | The certificate; identifying the parents |
| Mother (all fields) | Team mock | the sandbox birth notice names one parent only | The certificate |
| Marriage certificate number and date | MOI sandbox, or parent upload if MOI has none | `/people/{id}/civil-records`: `record_type=MARRIAGE`, `certificate_ref`, `registered_on` | Parents' civil status |

New births: every sandbox birth except `BIRTH-NOTICE-0007` is already registered, so notices
`BIRTH-NOTICE-9001` and `9002` are team mock births for real sandbox couples (CHAN Vichet and
LY Socheata; TEP Socheata and MEAS Sopheak). Their parents, IDs and marriages still come from MOI.
The twins `9003`, `9004` (the main demo) are team mock births for MEAS Visal (sandbox) and
KEO Sophea (`TEAM-PERSON-0006`, team mock). MOI has no marriage record for the pair, and the
second twin has no name yet, so the parent supplies both.

## Consent fields: MOI names and standards

The parent's approval (consent token, `fields` claim) lists the exact MOI fields below. Names are
the organisers' CamDX sandbox names, as `subject:Entity.field`; `ext_` marks a field the sandbox
does not hold (team mock). MOI releases only listed fields and refuses any other name. Schema:
`docs/schemas/consent-token.json`.

| Consent field (MOI name) | Reply key → certificate | Format today | Standard |
|---|---|---|---|
| `child:BirthNotice.id` | `tracking` | `BIRTH-NOTICE-0007` | Sandbox id |
| `child:BirthNotice.birth_date` | `date_of_birth` | `2026-12-07` | ISO 8601 date |
| `child:BirthNotice.ext_time_of_birth` | `time_of_birth` | `08:10`, Phnom Penh time | ISO 8601 time |
| `child:BirthNotice.ext_place_of_birth` | `place_of_birth` | text with sandbox `FACILITY-0001` | Sandbox facility id |
| `child:BirthNotice.ext_birth_weight_g` | `birth_weight_g` | `2450` | Grams (SI) |
| `child:Person.full_name` | `child_name` | `MEAS Chanthy` | Latin script, as in the sandbox |
| `child:Person.full_name_kh` | `child_name_kh` | `មាស ចន្ធី` | Khmer script, Unicode NFC |
| `child:Person.gender` | `sex` | `Female` / `Male` (sandbox `F` / `M`) | Maps to ISO/IEC 5218 (2 / 1); not sent as that code yet |
| `parent:Person.full_name`, `full_name_kh` | `name`, `name_kh` | as for the child | as for the child |
| `parent:Person.dob` | `date_of_birth` | `1990-05-14` | ISO 8601 date |
| `parent:Person.gender` | `role` | `mother` / `father` | from sandbox `F` / `M` |
| `parent:Person.ext_nationality` | `nationality` | `Cambodian` | ISO 3166-1 alpha-3 `KHM` planned, not yet |
| `parent:Residence.area_id` | `address`, `address_kh`, `address_area` | `Wat Phnom, Daun Penh, Phnom Penh`, Khmer names, `AREA-0008 (GEO-0.2)` | MOI residence (`/people/{id}/residences`, active) → MOP area code list (`/mop/open-api/v1/geo-areas`, version `GEO-0.2`): commune → district → province. Team mock text only when MOI has no residence |
| `parent:IdentityDocument[NATIONAL_ID].document_ref` | `id_number` | sandbox document ref, valid ones only | Sandbox id |
| `parent:CivilRecord[MARRIAGE].certificate_ref` | `marriage.certificate_no` | `CERT-3001` | Sandbox id |
| `parent:CivilRecord[MARRIAGE].registered_on` | `marriage.date` | `2015-06-30` | ISO 8601 date |

Around the data: messages are JSON checked against JSON Schema 2020-12 (`docs/schemas/`); tokens
are JWT (RFC 7519) signed with Ed25519 (EdDSA, RFC 8037); timestamps in tokens are RFC 7519
NumericDate; other timestamps ISO 8601 UTC. Every call between institutions names its sender
(CamDX member code, e.g. `commune:tonle-bassac`).

## Unnamed baby

A parent may name the baby after the birth notice. If the notice's child has no name, MOI releases
the rest with a gap `child_name:<notice>`. The commune asks the parent; the parent types surname
and given name; FirstSteps forwards them to the commune and keeps no copy (the exchange log shows
neither the name nor the notice number). The officer accepts or sends back. No certificate is
issued without a name. The birth notice itself is not changed. Not checked: the legal rules for
naming a child after the notice.

## Commune accepts the request

The commune office takes the request on (`acknowledged`) before asking for a token. How it checks
for an existing certificate is its own internal process: FirstSteps does not simulate it. FirstSteps
still accepts the statuses `duplicate` and `conflict` if a commune's system reports them.

## What each party holds

| Party | Holds | Never holds |
|---|---|---|
| FirstSteps | Parent reference, tracking numbers, commune, signed approval, status, timeline | Names of children or the other parent, ID numbers, any MOI data |
| Commune | The case, data released by MOI, uploaded documents, names given by parents, certificates issued in the demo | Any key that can create a token |
| MOI release point | Which tokens were used, the sandbox token | Parent's login or PIN |
| CamDX sandbox (organisers) | The MOI records | Anything we write: it is read-only |
| Exchange log | Who called whom, when, result; ids and values masked | Names, ID numbers, full ids, the sandbox token |

## Matching a parent to a child

MOI releases data only if **every** tracking number is in the logged-in parent's own list
(`/people/{parent}/birth-notices`) with that person as `parent_id` or `guardian_id`. A wrong
number and someone else's child give the same answer.
