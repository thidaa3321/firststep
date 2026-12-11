"""Ed25519 signatures as JWS. The algorithm is pinned; the token never chooses it."""
import jwt

from . import config

ALGORITHM = "EdDSA"


def load_key(name: str) -> bytes:
    return (config.KEY_DIR / name).read_bytes()


def sign(claims: dict, private_key: bytes) -> str:
    return jwt.encode(claims, private_key, algorithm=ALGORITHM)


def verify(token: str, public_key: bytes, *, kind: str, audience: str) -> dict:
    """Raises jwt.InvalidTokenError (or a subclass) on any problem."""
    claims = jwt.decode(
        token,
        public_key,
        algorithms=[ALGORITHM],
        audience=audience,
        options={"require": ["exp", "iat", "aud", "sub", "typ"]},
    )
    if claims["typ"] != kind:
        raise jwt.InvalidTokenError("wrong kind of token")
    return claims
