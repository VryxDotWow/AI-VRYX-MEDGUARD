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

st.set_page_config(page_title="MedGuardAI V2", page_icon="💊", layout="wide", initial_sidebar_state="expanded")
startup = st.empty()
startup.info("MedGuardAI V2 is starting. Loading the medicine safety dashboard…")

# Load only non-empty app secrets. No database is required for startup.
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

try:
    if "app.main" in sys.modules:
        importlib.reload(sys.modules["app.main"])
    else:
        importlib.import_module("app.main")
    startup.empty()
except Exception as exc:
    startup.error("MedGuardAI V2 dashboard startup failed.")
    st.markdown("### Exact startup error")
    st.code("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    st.info("Share this error text without any API keys or other secrets.")
    st.stop()
