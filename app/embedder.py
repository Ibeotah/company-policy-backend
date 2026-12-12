### `app/embedder.py`
# **Job:** Turns text into vectors, which are lists of numbers that describe meaning. It uses a local model, so no key is needed.
# **Example:** "hotel limit" and "accommodation cap" get vectors that point in similar directions.


"""Turns text into vectors using a local sentence-transformers model."""
from sentence_transformers import SentenceTransformer


class Embedder:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model: SentenceTransformer | None = None

    def _load(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        return self._model

    @property
    def dimension(self) -> int:
        return self._load().get_embedding_dimension()

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = self._load().encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [vector.tolist() for vector in vectors]