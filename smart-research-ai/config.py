import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'smart-research-ai-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{os.path.join(BASE_DIR, "instance", "smart_research.db")}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    FAISS_INDEX_FOLDER = os.path.join(BASE_DIR, 'faiss_indices')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB max upload
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY', '')
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'AIzaSyC8CrG3e_m3X7if186rZqpi8usTixGyKgM')
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}
    CHUNK_SIZE = 512
    CHUNK_OVERLAP = 50
