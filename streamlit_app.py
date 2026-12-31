"""Streamlit Community Cloud entry point for MedGuardAI V2."""
import importlib
import os
import sys
import traceback
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
SERVER_DIR = ROOT / "server"
sys.path.insert(0, str(SERVER_DIR))

# Map Streamlit Cloud Secrets into the environment before app.settings loads.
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

# Import the dashboard explicitly and show a visible diagnostic if startup fails.
# This prevents an import-time exception from leaving only a blank app canvas.
try:
    importlib.import_module("app.main")
except Exception as exc:
    st.set_page_config(
        page_title="MedGuardAI V2 — Startup diagnostic",
        page_icon="💊",
        layout="wide",
    )
    st.error("MedGuardAI V2 could not load its dashboard.")
    st.markdown("**Startup failure details**")
    st.code("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    st.info(
        "This diagnostic is temporary. Share the error details with the project maintainer; "
        "do not paste API keys or other secrets."
    )
    st.stop()
