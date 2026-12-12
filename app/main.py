### `app/main.py`
# **Job:** Creates the web app, connects the routes, sets the error formats, and starts the server. It contains no business logic.
# **Example:** A request with a missing `question` gets HTTP 422 with `{"error": "question is required"}`, not FastAPI's default format.


"""Creates the FastAPI app, connects routes and error handlers, and starts the server."""
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.errors import ServiceError
from app.routes import ask, health
from app.startup import build_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pipeline = build_pipeline(get_settings())
    logger.info("Service ready")
    yield


app = FastAPI(title="Company Policy Q&A Assistant", lifespan=lifespan)
app.include_router(health.router)
app.include_router(ask.router)

@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Hello from Company Policy Q&A Assistant"}

@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"error": _validation_message(exc)})


@app.exception_handler(ServiceError)
async def service_error_handler(_request: Request, exc: ServiceError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": str(exc.detail)})


@app.exception_handler(Exception)
async def unexpected_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unexpected error")
    return JSONResponse(status_code=500, content={"error": "internal server error"})


def _validation_message(exc: RequestValidationError) -> str:
    first = exc.errors()[0]
    field_name = str(first["loc"][-1]) if first["loc"] else "body"
    if first["type"] == "missing":
        return f"{field_name} is required"
    return first["msg"].removeprefix("Value error, ")


def run() -> None:
    settings = get_settings()
    uvicorn.run(app, host="0.0.0.0", port=settings.port)


if __name__ == "__main__":
    run()
