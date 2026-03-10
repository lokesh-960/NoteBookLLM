# Smart Research AI (NoteBookLLM)

Smart Research AI is an intelligent research assistant application built using Flask. It allows users to upload documents and leverage powerful AI models (via Groq and Gemini APIs) to chat with documents, study smarter, and generate various types of media and educational content. 

## Features

- **Document Processing**: Upload PDF, DOCX, or TXT formats and process them into smaller chunks.
- **AI Chat with Documents**: Search specific portions of a document using FAISS and interact with its contents using an AI assistant.
- **Generate Summaries**: Instantly summarize uploaded documents (executive summary, short, etc.).
- **Quizzes and Flashcards**: Test your knowledge by generating interactive quizzes and flashcards based on document content.
- **Analytics**: Track your performance to detect weak areas in quizzes.
- **Reports**: Generate various types of reports, including Study Guides, Literature Reviews, and Research Briefs.
- **Note Taking & Mindmaps**: Manage categorized notes and generate visual mindmaps from documents.
- **Media Generation**: Dynamically convert documents into educational Video scripts / MP4 files, or Podcast scripts / MP3 files using AI tools like Veo 3 and MoviePy.

## Getting Started

### Prerequisites

- Python 3.8+
- [Groq API Key](https://console.groq.com/)
- [Gemini API Key](https://ai.google.dev/) (For advanced video generation using Veo 3)
- Required Python Packages (Listed in `requirements.txt`)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/lokesh-960/NoteBookLLM.git
   cd NoteBookLLM/smart-research-ai
   ```

2. Activate or create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the `smart-research-ai` directory with your API keys:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

### Running the Application

1. From the `smart-research-ai` directory, run the Flask app:
   ```bash
   python app.py
   ```
2. Open your web browser and go to `http://localhost:5000`.

## Architecture

- **Backend Context:** Flask server handles HTTP requests and API endpoints. 
- **Database:** SQLite handles relational data for documents, chats, notes, and analytics (`models.py`).
- **Vector Search:** FAISS index for high-speed similarity search within processed text.

## Included directories (`smart-research-ai`)

- `templates/` - HTML files to render pages (dashboard, chat, analytics, etc)
- `static/` - Custom CSS/JS and assets
- `services/` - Modules for document processing, embedding, AI calls, media generation (video/podcast).
- `generated_media/` - Holds user-generated video and audio content locally on runtime.
- `uploads/` - Default directory for uploaded documents before chunking.
- `tests/` - Containing various Pytest test cases to test specific app components (`test_audio.py`, `test_chat.py`, `test_faiss.py` etc.).

## Contribution

Feel free to open issues or submit pull requests.
