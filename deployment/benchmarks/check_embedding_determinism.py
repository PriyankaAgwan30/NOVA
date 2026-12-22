import numpy as np

from app.services.rag.embedding_service import EmbeddingService

embedding = EmbeddingService()

text = [
    "The verified firmware compatibility reference code is NOVA-316.",
    "This code identifies the approved firmware record.",
]

first = np.array(embedding.embed_texts(text))
second = np.array(embedding.embed_texts(text))

difference = np.abs(first - second)

print("Shape:", first.shape)
print("Maximum difference:", difference.max())
print("Mean difference:", difference.mean())
print("Exactly equal:", np.array_equal(first, second))
print("Numerically close:", np.allclose(first, second, atol=1e-6))