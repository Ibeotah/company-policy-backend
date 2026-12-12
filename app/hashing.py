### `app/hashing.py`
# **Job:** Computes a SHA-256 fingerprint from bytes. It does one thing only.
# **Example:** Changing "10 paid sick days" to "12 paid sick days" produces a different fingerprint.


"""Computes a SHA-256 fingerprint of file bytes."""
import hashlib


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()