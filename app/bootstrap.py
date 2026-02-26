import sys
from pathlib import Path

# Ensure repo root is on sys.path so "app" package imports work everywhere (local + Streamlit Cloud)
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Now run the actual app
from app.Home import *  # noqa