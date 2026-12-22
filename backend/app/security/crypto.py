"""AES-256-GCM envelope encryption: per-file data key wrapped by the master key."""

import base64
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings

_KEY_ID = "master-1"


def _master_bytes() -> bytes:
    settings = get_settings()
    if settings.master_key:
        return bytes.fromhex(settings.master_key)
    settings.key_dir.mkdir(parents=True, exist_ok=True)
    path = settings.key_dir / "master.key"
    if path.exists():
        return bytes.fromhex(path.read_text(encoding="utf-8").strip())
    key = secrets.token_bytes(32)
    path.write_text(key.hex(), encoding="utf-8")
    return key


def encrypt_secret(value: str, aad: str) -> str:
    """Encrypts a small secret for storage; AAD binds it to its owner row."""
    nonce = secrets.token_bytes(12)
    ciphertext = AESGCM(_master_bytes()).encrypt(nonce, value.encode("utf-8"), aad.encode("utf-8"))
    return base64.b64encode(nonce + ciphertext).decode("ascii")


def decrypt_secret(blob: str, aad: str) -> str:
    """Decrypts a value sealed by encrypt_secret."""
    raw = base64.b64decode(blob)
    plaintext = AESGCM(_master_bytes()).decrypt(raw[:12], raw[12:], aad.encode("utf-8"))
    return plaintext.decode("utf-8")


def encrypt_file(file_id: str, case_id: str, plaintext: bytes) -> dict:
    """Returns blob filename (relative), wrapped dek, nonce and sha256, all encoded."""
    import hashlib

    master = AESGCM(_master_bytes())
    dek = secrets.token_bytes(32)
    nonce = secrets.token_bytes(12)
    aad = f"{file_id}|{case_id}".encode()
    ciphertext = AESGCM(dek).encrypt(nonce, plaintext, aad)
    wrapped = master.encrypt(nonce, dek, b"clauseboard-wrapped-dek")
    return {
        "blob_name": f"{secrets.token_hex(8)}.bin",
        "blob": ciphertext,
        "wrapped_dek": base64.b64encode(wrapped).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "key_id": _KEY_ID,
        "sha256": hashlib.sha256(plaintext).hexdigest(),
        "size": len(plaintext),
    }


def decrypt_file(row: dict) -> bytes:
    """Decrypts a source_files row; AAD binds the blob to its file and case."""
    import base64
    import hashlib

    settings = get_settings()
    blob_path = settings.blob_dir / row["blob_path"]
    ciphertext = blob_path.read_bytes()
    master = AESGCM(_master_bytes())
    wrapped = base64.b64decode(row["wrapped_dek"])
    nonce = base64.b64decode(row["nonce"])
    dek = master.decrypt(nonce, wrapped, b"clauseboard-wrapped-dek")
    plaintext = AESGCM(dek).decrypt(nonce, ciphertext, f"{row['id']}|{row['case_id']}".encode())
    if hashlib.sha256(plaintext).hexdigest() != row["sha256"]:
        raise ValueError("file integrity check failed")
    return plaintext


def write_blob(blob_name: str, blob: bytes) -> None:
    settings = get_settings()
    settings.blob_dir.mkdir(parents=True, exist_ok=True)
    (settings.blob_dir / blob_name).write_bytes(blob)
