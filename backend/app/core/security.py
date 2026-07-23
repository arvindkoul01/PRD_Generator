"""At-rest encryption for BYO LLM provider credentials.

This is a stopgap for local/self-hosted deployments (Fernet + an env-provided key).
Per PRD section 11 ("Security & secrets"), production rollout requires a real
secrets vault (HashiCorp Vault / AWS Secrets Manager) instead of a DB column —
this module keeps the column encrypted in the meantime and isolates the
encrypt/decrypt boundary so swapping in a vault client later only touches
this file.
"""

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


class SecretsError(RuntimeError):
    pass


def _fernet() -> Fernet:
    key = get_settings().secret_encryption_key
    if not key:
        raise SecretsError(
            "SECRET_ENCRYPTION_KEY is not set. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\""
        )
    return Fernet(key.encode())


def encrypt_secret(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt_secret(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as exc:
        raise SecretsError("Could not decrypt stored secret; key mismatch?") from exc
