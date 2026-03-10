import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

def test_hard_crash():
    print("1. Loading Model...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    print("2. Encoding Text...")
    embeddings = model.encode(["What is gravity?", "Gravity is a force."], show_progress_bar=False)
    print("Embeddings Shape:", embeddings.shape)
    
    print("3. Building FAISS index...")
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(np.array(embeddings).astype('float32'))
    print("FAISS Index Total:", index.ntotal)
    
    print("4. Searching FAISS...")
    query_emb = model.encode(["Tell me about forces."]).astype('float32')
    D, I = index.search(query_emb, 1)
    print("Search Result:", I)
    
    print("SUCCESS! No SegFaults.")

if __name__ == '__main__':
    test_hard_crash()
