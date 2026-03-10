import os
from app import app, db
from models import Document, ChatMessage
from services.rag_service import search_similar
from services.ai_service import chat_with_document

def debug_chat_crash():
    with app.app_context():
        doc_id = 1
        query = 'What is this document about?'
        
        print("1. Fetching doc...")
        doc = Document.query.get(doc_id)
        if not doc:
            print("Doc not found")
            return
            
        print("2. Searching FAISS...")
        context_chunks = search_similar(query, doc_id, app.config['FAISS_INDEX_FOLDER'], top_k=5)
        print(f"Found {len(context_chunks)} chunks.")
        
        print("3. Calling Groq RAG...")
        api_key = app.config['GROQ_API_KEY']
        result = chat_with_document(query, context_chunks, api_key, 'normal')
        
        print("4. Saving to DB...")
        assistant_msg = ChatMessage(
            document_id=doc_id,
            role='assistant',
            content=result['response'],
            citations=result['citations']
        )
        db.session.add(assistant_msg)
        db.session.commit()
        
        print("SUCCESS! DB saved.")

if __name__ == '__main__':
    debug_chat_crash()
