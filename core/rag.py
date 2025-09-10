import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

# Embedding model
embedder = SentenceTransformer("all-MiniLM-L6-v2")

dimension = 384
index = faiss.IndexFlatL2(dimension)

knowledge_base = [
    "Our refund policy allows returns within 30 days.",
    "You can track your order using the tracking ID sent via email.",
    "Refunds are processed within 3 business days after approval."
]

kb_embeddings = embedder.encode(knowledge_base)
index.add(np.array(kb_embeddings))


def rag_answer(question: str):
    q_emb = embedder.encode([question])

    distances, indices = index.search(np.array(q_emb), k=1)
    best_doc = knowledge_base[indices[0][0]]
    best_score = distances[0][0]

    if best_score > 1.0:
        return None
    return best_doc
