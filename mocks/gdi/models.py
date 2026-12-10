"""Fake GDI database.

`birth_notices` follows the paper form in Annex 1 of Inter-Ministerial Prakas
No. 4772 P. (13 April 2026). Left out: lunar date, signatures and QR code.

`persons` and `marriages` stand in for GDI's civil register. Their layout is our
own invention: the Prakas does not describe it.
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Time,
)

metadata = MetaData()


def one_of(column: str, *values: str) -> CheckConstraint:
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=f"valid_{column}")


persons = Table(
    "persons",
    metadata,
    Column("person_id", String, primary_key=True),
    Column("surname", String, nullable=False),
    Column("given_name", String, nullable=False),
    Column("sex", String, nullable=False),
    Column("date_of_birth", Date, nullable=False),
    Column("phone", String),
    # Empty means GDI does not hold it: the parent will be asked for it.
    Column("birth_certificate_number", String),
    one_of("sex", "male", "female"),
)

marriages = Table(
    "marriages",
    metadata,
    Column("certificate_number", String, primary_key=True),
    Column("husband_id", ForeignKey("persons.person_id"), nullable=False),
    Column("wife_id", ForeignKey("persons.person_id"), nullable=False),
    Column("married_on", Date, nullable=False),
)

birth_notices = Table(
    "birth_notices",
    metadata,
    # Header
    Column("tracking_number", String, primary_key=True),
    Column("notice_number", String, nullable=False, unique=True),
    # Facility
    Column("health_facility_type", String, nullable=False),
    Column("place_of_birth_type", String, nullable=False),
    Column("place_of_birth_other", String),
    Column("health_facility_code", String(6), nullable=False),
    # Baby. Both names empty means "Unnamed yet".
    Column("baby_surname", String),
    Column("baby_given_name", String),
    Column("baby_sex", String, nullable=False),
    Column("weight_grams", Integer, nullable=False),
    Column("birth_type", String, nullable=False),
    Column("birth_type_other", String),
    Column("date_of_birth", Date, nullable=False),
    Column("time_of_birth", Time, nullable=False),
    # Place of birth
    Column("birth_village", String, nullable=False),
    Column("birth_commune", String, nullable=False),
    Column("birth_district", String, nullable=False),
    Column("birth_province", String, nullable=False),
    Column("attendant_type", String, nullable=False),
    Column("attendant_other", String),
    # Mother
    Column("mother_surname", String, nullable=False),
    Column("mother_given_name", String, nullable=False),
    Column("mother_phone", String),
    Column("mother_village", String, nullable=False),
    Column("mother_commune", String, nullable=False),
    Column("mother_district", String, nullable=False),
    Column("mother_province", String, nullable=False),
    # Father
    Column("father_surname", String),
    Column("father_given_name", String),
    Column("father_phone", String),
    # Footer
    Column("issued_on", Date, nullable=False),
    Column("issued_by", String, nullable=False),
    # GDI's own links to its register. Not printed on the notice.
    Column("mother_person_id", ForeignKey("persons.person_id")),
    Column("father_person_id", ForeignKey("persons.person_id")),
    one_of("place_of_birth_type", "health_facility", "home", "other"),
    one_of("baby_sex", "male", "female"),
    one_of("birth_type", "single", "twin", "triplet", "quadruplet", "other"),
    one_of("attendant_type", "surgeon", "medical_doctor", "midwife", "other"),
    CheckConstraint("weight_grams BETWEEN 1 AND 9999", name="valid_weight"),
)
