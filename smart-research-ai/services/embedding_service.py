import os
import numpy as np
import pickle
import threading

# Global cache for the embedding model (lazy load)
_model = None
_model_lock = threading.Lock()

def get_embedding_model():
    """Lazy-load the sentence transformer model safely across threads."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                try:
                    from sentence_transformers import SentenceTransformer
                    _model = SentenceTransformer('all-MiniLM-L6-v2')
                except Exception as e:
                    print(f"Warning: Could not load embedding model: {e}")
                    _model = None
    return _model

def generate_embeddings(texts: list) -> np.ndarray:
    """Generate embeddings for a list of texts using string conversions safely."""
    model = get_embedding_model()
    if model is None:
        # Return random embeddings as fallback (for demo)
        return np.random.rand(len(texts), 384).astype('float32')
        
    with _model_lock:
        embeddings = model.encode(texts, show_progress_bar=False)
        
    return np.array(embeddings).astype('float32')


def create_faiss_index(embeddings: np.ndarray):
    """Create a FAISS index from embeddings."""
    import faiss
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings)
    return index


def save_index(index, chunks: list, doc_id: int, index_folder: str):
    """Save FAISS index and chunks to disk."""
    os.makedirs(index_folder, exist_ok=True)
    import faiss
    index_path = os.path.join(index_folder, f'doc_{doc_id}.index')
    chunks_path = os.path.join(index_folder, f'doc_{doc_id}_chunks.pkl')
    faiss.write_index(index, index_path)
    with open(chunks_path, 'wb') as f:
        pickle.dump(chunks, f)


def load_index(doc_id: int, index_folder: str):
    """Load FAISS index and chunks from disk."""
    import faiss
    index_path = os.path.join(index_folder, f'doc_{doc_id}.index')
    chunks_path = os.path.join(index_folder, f'doc_{doc_id}_chunks.pkl')
    if not os.path.exists(index_path) or not os.path.exists(chunks_path):
        return None, None
    index = faiss.read_index(index_path)
    with open(chunks_path, 'rb') as f:
        chunks = pickle.load(f)
    return index, chunks


def search_similar(query: str, doc_id: int, index_folder: str, top_k: int = 5) -> list:
    """Search for the most similar chunks to a query."""
    index, chunks = load_index(doc_id, index_folder)
    if index is None or chunks is None:
        return []

    query_embedding = generate_embeddings([query])
    distances, indices = index.search(query_embedding, min(top_k, len(chunks)))

    results = []
    for i, idx in enumerate(indices[0]):
        if idx < len(chunks) and idx >= 0:
            results.append({
                'chunk': chunks[idx],
                'score': float(distances[0][i]),
                'chunk_index': int(idx)
            })
    return results


def build_document_index(chunks: list, doc_id: int, index_folder: str):
    """Full pipeline: embed chunks → create index → save."""
    if not chunks:
        return
    embeddings = generate_embeddings(chunks)
    index = create_faiss_index(embeddings)
    save_index(index, chunks, doc_id, index_folder)
