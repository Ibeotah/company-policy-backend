### `app/loader.py`
# **Job:** Finds the `.md` files in the policy folder and reads them. Each file gets a `doc_id` and a fingerprint.
# **Example:** `policies/02_sick_leave_policy.md` becomes `doc_id = "02_sick_leave_policy"`.

"""Reads policy .md files and fingerprints them."""
from dataclasses import dataclass
from pathlib import Path

from app.hashing import sha256_hex


@dataclass(frozen=True)
class PolicyDocument:
    doc_id: str   # file name without .md, used in citations
    text: str     # full file text
    sha256: str   # fingerprint of the exact bytes on disk


def load_policy_documents(policy_dir: str) -> list[PolicyDocument]:
    folder = Path(policy_dir)
    if not folder.is_dir():
        raise FileNotFoundError(f"policy folder not found: {folder.resolve()}")

    documents = []
    for path in sorted(folder.glob("*.md")):
        data = path.read_bytes()
        documents.append(
            PolicyDocument(
                doc_id=path.stem,
                text=data.decode("utf-8-sig"),
                sha256=sha256_hex(data),
            )
        )

    if not documents:
        raise FileNotFoundError(f"no .md files found in {folder.resolve()}")
    return documents