### `app/errors.py`
# **Job:** Defines the error types. Each HTTP error carries its status code and short message.
# **Example:** `VerificationError` becomes HTTP 500 with the message "could not produce a verifiable answer".


"""Error types. Each HTTP-facing error carries its status code and short message."""


class ServiceError(Exception):
    status_code = 500
    message = "internal server error"

    def __init__(self, message: str | None = None):
        self.message = message or self.message
        super().__init__(self.message)


class ProviderError(ServiceError):
    message = "model provider is unavailable"


class VerificationError(ServiceError):
    message = "could not produce a verifiable answer"


class ModelOutputError(Exception):
    """Internal. The model reply was not valid JSON in the required shape. Retried, never sent to clients."""


class IndexingError(Exception):
    """Indexing could not finish. Startup stops with this message."""
