import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'local-development-key-change-me')
    LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'groq').lower()
    GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
    GROQ_MODEL = os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')
    OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.1:8b')
    OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
    A2A_SPECIALIST_URL = os.getenv('A2A_SPECIALIST_URL', 'http://127.0.0.1:8001')
    N8N_INTAKE_WEBHOOK = os.getenv('N8N_INTAKE_WEBHOOK', '')
    N8N_APPROVAL_WEBHOOK = os.getenv('N8N_APPROVAL_WEBHOOK', '')
    N8N_SHARED_SECRET = os.getenv('N8N_SHARED_SECRET', '')
    APP_BASE_URL = os.getenv('APP_BASE_URL', 'http://127.0.0.1:5000')
    SMTP_HOST = os.getenv('SMTP_HOST', '')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USERNAME = os.getenv('SMTP_USERNAME', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    IMAP_HOST = os.getenv('IMAP_HOST', '')
    IMAP_PORT = int(os.getenv('IMAP_PORT', '993'))
    TEST_INBOX = os.getenv('TEST_INBOX', '')
