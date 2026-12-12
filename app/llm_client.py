# app/llm_client.py
# **Job:** Turns the model's JSON reply into a checked Python object. The call to Ollama is in `ollama_client.py`. This file does not check citations; that is another file's job.
# **Example:** The model replies with `{"answerable": true, ...}`. The function confirms the shape is right, or raises an error that triggers a retry.



"""Parses the JSON reply from the model into a checked object."""
import json


from pydantic import ValidationError


from app.errors import ModelOutputError
from app.schemas import ModelAnswer



def parse_model_answer(raw: str) -> ModelAnswer:
    text = raw.strip()
    if text.startswith("```"):  # remove a markdown code fence if the model added one
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]


    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ModelOutputError(f"reply was not valid JSON ({exc.msg})") from exc


    try:
        return ModelAnswer.model_validate(data)
    except ValidationError as exc:
        raise ModelOutputError("reply JSON did not have the required fields") from exc