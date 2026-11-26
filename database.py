
import os
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client

# Locate the parent project's .env file
BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

# Load Supabase credentials from the environment without forcing a client to initialize.
load_dotenv(ENV_FILE)

SUPABASE_URL = (os.getenv("SUPABASE_URL") or "").strip()
SUPABASE_SECRET_KEY = (os.getenv("SUPABASE_SECRET_KEY") or "").strip()

supabase: Client | None = None
if SUPABASE_URL and SUPABASE_SECRET_KEY and SUPABASE_URL.startswith("https://"):
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)
    except Exception:
        supabase = None
