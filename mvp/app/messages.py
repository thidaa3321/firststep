"""The messages FirstSteps sends and receives, as one published contract.

Each model below is exported as a JSON Schema in docs/schemas/ (make_schemas.py), so a commune
system or MOI can check our messages without reading our code. FirstSteps builds every outgoing
message through its model and refuses incoming ones that do not match.

Names follow the organisers' CamDX sandbox (MOI open API): a tracking number is a MOI
BirthNotice.id, a parent reference is a MOI Person.id. Consent fields name MOI's own fields.
"""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from . import config

SCHEMA_BASE = "https://firststeps.example/schemas/"  # placeholder address: not hosted

# ---------------------------------------------------------------- shared keys

TrackingNumber = Annotated[str, StringConstraints(pattern=r"^BIRTH-NOTICE-\d{4}$"), Field(
    description="MOI BirthNotice.id from the hospital birth notice (CamDX sandbox format).",
    examples=["BIRTH-NOTICE-9003"])]
RequestId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$"), Field(
    description="FirstSteps request id: 32 lowercase hex characters (a UUID without dashes).")]
CommuneId = Literal[tuple(sorted(config.COMMUNE_IDS))]
CamdxMember = Annotated[str, StringConstraints(pattern=r"^commune:[a-z0-9-]+$"), Field(
    description="CamDX member code of the receiving commune office.", examples=["commune:tonle-bassac"])]
PersonId = Annotated[str, StringConstraints(pattern=r"^(PERSON|TEAM-PERSON)-\d{4}$"), Field(
    description="MOI Person.id of the approving parent, as CamDigiKey would report it.")]
MissingItem = Annotated[str, StringConstraints(
    pattern=r"^(marriage_certificate|child_name:BIRTH-NOTICE-\d{4})$"), Field(
    description="Something MOI could not supply: a marriage certificate, or a name for the baby on "
                "the given birth notice.")]

# ---------------------------------------------------------------- consent fields

# What a parent approves, in MOI's own names: "subject:Entity.field".
#   subject  child = the child on each birth notice; parent = each parent of that child
#   Entity   MOI sandbox entity (BirthNotice, Person, IdentityDocument, CivilRecord);
#            [X] picks records of type X
#   ext_     a field the sandbox does not hold; filled from team mock data, marked on screen
CONSENT_FIELDS = {
    "child:BirthNotice.id": "Birth notice number (tracking number)",
    "child:BirthNotice.birth_date": "Date of birth",
    "child:BirthNotice.ext_time_of_birth": "Time of birth (team mock)",
    "child:BirthNotice.ext_place_of_birth": "Place of birth (team mock)",
    "child:BirthNotice.ext_birth_weight_g": "Birth weight in grams (team mock)",
    "child:Person.full_name": "Child's name in Latin script",
    "child:Person.full_name_kh": "Child's name in Khmer",
    "child:Person.gender": "Child's sex",
    "parent:Person.full_name": "Parent's name in Latin script",
    "parent:Person.full_name_kh": "Parent's name in Khmer",
    "parent:Person.dob": "Parent's date of birth",
    "parent:Person.gender": "Parent's sex (tells mother from father)",
    "parent:Person.ext_nationality": "Parent's nationality (team mock)",
    "parent:Residence.area_id": "Parent's address: active MOI residence, area named by MOP's code list",
    "parent:IdentityDocument[NATIONAL_ID].document_ref": "Parent's valid national ID number",
    "parent:CivilRecord[MARRIAGE].certificate_ref": "Parents' marriage certificate number",
    "parent:CivilRecord[MARRIAGE].registered_on": "Date the marriage was registered",
}
ConsentField = Literal[tuple(CONSENT_FIELDS)]


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- FirstSteps → commune

class NewCase(Message):
    """FirstSteps tells the commune office a parent approved a birth registration request."""
    model_config = ConfigDict(title="new-case")
    request_id: RequestId
    reference: Annotated[str, StringConstraints(pattern=r"^FS-[0-9A-F]{6}$"), Field(
        description="Short reference the parent and officer can read out.")]
    tracking_numbers: list[TrackingNumber] = Field(min_length=1, max_length=config.MAX_CHILDREN)
    commune: CommuneId


class ChildNameForward(Message):
    """A name the parent gives a baby whose birth notice has none. FirstSteps keeps no copy."""
    model_config = ConfigDict(title="child-name")
    tracking: TrackingNumber
    surname: str = Field(min_length=1, max_length=100)
    given_name: str = Field(min_length=1, max_length=100)


class DocumentForward(Message):
    """Multipart form: a document MOI could not supply, passed on unchanged. FirstSteps keeps no copy."""
    model_config = ConfigDict(title="document-forward")
    item: Literal["marriage_certificate"]
    file: str = Field(description="PDF, JPEG or PNG, at most 5 MB, type checked from the first bytes.",
                      json_schema_extra={"format": "binary"})


class ConsentTokenReply(Message):
    """FirstSteps' answer when a commune asks for a consent token."""
    model_config = ConfigDict(title="consent-token-reply")
    consent_token: str = Field(description="Compact JWS (RFC 7515), EdDSA, claims as in consent-token.")
    expires_in: int = Field(gt=0, le=config.TOKEN_SECONDS, description="Seconds until the token expires.")


class ConsentToken(Message):
    """Claims of the signed consent token (JWT, RFC 7519) a commune shows MOI. One use, 5 minutes."""
    model_config = ConfigDict(title="consent-token")
    typ: Literal["consent-token"] = Field(description="Kind of signed object.")
    iss: Literal["firststeps"] = Field(description="Issuer: FirstSteps signs it.")
    aud: Literal["moi"] = Field(description="Audience: only MOI may accept it.")
    sub: RequestId = Field(description="The request this approval belongs to.")
    commune: CamdxMember = Field(description="The only commune that may use it.")
    prt: PersonId = Field(description="The approving parent (MOI Person.id). MOI checks every "
                                      "birth notice names this person.")
    trk: list[TrackingNumber] = Field(min_length=1, max_length=config.MAX_CHILDREN,
                                      description="Birth notices the parent approved (MOI BirthNotice.id).")
    fields: list[ConsentField] = Field(
        min_length=1,
        description="MOI fields the parent approved, as subject:Entity.field in MOI's own names. "
                    "ext_ = not held by the CamDX sandbox (team mock data).",
        json_schema_extra={"x-field-meanings": CONSENT_FIELDS})
    jti: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")] = Field(
        description="Token id; MOI refuses one it has seen before.")
    iat: int = Field(description="Issued at, seconds since 1970 (RFC 7519 NumericDate).")
    exp: int = Field(description="Expires at, seconds since 1970 (RFC 7519 NumericDate).")


# ---------------------------------------------------------------- commune → FirstSteps

class StatusUpdate(Message):
    """The commune office reports progress on a request."""
    model_config = ConfigDict(title="status-update")
    status: Literal["acknowledged", "duplicate", "conflict", "rejected", "review", "missing",
                    "accepted", "ready", "collected"]
    missing_items: list[MissingItem] = []
    pickup_code: Annotated[str, StringConstraints(pattern=r"^[0-9A-F]{6}$")] | None = None


PUBLISHED = [NewCase, ChildNameForward, DocumentForward, StatusUpdate, ConsentTokenReply, ConsentToken]


def schema(model: type[Message]) -> dict:
    name = model.model_config["title"]
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"{SCHEMA_BASE}{name}.json", **model.model_json_schema()}
