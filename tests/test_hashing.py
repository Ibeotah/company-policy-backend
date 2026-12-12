### `tests/test_hashing.py`
# **Job:** Checks that the fingerprint is stable and that it changes when the content changes.


from app.hashing import sha256_hex


def test_same_bytes_give_same_fingerprint():
    assert sha256_hex(b"10 paid sick days") == sha256_hex(b"10 paid sick days")


def test_changed_bytes_give_different_fingerprint():
    assert sha256_hex(b"10 paid sick days") != sha256_hex(b"12 paid sick days")




