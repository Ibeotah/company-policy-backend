### `tests/test_chunker.py`
# **Job:** Checks that sections become chunks, that the title block is not stored as a chunk, and that long sections are split while keeping their section number.



from app.chunker import split_document

SAMPLE = """> FICTIONAL DOCUMENT

# Sick Leave Policy
**Kestrel Nova Ltd**

## 1. Entitlement
Employees receive up to **10 paid sick days** per calendar year.

## 2. Reporting absence
- Notify your line manager before 10:00.
"""


def test_one_chunk_per_section():
    chunks = split_document("02_sick_leave_policy", SAMPLE)
    assert [(c.section, c.section_title) for c in chunks] == [
        ("1", "Entitlement"),
        ("2", "Reporting absence"),
    ]
    assert chunks[0].doc_id == "02_sick_leave_policy"
    assert chunks[0].doc_title == "Sick Leave Policy"


def test_title_block_is_not_a_chunk():
    chunks = split_document("02_sick_leave_policy", SAMPLE)
    assert all("FICTIONAL" not in c.text for c in chunks)


def test_long_section_is_split_and_keeps_its_number():
    body = "\n".join(f"- Item {i} " + "x" * 100 for i in range(20))
    chunks = split_document("demo", f"## 3. Long section\n{body}\n")
    assert len(chunks) > 1
    assert all(c.section == "3" for c in chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
