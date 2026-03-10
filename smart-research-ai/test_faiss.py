import os
from services.embedding_service import search_similar

def test_faiss():
    print("Testing FAISS index loads...")
    index_folder = r"C:\Users\sujit\Documents\march4\smart-research-ai\faiss_indices"
    try:
        chunks = search_similar("gravity", 1, index_folder)
        print("Success! Found chunks:", len(chunks))
    except Exception as e:
        print("FAISS Crash:", e)

if __name__ == '__main__':
    test_faiss()
