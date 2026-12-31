"""Streamlit Community Cloud entry point for MedGuardAI V2."""
import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
SERVER_DIR = ROOT / "server"
sys.path.insert(0, str(SERVER_DIR))

# Streamlit Cloud Secrets are mapped to the environment before app.settings loads.
for key in (
    "DATABASE_URL",
    "FASTROUTER_API_KEY",
    "FASTROUTER_BASE_URL",
    "FASTROUTER_MODEL",
    "OPENFDA_API_KEY",
    "PUBMED_API_KEY",
):
    try:
        value = st.secrets.get(key)
    except Exception:
        value = None
    if value:
        os.environ[key] = str(value)

# Importing this module starts the existing Streamlit dashboard.
from app import main  # noqa: F401,E402
