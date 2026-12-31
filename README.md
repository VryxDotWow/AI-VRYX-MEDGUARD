# MedGuardAI V2 — Streamlit

MedGuardAI V2 is a Vryx medicine-information research prototype. The Streamlit dashboard is the primary web entry point; the existing Flutter client is retained separately.

## GitHub / Streamlit deployment

1. Push this repository to GitHub.
2. In Streamlit Community Cloud, create an app from this repository.
3. Set the main file path to `streamlit_app.py`.
4. Add the following values under **Advanced settings → Secrets** (only the values actually used by your environment):

```toml
DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE"
FASTROUTER_API_KEY = "YOUR_API_KEY"
FASTROUTER_BASE_URL = "https://api.fastrouter.ai/api/v1"
FASTROUTER_MODEL = "YOUR_MODEL_NAME"
OPENFDA_API_KEY = ""
PUBMED_API_KEY = ""
```

Never commit real credentials, `.env` files, database dumps, patient records, or uploaded prescriptions. `.env.example` contains placeholders only.

`requirements.txt` installs the Python dependencies. `packages.txt` installs the Tesseract OCR system executable required by `pytesseract` on Streamlit Cloud.

## Local Windows run

```powershell
cd server
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your private database/API settings.
cd ..
START_MEDGUARD.bat
```

## Project notes

- The uploaded latest standalone Streamlit dashboard is installed at `server/app/main.py`.
- The root `streamlit_app.py` configures the import path and maps Streamlit Secrets to environment variables before loading the dashboard.
- The existing backend, OCR route, medical evidence integrations, logo, Flutter client and documentation are retained from the full Tesseract project.
- The Tesseract engine itself is installed by the deployment platform using `packages.txt`; it is not bundled as a binary in the source ZIP.

## Medical safety

This software is an informational research prototype, not a diagnosis tool, clinically validated medical device, or validated drug-interaction checker. Evidence may be incomplete, unavailable, or outdated. Do not start, stop, or change prescribed medicines based on its output. Confirm medicine identity and strength and consult a qualified pharmacist or clinician. Seek urgent medical care for severe or rapidly worsening symptoms.

---

## Original project documentation

# MedGuardAI V2 — Streamlit standalone starter

## Approved technology
- Streamlit dashboard (local standalone)
- PostgreSQL knowledge database
- FastRouter AI API
- Free web search through the `ddgs` package (best-effort; availability/rate limits depend on the search provider)
- GitHub for source control

## Run on Windows 11
1. Install Python 3.11+ and PostgreSQL.
2. Create a database and user, for example `medguard_db` and `medguard_user`.
3. Open PowerShell in `AI_MedGuard_V2/server`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Edit `.env` and set `DATABASE_URL`, `FASTROUTER_API_KEY`, and `FASTROUTER_MODEL`.
5. Start the dashboard:

```powershell
streamlit run app/main.py
```

The app opens at `http://localhost:8501` and is intended for localhost access only. PostgreSQL must run on this computer. Public web search and FastRouter use the computer’s Wi-Fi/internet connection. Keep `.env` private and never commit API keys to GitHub.

## Database-first behavior
A normalized, order-independent medicine combination is looked up in PostgreSQL first. A matching stored record is reused without web search. On a cache miss, the app retrieves available FDA label evidence, attempts free web search, asks FastRouter to synthesize the retrieved material when configured, and stores the result with `needs_clinical_review` status. A user can force fresh research.

## Important current limitations
- This is an early technical prototype, not a clinically validated medical device or drug-interaction checker.
- Uploaded files are accepted by the interface but automatic OCR / prescription extraction is not implemented yet; medicine names must currently be entered manually.
- The database stores evidence and prior analyses, not a professionally validated interaction knowledge base. A cache hit is not a guarantee of safety or freshness.
- The DDGS free-search adapter is best-effort and can be rate-limited or unavailable.
- Patient-specific dosage assessment, validated interaction datasets, user accounts, privacy controls, audit trail, and clinical review are not yet implemented.


## Module 2 — mixed medicine input
The New Analysis screen accepts multiple PDF/JPG/PNG uploads and manually typed medicine names at the same time. Text extracted from PDFs is shown for review. Image OCR requires both the Python `pytesseract` package and the locally installed Tesseract OCR engine. The setup batch attempts to install the engine through Windows Package Manager (`winget`). If `winget` is unavailable, install Tesseract manually from the UB Mannheim Windows installer page and rerun setup. Users must review and confirm names/strengths in the extracted-medicine field before analysis; extracted text is not silently treated as a verified medicine identity. Manual entries and confirmed extracted entries are merged and deduplicated before the existing database-first analysis workflow. Scanned-PDF OCR is not yet included.


## Windows batch launchers
- `SETUP_MEDGUARD.bat` — installs the Windows Tesseract OCR engine through `winget` if missing, creates `server\\.venv`, installs Python requirements (including `pytesseract`), and copies `.env.example` to `.env` if needed.
- `START_MEDGUARD.bat` — starts Streamlit bound to `127.0.0.1` only (`http://localhost:8501`).
- `CHECK_MEDGUARD.bat` — runs package and PostgreSQL connectivity checks.

Run `SETUP_MEDGUARD.bat` once, edit `server\\.env`, start the local PostgreSQL service, then run `START_MEDGUARD.bat`. The batch files do not create a PostgreSQL role or database; create those locally using pgAdmin or psql first. Do not share `server\\.env` or commit it to GitHub.
