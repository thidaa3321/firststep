"""Creates the two Ed25519 key pairs. Private keys never leave this folder."""
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

KEY_DIR = Path(__file__).resolve().parent


def make_keys(overwrite: bool = False) -> None:
    for owner in ("firststeps", "gdi"):
        private_path = KEY_DIR / f"{owner}_private.pem"
        public_path = KEY_DIR / f"{owner}_public.pem"
        if private_path.exists() and public_path.exists() and not overwrite:
            continue
        key = Ed25519PrivateKey.generate()
        private_path.write_bytes(key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
        public_path.write_bytes(key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        print(f"created {owner} key pair")


if __name__ == "__main__":
    make_keys()
