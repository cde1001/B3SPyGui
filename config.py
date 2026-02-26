import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "b3s_isms.db"
UPLOAD_DIR = BASE_DIR / "uploads"

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
STORAGE_SECRET = os.getenv("STORAGE_SECRET", "b3s-isms-storage-secret")
DB_URL = f"sqlite+aiosqlite:///{DB_PATH}"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)
