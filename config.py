import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
REFUND_THRESHOLD = float(os.environ.get("REFUND_THRESHOLD", "30.0"))
DATA_DIR = os.environ.get("DATA_DIR", "data")
CHROMA_DIR = os.path.join(DATA_DIR, "chroma")
