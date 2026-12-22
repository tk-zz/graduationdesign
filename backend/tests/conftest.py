import os
import sys
from pathlib import Path

os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///./data/test_tide.db"

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
