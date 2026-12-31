# MedGuardAI V2 Deployment Guide

## Streamlit Community Cloud
- Repository: `AI-MEDGUARD-V2`
- Main file: `streamlit_app.py`
- Python dependencies: root `requirements.txt`
- Linux system dependency: root `packages.txt` (`tesseract-ocr`)
- Secrets: configure `DATABASE_URL`, `FASTROUTER_API_KEY`, `FASTROUTER_BASE_URL`, `FASTROUTER_MODEL`, and optional evidence API keys in Streamlit Secrets.

## Security
- Do not commit `.env`, `.streamlit/secrets.toml`, credentials, patient records, prescriptions, or local database files.
- Use a managed PostgreSQL instance with network access allowed from the deployment environment.
- Restrict access to the Streamlit app and database to authorized users.

## Important
- Tesseract OCR is installed by the platform from `packages.txt`; it is not included as a binary in this repository.
- Verify OCR, database connectivity, and external research integrations after deployment.
- The application is informational and not a clinically validated medical device.
