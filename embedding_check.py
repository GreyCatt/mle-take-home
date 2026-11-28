from sentence_transformers import SentenceTransformer

model = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    device="cpu",
)

descriptions = [
    "Manufactures plastic packaging for food products",
    "Pengilangan bungkusan plastik untuk produk makanan",
    "Operates a dental clinic",
]

vectors = model.encode(
    descriptions,
    normalize_embeddings=True,
)

print("Vector shape:", vectors.shape)

similarities = vectors @ vectors.T
print("Similarity scores:")
print(similarities)