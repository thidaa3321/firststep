# Data dictionary

Every field that moves, where it comes from, and who receives it. All values are synthetic.

## Shared keys

These let the systems talk about the same thing.

| Key | Example | Used by |
|---|---|---|
| Birth notice tracking number | `BN-260201` | Hospital, parent, FirstSteps, commune, GDI |
| Request ID | random 32 characters | FirstSteps, commune, GDI |
| Commune code | `tonle-bassac` | FirstSteps, commune, GDI |
| Parent reference | `KH-SIM-0001` | Login provider, FirstSteps, GDI |

## Certificate data

Released by GDI to the commune named in the token, and to nobody else.

| Field | Source | Needed for |
|---|---|---|
| Child name, sex | Hospital birth notice | The certificate |
| Date, time, place of birth; birth weight | Hospital birth notice | The certificate |
| Mother's and father's name, date of birth, nationality | GDI registry | The certificate |
| Parent ID number, address | GDI registry | Identifying the parents |
| Marriage certificate number and date | GDI registry, or parent upload if GDI has none | Parents' civil status |

## What each party holds

| Party | Holds | Never holds |
|---|---|---|
| FirstSteps | Parent reference, tracking numbers, commune, signed approval, status, timeline | Names of children or the other parent, ID numbers, any GDI data |
| Commune | The case, data released by GDI, uploaded documents, certificates issued | Any key that can create a token |
| GDI | Birth notices, civil registry, which tokens were used | Parent's login or PIN |
| Exchange log | Who called whom, when, result; values masked | Names, ID numbers, full tracking numbers |

## Matching a parent to a child

A birth notice carries the parents' **names and phone numbers**, not an ID number. GDI
releases data only if the logged-in parent matches the mother or father on **every** notice,
by name and phone. A wrong number and someone else's child give the same answer.
