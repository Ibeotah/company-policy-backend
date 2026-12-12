### `app/schemas.py`
# **Job:** Defines the JSON shapes for requests and responses, following API_CONTRACT.md.
# **Example:** A question of only spaces is trimmed to nothing and rejected. A question of 1001 characters is rejected.


"""Request and response shapes. Matches API_CONTRACT.md."""
from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_QUESTION_LENGTH = 1000


class AskRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be empty")
        if len(value) > MAX_QUESTION_LENGTH:
            raise ValueError(f"question must be at most {MAX_QUESTION_LENGTH} characters")
        return value


class Citation(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)

    doc_id: str
    section: str
    quote: str


class AskResponse(BaseModel):
    question: str
    answered: bool
    answer: str
    citations: list[Citation]


class HealthResponse(BaseModel):
    status: str = "ok"


class ModelAnswer(BaseModel):
    """The JSON shape requested from model."""
    model_config = ConfigDict(coerce_numbers_to_str=True)

    answerable: bool
    answer: str | None = ""
    citations: list[Citation] = Field(default_factory=list)
