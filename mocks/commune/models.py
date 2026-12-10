"""Fake commune office database: officers, issued certificates and cases."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    MetaData,
    String,
    Table,
)

metadata = MetaData()

# Same values as "Request status" in docs/API.md, from the point a case arrives.
CASE_STATUSES = (
    "submitted",
    "checking",
    "awaiting_items",
    "with_officer",
    "ready_for_collection",
    "collected",
    "rejected",
    "withdrawn",
    "expired",
)

communes = Table(
    "communes",
    metadata,
    Column("commune_id", String, primary_key=True),
    Column("name", String, nullable=False),
)

officers = Table(
    "officers",
    metadata,
    Column("username", String, primary_key=True),
    Column("display_name", String, nullable=False),
    Column("commune_id", ForeignKey("communes.commune_id"), nullable=False),
    # Empty means the account cannot log in. Set when officer login is built.
    Column("password_hash", String),
)

# Used for the "already issued" check.
birth_certificates = Table(
    "birth_certificates",
    metadata,
    Column("certificate_number", String, primary_key=True),
    Column("tracking_number", String, nullable=False, unique=True),
    Column("commune_id", ForeignKey("communes.commune_id"), nullable=False),
    Column("child_surname", String, nullable=False),
    Column("child_given_name", String, nullable=False),
    Column("date_of_birth", Date, nullable=False),
    Column("issued_on", Date, nullable=False),
)

cases = Table(
    "cases",
    metadata,
    Column("request_id", String(36), primary_key=True),
    Column("commune_id", ForeignKey("communes.commune_id"), nullable=False),
    Column("status", String, nullable=False),
    Column("reason", String),
    Column("received_at", DateTime(timezone=True), nullable=False),
    CheckConstraint(
        "status IN (" + ", ".join(f"'{s}'" for s in CASE_STATUSES) + ")",
        name="valid_status",
    ),
)

case_children = Table(
    "case_children",
    metadata,
    Column("request_id", ForeignKey("cases.request_id", ondelete="CASCADE"), primary_key=True),
    Column("tracking_number", String, primary_key=True),
)
