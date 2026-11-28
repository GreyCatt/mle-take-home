from embeddings import Embedder

embedder = Embedder()

vector = embedder.embed("Produces bread and pastries")

print("Vector shape:", vector.shape)
print("Missing description:", embedder.embed(None))
print("Blank description:", embedder.embed("   "))