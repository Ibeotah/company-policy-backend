### `app/routes/ask.py`
# **Job:** Handles `POST /ask`. It passes the question to the pipeline and returns the result. The header `X-Top-Score` is extra information for threshold tuning. It is not part of the JSON body, so the contract shape is unchanged.
# **Example:** `curl -i` shows `X-Top-Score: 0.5123` in the headers.


"""Handles POST /ask."""
from fastapi import APIRouter, Request, Response

from app.pipeline import AskPipeline
from app.schemas import AskRequest, AskResponse

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest, request: Request, response: Response) -> AskResponse:
    pipeline: AskPipeline = request.app.state.pipeline
    result = pipeline.answer(payload.question)

    # Used by eval/run_eval.py to record scores for threshold tuning. Not part of the JSON body.
    response.headers["X-Top-Score"] = f"{result.top_score:.4f}"

    return AskResponse(
        question=payload.question,
        answered=result.answered,
        answer=result.answer,
        citations=result.citations,
    )