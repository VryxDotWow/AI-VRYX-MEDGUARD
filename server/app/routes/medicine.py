"""Multi-medicine agent workflow and PostgreSQL knowledge cache."""
import asyncio, hashlib, json
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, select
from sqlalchemy.orm import Mapped, mapped_column
from app.settings import Base, engine, SessionLocal
from app.integrations.fastrouter import chat_completion, FastRouterNotConfigured
from app.integrations.web_search import search_web
from app.integrations.medical_sources import rxnorm_search, openfda_label_search, pubmed_search

class CombinationRecord(Base):
    __tablename__ = "medicine_combinations"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    normalized_key: Mapped[str] = mapped_column(String(1000), unique=True, index=True)
    medicines_json: Mapped[str] = mapped_column(Text)
    findings_json: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[str] = mapped_column(Text)
    evidence_status: Mapped[str] = mapped_column(String(40), default="needs_review")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class MedicineInput:
    def __init__(self, name, strength="", schedule=""):
        self.name=name.strip(); self.strength=strength.strip(); self.schedule=schedule.strip()

def init_database():
    if engine is not None: Base.metadata.create_all(engine)

def normalize_medicines(medicines):
    vals = sorted({" ".join((m.name + " " + m.strength).lower().split()) for m in medicines if m.name.strip()})
    key = "||".join(vals)
    return vals, hashlib.sha256(key.encode()).hexdigest(), key

def _db_lookup(key):
    if SessionLocal is None: return None
    with SessionLocal() as db:
        return db.scalar(select(CombinationRecord).where(CombinationRecord.normalized_key == key))

def _db_save(key, vals, findings, evidence, status="needs_review"):
    if SessionLocal is None: return False
    vals_json=json.dumps(vals, ensure_ascii=False); findings_json=json.dumps(findings, ensure_ascii=False); evidence_json=json.dumps(evidence, ensure_ascii=False)
    with SessionLocal() as db:
        row=db.scalar(select(CombinationRecord).where(CombinationRecord.normalized_key == key))
        if row:
            row.findings_json=findings_json; row.evidence_json=evidence_json; row.evidence_status=status; row.updated_at=datetime.now(timezone.utc)
        else:
            row=CombinationRecord(id=hashlib.sha256(key.encode()).hexdigest(), normalized_key=key, medicines_json=vals_json, findings_json=findings_json, evidence_json=evidence_json, evidence_status=status)
            db.add(row)
        db.commit()
    return True



def extract_text_from_uploads(uploaded_files):
    """Extract readable text from uploaded PDFs/images for user review.

    PDF text extraction uses pypdf. Image OCR uses pytesseract when both the
    Python package and local Tesseract executable are installed. Extracted
    text is never treated as a confirmed medicine list automatically.
    """
    combined=[]
    notes=[]
    for uploaded in uploaded_files or []:
        filename=getattr(uploaded, "name", "uploaded_file")
        data=uploaded.getvalue() if hasattr(uploaded, "getvalue") else uploaded.read()
        suffix=filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        try:
            if suffix == "pdf":
                try:
                    from pypdf import PdfReader
                    import io
                    reader=PdfReader(io.BytesIO(data))
                    pages=[page.extract_text() or "" for page in reader.pages]
                    text="\n".join(pages).strip()
                    if text:
                        combined.append(f"--- {filename} ---\n{text}")
                    else:
                        notes.append(f"{filename}: no selectable text found. Scanned PDF OCR is not enabled in this build.")
                except ImportError:
                    notes.append(f"{filename}: install pypdf to extract PDF text.")
            elif suffix in {"png","jpg","jpeg"}:
                try:
                    from PIL import Image
                    import io
                    image=Image.open(io.BytesIO(data)).convert("RGB")
                    try:
                        import pytesseract
                        text=pytesseract.image_to_string(image).strip()
                        if text:
                            combined.append(f"--- {filename} ---\n{text}")
                        else:
                            notes.append(f"{filename}: OCR did not detect readable text.")
                    except ImportError:
                        notes.append(f"{filename}: image OCR requires the pytesseract package and the local Tesseract OCR application.")
                    except Exception as exc:
                        notes.append(f"{filename}: OCR unavailable ({type(exc).__name__}). Check local Tesseract installation.")
                except Exception as exc:
                    notes.append(f"{filename}: image could not be read ({type(exc).__name__}).")
            else:
                notes.append(f"{filename}: unsupported file type.")
        except Exception as exc:
            notes.append(f"{filename}: extraction failed ({type(exc).__name__}: {str(exc)[:120]}).")
    return "\n\n".join(combined), notes

async def analyze_combination(medicine_names, symptoms="", force_refresh=False):
    meds=[MedicineInput(n) for n in medicine_names if n.strip()]
    if not meds: raise ValueError("Enter at least one medicine.")
    vals, digest, key=normalize_medicines(meds)
    if not force_refresh:
        try:
            cached=await asyncio.to_thread(_db_lookup, key)
            if cached:
                return {"status":"database_match", "database_used":True, "web_search_used":False, "medicines":vals,
                        "findings":json.loads(cached.findings_json), "evidence":json.loads(cached.evidence_json),
                        "evidence_status":cached.evidence_status, "note":"Previously stored evidence retrieved. Check its date and completeness before relying on it."}
        except Exception as exc:
            db_error=str(exc)[:250]
        else: db_error=""
    else: db_error=""

    evidence=[]; search_used=False
    # Retrieve label/identity evidence per medicine; failures are recorded, not silently treated as no risk.
    async def get_label(name):
        try: return {"medicine":name,"source":"openFDA","data":await openfda_label_search(name)}
        except Exception as exc: return {"medicine":name,"source":"openFDA","error":str(exc)[:250]}
    label_results=await asyncio.gather(*(get_label(n) for n in vals))
    evidence.extend(label_results)
    # Search only when cache misses: look for combination-specific interaction evidence.
    query="drug interaction " + " and ".join(vals) + " side effects"
    web=await search_web(query); search_used=web.get("status")=="ok"
    evidence.append({"source":"Free web search", **web})
    try:
        ai=await chat_completion([{"role":"system","content":"You are MedGuardAI's evidence synthesis agent. Do not diagnose, prescribe, infer safety from absence of evidence, or invent interactions. Distinguish established label evidence, uncertain hypotheses, and user-reported symptoms. State when evidence is insufficient. Return concise JSON with keys: summary, individual_medicine_notes, possible_combination_concerns, user_reported_symptoms_context, evidence_gaps, urgent_care_guidance. Do not claim causal attribution."},
            {"role":"user","content":json.dumps({"medicines":vals,"user_reported_symptoms":symptoms,"retrieved_evidence":evidence},ensure_ascii=False)}])
        content=ai.get("choices",[{}])[0].get("message",{}).get("content","")
        findings={"ai_response":content}
    except FastRouterNotConfigured as exc:
        findings={"status":"ai_not_configured","message":str(exc),"summary":"Evidence retrieval completed where available, but no AI synthesis was performed."}
    except Exception as exc:
        findings={"status":"ai_unavailable","message":str(exc)[:300],"summary":"AI synthesis could not be completed. Retrieved source material is shown for review."}
    result={"status":"new_analysis","database_used":False,"web_search_used":search_used,"medicines":vals,"findings":findings,"evidence":evidence,
            "evidence_status":"needs_clinical_review","database_error":db_error if 'db_error' in locals() else "",
            "note":"No validated drug-interaction database is connected. This is not proof that the combination is safe or unsafe."}
    try: await asyncio.to_thread(_db_save,key,vals,findings,evidence,"needs_clinical_review")
    except Exception as exc: result["database_save_error"]=str(exc)[:250]
    return result
