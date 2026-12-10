import re

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from mocks.commune import models as commune
from mocks.commune.seed import SEED_FILE as COMMUNE_SEED
from mocks.db import load, make_engine
from mocks.gdi import models as gdi
from mocks.gdi.seed import SEED_FILE as GDI_SEED


@pytest.fixture
def gdi_db(tmp_path):
    engine = make_engine(tmp_path / "gdi.db")
    assert load(engine, gdi.metadata, GDI_SEED)
    yield engine
    engine.dispose()


@pytest.fixture
def commune_db(tmp_path):
    engine = make_engine(tmp_path / "commune.db")
    assert load(engine, commune.metadata, COMMUNE_SEED)
    yield engine
    engine.dispose()


def rows(engine, table):
    with engine.connect() as connection:
        return connection.execute(select(table)).mappings().all()


def count(engine, table):
    with engine.connect() as connection:
        return connection.execute(select(func.count()).select_from(table)).scalar_one()


def test_tracking_numbers_match_the_agreed_format(gdi_db):
    for notice in rows(gdi_db, gdi.birth_notices):
        assert re.fullmatch(r"[A-Z0-9-]{6,32}", notice["tracking_number"])


def test_notice_parents_agree_with_the_register(gdi_db):
    people = {p["person_id"]: p for p in rows(gdi_db, gdi.persons)}

    for notice in rows(gdi_db, gdi.birth_notices):
        for role in ("mother", "father"):
            person = people[notice[f"{role}_person_id"]]
            assert notice[f"{role}_surname"] == person["surname"]
            assert notice[f"{role}_given_name"] == person["given_name"]
            assert notice[f"{role}_phone"] == person["phone"]


def test_demo_has_twins(gdi_db):
    twins = [n for n in rows(gdi_db, gdi.birth_notices) if n["birth_type"] == "twin"]

    assert len(twins) == 2
    assert twins[0]["mother_person_id"] == twins[1]["mother_person_id"]


def test_demo_has_exactly_one_family_without_a_marriage_record(gdi_db):
    married = {m["wife_id"] for m in rows(gdi_db, gdi.marriages)}
    unmarried = {
        n["tracking_number"]
        for n in rows(gdi_db, gdi.birth_notices)
        if n["mother_person_id"] not in married
    }

    assert unmarried == {"FS-2026-000301"}


def test_already_issued_certificate_matches_a_gdi_notice(gdi_db, commune_db):
    notices = {n["tracking_number"]: n for n in rows(gdi_db, gdi.birth_notices)}
    [certificate] = rows(commune_db, commune.birth_certificates)
    notice = notices[certificate["tracking_number"]]

    assert certificate["child_given_name"] == notice["baby_given_name"]
    assert certificate["date_of_birth"] == notice["date_of_birth"]


def test_officers_cannot_log_in_yet(commune_db):
    assert all(o["password_hash"] is None for o in rows(commune_db, commune.officers))


def test_loading_twice_does_not_duplicate(gdi_db):
    before = count(gdi_db, gdi.birth_notices)

    assert load(gdi_db, gdi.metadata, GDI_SEED) is False
    assert count(gdi_db, gdi.birth_notices) == before


def test_reset_restores_the_seed_data(commune_db):
    with commune_db.begin() as connection:
        connection.execute(commune.birth_certificates.delete())

    assert load(commune_db, commune.metadata, COMMUNE_SEED, reset=True)
    assert count(commune_db, commune.birth_certificates) == 1


def test_database_rejects_a_second_certificate_for_the_same_birth(commune_db):
    [existing] = rows(commune_db, commune.birth_certificates)

    with pytest.raises(IntegrityError), commune_db.begin() as connection:
        connection.execute(
            commune.birth_certificates.insert().values(
                **{**existing, "certificate_number": "CERT-TEST-0002"}
            )
        )


def test_database_rejects_a_link_to_a_missing_person(gdi_db):
    with pytest.raises(IntegrityError), gdi_db.begin() as connection:
        connection.execute(
            gdi.marriages.insert().values(
                certificate_number="MC-BAD",
                husband_id="P-nobody",
                wife_id="P-101",
                married_on=rows(gdi_db, gdi.marriages)[0]["married_on"],
            )
        )
