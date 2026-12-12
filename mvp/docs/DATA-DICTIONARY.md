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
| Nationality, address | Team mock | not in the MOI `Person` record | The certificate; identifying the parents |
| Mother (all fields) | Team mock | the sandbox birth notice names one parent only | The certificate |
| Marriage certificate number and date | MOI sandbox, or parent upload if MOI has none | `/people/{id}/civil-records`: `record_type=MARRIAGE`, `certificate_ref`, `registered_on` | Parents' civil status |

New births: every sandbox birth except `BIRTH-NOTICE-0007` is already registered, so notices
`BIRTH-NOTICE-9001` and `9002` are team mock births for real sandbox couples (CHAN Vichet and
LY Socheata; TEP Socheata and MEAS Sopheak). Their parents, IDs and marriages still come from MOI.
The twins `9003`, `9004` (the main demo) are team mock births for MEAS Visal (sandbox) and
KEO Sophea (`TEAM-PERSON-0006`, team mock). MOI has no marriage record for the pair, and the
second twin has no name yet, so the parent supplies both.

## Unnamed baby

A parent may name the baby after the birth notice. If the notice's child has no name, MOI releases
the rest with a gap `child_name:<notice>`. The commune asks the parent; the parent types surname
and given name; FirstSteps forwards them to the commune and keeps no copy (the exchange log shows
neither the name nor the notice number). The officer accepts or sends back. No certificate is
issued without a name. The birth notice itself is not changed. Not checked: the legal rules for
naming a child after the notice.

## Duplicate check

The duplicate check reads `/civil-records?record_type=BIRTH&birth_notice_id=…`. A `REGISTERED` or
`CORRECTED` birth record means a certificate already exists.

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
