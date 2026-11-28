from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class Embedder:
    def __init__(self, device="cpu"):
        self.model = SentenceTransformer(MODEL_NAME, device=device)

    def embed(self, description):
        if description is None or not description.strip():
            return None

        return self.model.encode(
            description,
            normalize_embeddings=True,
        )