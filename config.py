import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STORAGE_DIR = os.path.join(BASE_DIR, "storage", "encrypted")
DB_PATH = os.path.join(BASE_DIR, "storage", "metadata.db")

USER_KEYS_DIR = os.path.join(BASE_DIR, "users", "keys")
PUBLIC_KEYS_DIR = os.path.join(USER_KEYS_DIR, "public")
PRIVATE_KEYS_DIR = os.path.join(USER_KEYS_DIR, "private")

SECRET_KEY = "quantum-safe-nas-secret"

os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(PUBLIC_KEYS_DIR, exist_ok=True)
os.makedirs(PRIVATE_KEYS_DIR, exist_ok=True)
