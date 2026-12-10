# Test data

All invented. Phone numbers start with `000` so they cannot be real.

## Which tracking number shows what

| Tracking number | Parents (mother, father) | Baby | Use it to show |
|---|---|---|---|
| `FS-2026-000101` | Sok Chanthy, Chea Vibol | Chea Sophea | Normal flow |
| `FS-2026-000201`, `FS-2026-000202` | Keo Sreyleak, Lim Rithy | Twins: Lim Piseth, Lim Sreypov | One approval, two children |
| `FS-2026-000301` | Nuon Pisey, Heng Dara | Unnamed yet | Missing item: no marriage record |
| `FS-2026-000401` | Ros Malis, Tep Sovann | Tep Kosal | Rejected: certificate already issued |
| `FS-2026-000501` | Van Sothea, Meas Bunthoeun | Meas Sreyna, born at home | Other commune (`demo-b`) |

Wrong tracking number demo: log in as one family and enter another family's number,
or a number that does not exist, such as `FS-2026-999999`.

These show the data is in place. The checks that act on it are not built yet.

## Where it lives

| Database | Tables | Seed file |
|---|---|---|
| GDI | `birth_notices` (fields from the Prakas Annex 1 form), `persons`, `marriages` | `mocks/gdi/seed.json` |
| Commune | `communes`, `officers`, `birth_certificates`, `cases`, `case_children` | `mocks/commune/seed.json` |

Officer accounts have no password yet, so they cannot log in.

## Reset to a clean start

```bash
docker compose exec gdi python -m mocks.gdi.seed --reset
docker compose exec commune python -m mocks.commune.seed --reset
```

After editing a seed file, rebuild first: `docker compose up -d --build`, then reset.
