"""Streamlit Cloud entry point with visible startup diagnostics for MedGuardAI V2."""
import importlib
import os
import sys
import traceback
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
SERVER_DIR = ROOT / "server"
sys.path.insert(0, str(SERVER_DIR))

# Load only non-empty app secrets. No database is required by this inquiry-only app.
for key in (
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

# Give the browser visible content immediately, then load the full dashboard.
st.set_page_config(page_title="MedGuardAI V2", page_icon="💊", layout="wide")
try:
    importlib.import_module("app.main")
except Exception as exc:
    st.error("MedGuardAI V2 dashboard startup failed.")
    st.markdown("### Exact startup error")
    st.code("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    st.info(
        "This diagnostic is shown instead of a blank page. "
        "Do not share API keys or other secrets when reporting the error."
    )
    st.stop()
