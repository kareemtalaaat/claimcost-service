"""Streamlit entry point for the ClaimCost demo. Streamlit runs this file from the repository root, which is what makes the src package importable; the app itself lives in src/app.py. streamlit run streamlit_app.py"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.app import main

main()
