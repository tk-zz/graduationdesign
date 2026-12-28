import os
import sys
from pathlib import Path

os.environ.setdefault("SCHEDULER_ENABLED", "false")
os.environ.setdefault("REDIS_CACHE_ENABLED", "false")
os.environ.setdefault("EMBEDDING_ENABLED", "false")
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "sqlite:///./data/test_tide.db"
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
