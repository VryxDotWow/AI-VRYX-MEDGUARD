"""Inquiry-only multi-medicine research workflow; no database or persistent history."""
import asyncio, hashlib, json, re
from app.integrations.fastrouter import chat_completion, FastRouterNotConfigured
from app.integrations.web_search import search_web
from app.integrations.medical_sources import rxnorm_search, openfda_label_search, pubmed_search

class MedicineInput:
    def __init__(self, name, strength="", schedule=""):
        self.name=name.strip(); self.strength=strength.strip(); self.schedule=schedule.strip()

def normalize_medicines(medicines):
    vals = sorted({" ".join((m.name + " " + m.strength).lower().split()) for m in medicines if m.name.strip()})
    key = "||".join(vals)
    return vals, hashlib.sha256(key.encode()).hexdigest(), key

def _parse_ai_json(content):
    """Parse a JSON object from common OpenAI-compatible model response formats."""
    text = (content or "").strip()
    text = re.sub(r"^\`\`\`(?:json)?\s*|\s*\`\`\`$", "", text, flags=re.I)
    try:
        value=json.loads(text)
        return value if isinstance(value, dict) else {"summary": text}
    except Exception:
        match=re.search(r"\{.*\}", text, flags=re.S)
        if match:
            try:
                value=json.loads(match.group(0))
                if isinstance(value, dict): return value
            except Exception:
                pass
    return {"summary": text or "The AI provider returned an empty response.", "evidence_gaps":["The AI response was not valid structured JSON. Review the source evidence below."]}

def _as_text(value):
    if value is None:
        return ""
    if isinstance(value, list):
        return "\\n".join(str(x) for x in value if x)
    return str(value)

async def _resolve_medicine_with_llm(name):
    """Ask the configured LLM for likely brand/generic identity candidates; never treat them as verified."""
    prompt="""Identify possible generic active ingredient names for the medicine supplied.
Return JSON only: {"entered_name":"...","generic_candidates":["..."],"brand_identity_confidence":"high|medium|low","notes":"..."}.
Do not guess a strength. If the brand is ambiguous, return an empty candidate list and explain why.
This is a search-expansion hint only, not verified medical evidence."""
    try:
        response=await chat_completion([
            {"role":"system","content":prompt},
            {"role":"user","content":f"Medicine name: {name}"}
        ])
        raw=response.get("choices",[{}])[0].get("message",{}).get("content","")
        parsed=_parse_ai_json(raw)
        candidates=parsed.get("generic_candidates",[])
        if not isinstance(candidates,list):
            candidates=[]
        candidates=[str(x).strip() for x in candidates if str(x).strip()][:4]
        return {"entered_name":name,"generic_candidates":candidates,
                "confidence":parsed.get("brand_identity_confidence","low"),
                "notes":parsed.get("notes",""),"verified":False}
    except Exception as exc:
        return {"entered_name":name,"generic_candidates":[],"confidence":"low",
                "notes":f"LLM identity lookup unavailable: {type(exc).__name__}: {str(exc)[:180]}",
                "verified":False}

def _profiles_from_official_labels(medicine_names, evidence):
    """Build conservative fallback profiles directly from retrieved FDA label fields."""
    profiles=[]
    for name in medicine_names:
        label_data=[]
        for item in evidence:
            if item.get("medicine")==name and item.get("source")=="openFDA official drug label":
                payload=item.get("data") or {}
                label_data.extend(payload.get("results",[]) if isinstance(payload,dict) else [])
        fields={
            "active_ingredients":("active_ingredient", "Active ingredient not found in the official labels checked."),
            "uses":("indications_and_usage", "Approved uses not found in the official labels checked."),
            "common_side_effects":("adverse_reactions", "Common side effects not found in the official labels checked."),
            "serious_side_effects":("warnings_and_cautions", "Serious side-effect warnings not found in the official labels checked."),
            "precautions":("contraindications", "Contraindications not found in the official labels checked."),
        }
        profile={"medicine":name,"source_urls":["https://open.fda.gov/apis/drug/label/"]}
        for out_key,(field,missing) in fields.items():
            chunks=[]
            for label in label_data:
                value=_as_text(label.get(field))
                if value and value not in chunks:
                    chunks.append(value)
            profile[out_key]="\\n\\n".join(chunks[:3]) if chunks else missing
        profiles.append(profile)
    return profiles

def extract_text_from_uploads(uploaded_files):
    """Extract readable text from uploaded PDFs/images for user review."""
    combined=[]; notes=[]
    for uploaded in uploaded_files or []:
        filename=getattr(uploaded, "name", "uploaded_file")
        data=uploaded.getvalue() if hasattr(uploaded, "getvalue") else uploaded.read()
        suffix=filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        try:
            if suffix == "pdf":
                from pypdf import PdfReader
                import io
                reader=PdfReader(io.BytesIO(data))
                text="\n".join(page.extract_text() or "" for page in reader.pages).strip()
                if text: combined.append(f"--- {filename} ---\n{text}")
                else: notes.append(f"{filename}: no selectable text found. Scanned PDF OCR is not enabled in this build.")
            elif suffix in {"png","jpg","jpeg"}:
                from PIL import Image
                import io
                image=Image.open(io.BytesIO(data)).convert("RGB")
                try:
                    import pytesseract
                    text=pytesseract.image_to_string(image).strip()
                    if text: combined.append(f"--- {filename} ---\n{text}")
                    else: notes.append(f"{filename}: OCR did not detect readable text.")
                except ImportError:
                    notes.append(f"{filename}: image OCR requires pytesseract and Tesseract.")
                except Exception as exc:
                    notes.append(f"{filename}: OCR unavailable ({type(exc).__name__}). Check Tesseract installation.")
            else:
                notes.append(f"{filename}: unsupported file type.")
        except Exception as exc:
            notes.append(f"{filename}: extraction failed ({type(exc).__name__}: {str(exc)[:120]}).")
    return "\n\n".join(combined), notes

async def analyze_combination(medicine_names, symptoms="", force_refresh=False):
    meds=[MedicineInput(n) for n in medicine_names if n.strip()]
    if not meds: raise ValueError("Enter at least one medicine.")
    vals, digest, key=normalize_medicines(meds)
    evidence=[]; search_used=False
    # First use the LLM to expand brand names into candidate generic ingredients.
    # Candidates are search terms only and are not presented as verified facts.
    identity_hints=await asyncio.gather(*(_resolve_medicine_with_llm(n) for n in vals))
    search_terms={}
    for name,hint in zip(vals,identity_hints):
        terms=[name]+hint.get("generic_candidates",[])
        search_terms[name]=list(dict.fromkeys(terms))
        evidence.append({"medicine":name,"source":"LLM medicine identity search hints",
                         "data":hint,"verified":False})

    async def get_sources(name, terms):
        gathered=[]
        for term in terms:
            async def safe_call(label, fn):
                try:
                    return {"medicine":name,"search_term":term,"source":label,"data":await fn(term)}
                except Exception as exc:
                    return {"medicine":name,"search_term":term,"source":label,
                            "error":f"{type(exc).__name__}: {str(exc)[:220]}"}
            gathered.extend(await asyncio.gather(
                safe_call("openFDA official drug label",openfda_label_search),
                safe_call("NIH RxNorm active ingredient and drug identity",rxnorm_search),
                safe_call("PubMed biomedical literature",pubmed_search),
            ))
        return gathered

    source_groups=await asyncio.gather(*(get_sources(n,search_terms[n]) for n in vals))
    for group in source_groups: evidence.extend(group)

    combined_query=" ".join(["drug-drug interaction","combined adverse effects","coadministration safety"]+vals)
    try:
        web=await search_web(combined_query)
    except Exception as exc:
        web={"status":"error","message":f"{type(exc).__name__}: {str(exc)[:220]}","results":[]}
    search_used=web.get("status")=="ok"
    evidence.append({"source":"Free web search","query":combined_query,**web})

    system_prompt="""You are MedGuardAI V2, an evidence synthesis assistant. Analyse each medicine separately and the combination.
Use retrieved official labels, RxNorm and PubMed evidence first. LLM identity search hints are unverified and must never be treated as evidence. Use medical knowledge only to explain retrieved facts; clearly label any general background not confirmed by the supplied sources. Never invent a source, dose, or interaction.
For EACH medicine return:
- medicine: exact user-entered name
- active_ingredients: list of generic active ingredient names and strengths only when supported by official label/RxNorm evidence; otherwise say 'Not confirmed in sources checked'
- uses: supported approved uses
- common_side_effects: documented common effects
- serious_side_effects: serious adverse reactions and warning signs
- precautions: contraindications, interactions, pregnancy/lactation or other warnings only if supported
- source_urls: URLs of sources supporting the profile
If an entered brand name has a plausible generic candidate, match it against retrieved RxNorm, FDA or PubMed records and explain the match. Do not report the identity as confirmed unless a retrieved source supports it. Then assess the medicines TOGETHER as a pair or combination. Return combined_side_effects (specific adverse effects that may occur or increase when these medicines are used together), interaction_severity (e.g. none identified in checked sources, minor, moderate, major, or unable to determine), interaction_mechanism (only if supported), possible_combination_concerns, evidence_gaps, urgent_care_guidance, and sources (title,publisher,url,what_it_supports). Explicitly distinguish known interaction evidence from theoretical or unverified concerns. If fewer than two medicines are supplied, state that a combination assessment requires at least two medicines. If evidence is insufficient, say so plainly; do not infer that the combination is safe.
If the supplied sources do not contain label details, clearly say 'Not found in sources checked'. Do not state that a medicine is safe just because no interaction was found.
Return ONE valid JSON object with keys: summary, medicine_profiles, combined_side_effects, interaction_severity, interaction_mechanism, possible_combination_concerns, evidence_gaps, urgent_care_guidance, sources. No markdown fences."""
    try:
        ai=await chat_completion([
            {"role":"system","content":system_prompt},
            {"role":"user","content":json.dumps({"medicines":vals,"identity_search_hints":identity_hints,"user_reported_symptoms":symptoms,"retrieved_evidence":evidence},ensure_ascii=False)}
        ])
        raw=ai.get("choices",[{}])[0].get("message",{}).get("content","")
        findings=_parse_ai_json(raw)
        if not findings.get("medicine_profiles"):
            findings.setdefault("evidence_gaps",[])
            findings["evidence_gaps"].append("The AI did not return individual medicine profiles. Official label fields are displayed where available.")
    except FastRouterNotConfigured as exc:
        findings={"status":"ai_not_configured","message":str(exc),"summary":"AI synthesis is unavailable because the free-tier AI connection is not configured. The official label information below is shown directly from retrieved sources.","medicine_profiles":[]}
    except Exception as exc:
        findings={"status":"ai_unavailable","message":str(exc)[:300],"summary":"AI synthesis could not be completed. The official label information below is shown directly from retrieved sources.","medicine_profiles":[]}
    source_profiles=_profiles_from_official_labels(vals,evidence)
    ai_profiles=findings.get("medicine_profiles",[])
    if not isinstance(ai_profiles,list):
        ai_profiles=[]
    merged=[]
    for source_profile in source_profiles:
        ai_profile=next((p for p in ai_profiles if isinstance(p,dict) and str(p.get("medicine","")).lower()==source_profile["medicine"].lower()),{})
        merged_profile=dict(source_profile)
        for field in ("active_ingredients","uses","common_side_effects","serious_side_effects","precautions","source_urls"):
            value=ai_profile.get(field) if isinstance(ai_profile,dict) else None
            missing_text=isinstance(value,str) and ("not found in sources checked" in value.lower() or "not confirmed in sources checked" in value.lower())
            if value and not missing_text:
                merged_profile[field]=value
        merged.append(merged_profile)
    findings["medicine_profiles"]=merged
    return {"status":"new_analysis","database_used":False,"web_search_used":search_used,"medicines":vals,"findings":findings,"evidence":evidence,
            "evidence_status":"needs_clinical_review",
            "note":"This is informational, not a diagnosis or a clinically validated interaction checker. Confirm medicine ingredients and advice with a pharmacist or clinician."}
