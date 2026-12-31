"""Streamlit standalone dashboard entry point for MedGuardAI V2."""
import asyncio, json, threading, hashlib, time
from pathlib import Path
import streamlit as st
from PIL import Image, ImageOps
from app.settings import settings
from app.routes.medicine import analyze_combination

ROOT=Path(__file__).resolve().parent
LOGO=ROOT/"medguard_logo.png"
SCANNER_GIF=ROOT/"medicine_scanner.gif"
REFRESH_GIF=ROOT/"refresh_arrows.gif"

def run_agent_safely(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    result={}
    def worker():
        try: result["value"]=asyncio.run(coro)
        except Exception as exc: result["error"]=exc
    thread=threading.Thread(target=worker,daemon=True)
    thread.start()
    thread.join()
    if "error" in result: raise result["error"]
    return result.get("value")

# Background research job registry. The dashboard polls it every 30 seconds.
_ANALYSIS_JOBS = {}
_ANALYSIS_JOBS_LOCK = threading.Lock()

def start_analysis_job(names, force_refresh=False):
    import uuid
    job_id = uuid.uuid4().hex
    with _ANALYSIS_JOBS_LOCK:
        _ANALYSIS_JOBS[job_id] = {"status": "running", "result": None, "error": None}
    def worker():
        try:
            result = asyncio.run(analyze_combination(names, force_refresh=force_refresh))
            with _ANALYSIS_JOBS_LOCK:
                _ANALYSIS_JOBS[job_id].update(status="complete", result=result)
        except Exception as exc:
            with _ANALYSIS_JOBS_LOCK:
                _ANALYSIS_JOBS[job_id].update(status="error", error=str(exc))
    threading.Thread(target=worker, daemon=True).start()
    return job_id

@st.fragment(run_every="30s")
def poll_analysis_job():
    job_id = st.session_state.get("active_analysis_job")
    if not job_id:
        return
    with _ANALYSIS_JOBS_LOCK:
        job = dict(_ANALYSIS_JOBS.get(job_id, {}))
    if job.get("status") == "running":
        st.caption("Vryx is researching and validating medical evidence…")
    elif job.get("status") == "complete":
        result = job.get("result") or {}
        result["input_sources"] = st.session_state.get("active_analysis_sources", {})
        st.session_state["last_result"] = result
        st.session_state.pop("active_analysis_job", None)
        st.session_state.pop("active_analysis_sources", None)
        st.success("Research and analysis complete.")
        st.rerun()
    elif job.get("status") == "error":
        st.session_state["last_result"] = {"status": "error", "message": job.get("error", "Analysis failed")}
        st.session_state.pop("active_analysis_job", None)
        st.rerun()

# Page configuration is managed by streamlit_app.py.

st.markdown("""<style>
.stApp{background:#050505;color:#F4D77A}.block-container{padding-top:0;padding-bottom:.15rem;max-width:1500px}
section[data-testid=stSidebar]{background:#080808;border-right:1px solid #A88732}
section[data-testid=stSidebar] *{color:#E9C65C!important}
h1,h2,h3,p,label{color:#E9C65C}
div[data-testid=stMetric],div[data-testid=stFileUploader],div[data-testid=stTextArea],div[data-testid=stTextInput]{background:#121212;border:1px solid #80631E;border-radius:9px;padding:5px}
div[data-testid="stButton"] button,
div[data-testid="stButton"] button *,
.stButton button,
.stButton button span,
.stButton button p,
button[kind="primary"],
button[kind="primary"] *,
button[kind="secondary"],
button[kind="secondary"] *{color:#000!important;-webkit-text-fill-color:#000!important}
div[data-testid="stButton"] button{background:#A9DDF8!important;border:1px solid #83C9F0!important;border-radius:8px;font-weight:800;min-height:32px;padding:3px 10px}
div[data-testid="stButton"] button:hover{background:#DDF4FF!important}
div[data-testid="stButton"] button:disabled{background:#A9D8EE!important;opacity:.72}
.med-card-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:0;margin:0;padding:0;line-height:1}.med-card{background:linear-gradient(145deg,#151515,#090909);border:1px solid #80631E;border-radius:0;padding:3px 5px;min-height:0;height:auto;box-shadow:none;margin:0;line-height:1.05}
.med-card .ico{font-size:14px;line-height:1}.med-card h3{margin:2px 0;color:#F5D76E;font-size:11px;line-height:1.1}.med-card p{margin:1px 0 0;color:#C7B77F;font-size:9px;line-height:1.1}
.hero{background:radial-gradient(circle at 80% 20%,#073b4244,transparent 35%),linear-gradient(120deg,#111,#030303);border:1px solid #A88732;border-radius:9px;padding:4px 8px;margin-bottom:3px}
.hero p{margin:2px 0!important;font-size:11px!important;line-height:1.15!important}
.hero div[style*="font-size:30px"]{font-size:20px!important;line-height:1!important}
.hero div[style*="font-size:16px"]{font-size:12px!important;line-height:1.1!important}
.hero div[style*="font-size:48px"]{font-size:25px!important}
.hero div[style*="font-size:44px"]{font-size:25px!important}
.vryx{font-size:68px;line-height:1}.muted{color:#B7A675;font-size:13px}.stAlert{border-radius:8px}
h1{font-size:1.65rem!important;margin:.15rem 0!important}h2{font-size:1.25rem!important;margin:.25rem 0!important}h3{font-size:1rem!important;margin:.2rem 0!important}
@media(max-width:900px){.med-card-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
/* Uniform, clickable thumbnails. Clicking an image opens the inline Y/N delete choice. */
div[class*="st-key-thumb_"]{position:relative;border:1px solid #80631E;border-radius:10px;overflow:hidden;background:#101010;padding:4px;margin-bottom:8px}
div[class*="st-key-thumb_"] [data-testid="stImage"] img{display:block;width:100%;height:132px;object-fit:cover;border-radius:7px}
div[class*="st-key-thumb_"] div[data-testid="stButton"]{position:absolute;top:4px;left:4px;right:4px;height:132px;z-index:50}
div[class*="st-key-thumb_"] div[data-testid="stButton"] button{width:100%;height:132px;min-height:132px;padding:0;background:transparent!important;color:transparent!important;border:0!important;box-shadow:none!important;opacity:0;cursor:pointer}
</style>""",unsafe_allow_html=True)

with st.sidebar:
    if LOGO.exists(): st.image(str(LOGO),width=145)
    st.markdown("## MedGuardAI")
    st.caption("MEDICINE SAFETY INTELLIGENCE")
    page=st.radio("NAVIGATION",["Dashboard","New Analysis","My Medicines","Combinations","Analysis History","Knowledge DB","Reports","Settings","Help"],label_visibility="collapsed")
    st.markdown("---")
    st.caption("Vryx • Your medical AI companion")

# Inquiry-only mode: no database connection, cache, or persistent analysis history.

if page in ["Dashboard","New Analysis"]:
    col_logo,col_title,col_status=st.columns([.55,5,.7],gap="small")
    with col_logo:
        if LOGO.exists(): st.image(str(LOGO),width=55)
        else: st.markdown("<div style='font-size:28px'>💊</div>",unsafe_allow_html=True)
    with col_title:
        st.markdown("# MedGuard<span style='color:#00B8B8'>AI</span>",unsafe_allow_html=True)
        st.caption("MEDICINE SAFETY INTELLIGENCE • VERSION 2")
    with col_status: st.caption("WI-FI / ONLINE")
    st.markdown("""<div class='hero'><div style='display:flex;gap:22px;align-items:center;flex-wrap:wrap'>
    <div style='font-size:48px'>🤖</div><div style='flex:1;min-width:260px'><div style='font-size:30px;font-weight:900;color:#F5D76E'>Vryx</div>
    <div style='font-size:16px;color:#fff'>MedGuardAI Assistant</div><p style='color:#D9C98F'>Hello! I’m Vryx. Add or upload medicines and I’ll research medicine information, side effects, warnings and supported interactions with source references.</p></div>
    <div style='font-size:44px;color:#00C8C8'>🛡️</div></div></div>""",unsafe_allow_html=True)
    cards=[("💊","Multi-Medicine Analysis","Review several medicines together"),("🔗","Interaction Check","Look for possible drug interactions"),("❤️","Side Effect Monitor","Separate documented effects from user reports"),("🔎","Medical Evidence","Review public medical evidence sources"),("🔬","Medical Research","Retrieve additional evidence when needed"),("📚","Source References","Review evidence links for each inquiry")]
    card_html="".join(f"<div class='med-card'><div class='ico'>{ico}</div><h3>{title}</h3><p>{desc}</p></div>" for ico,title,desc in cards)
    st.markdown(f"<div class='med-card-grid'>{card_html}</div>",unsafe_allow_html=True)
    st.markdown("## 💊 Medicine Safety Analysis")
    st.markdown("### Add medicine images and confirm medicine names")
    left, right = st.columns([1, 1.25], gap="large")
    with left:
        uploads=st.file_uploader(
            "Upload medicine boxes, labels or prescriptions (maximum 10 unique files)",
            type=["png","jpg","jpeg","pdf"], accept_multiple_files=True,
            help="Upload up to ten images or PDF documents. Duplicate file contents are rejected."
        )
        uploads=list(uploads or [])
        unique_uploads=[]; seen_hashes=set(); duplicate_names=[]
        for uploaded in uploads:
            digest=hashlib.sha256(uploaded.getvalue()).hexdigest()
            if digest in seen_hashes:
                duplicate_names.append(uploaded.name)
            else:
                seen_hashes.add(digest); unique_uploads.append(uploaded)
        if duplicate_names:
            st.warning("Duplicate file content rejected: " + ", ".join(duplicate_names))
        if len(unique_uploads)>10:
            st.warning("Maximum ten unique files are accepted.")
            unique_uploads=unique_uploads[:10]
        uploads=unique_uploads
        # Apply confirmed removals before rendering, OCR and analysis.
        removed_hashes=st.session_state.get("removed_upload_hashes",set())
        uploads=[f for f in uploads if hashlib.sha256(f.getvalue()).hexdigest() not in removed_hashes]
        image_uploads=[f for f in uploads if f.type and f.type.startswith("image/")]
        if image_uploads:
            st.markdown("**Uploaded medicine thumbnails**")
            # Consistent 4:3 preview crops align cards without modifying uploaded originals.
            preview_cols=st.columns(2,gap="small")
            for i, uploaded in enumerate(image_uploads):
                content=uploaded.getvalue()
                file_hash=hashlib.sha256(content).hexdigest()
                try:
                    with Image.open(uploaded) as source_image:
                        preview=ImageOps.fit(
                            source_image.convert("RGB"),
                            (480, 360),
                            method=Image.Resampling.LANCZOS,
                            centering=(0.5, 0.5),
                        )
                except Exception:
                    preview=None
                with preview_cols[i % 2]:
                    card_key=f"thumb_{i}_{file_hash[:8]}"
                    with st.container(key=card_key):
                        if preview is not None:
                            st.image(preview, use_container_width=True)
                        else:
                            st.warning(f"Preview unavailable: {uploaded.name}")
                        # Transparent overlay makes the whole thumbnail clickable.
                        if st.button(
                            " ",
                            key=f"select_upload_{file_hash[:12]}",
                            help=f"Select {uploaded.name}",
                        ):
                            st.session_state["pending_delete_upload_hash"] = file_hash
                            st.rerun()
                    if st.session_state.get("pending_delete_upload_hash") == file_hash:
                        st.markdown("**Delete? [Y/N]**")
                        yes_col, no_col = st.columns(2)
                        with yes_col:
                            if st.button("Y", key=f"confirm_delete_yes_{file_hash[:12]}", use_container_width=True):
                                st.session_state.setdefault("removed_upload_hashes",set()).add(file_hash)
                                st.session_state.pop("pending_delete_upload_hash",None)
                                st.rerun()
                        with no_col:
                            if st.button("N", key=f"confirm_delete_no_{file_hash[:12]}", use_container_width=True):
                                st.session_state.pop("pending_delete_upload_hash",None)
                                st.rerun()
        extracted_text=""; extraction_notes=[]
        if uploads:
            try:
                from app.routes.medicine import extract_text_from_uploads
                extracted_text, extraction_notes=extract_text_from_uploads(uploads)
            except Exception as exc:
                extraction_notes=[f"File text extraction could not run: {type(exc).__name__}: {str(exc)[:180]}"]
        for note in extraction_notes: st.info(note)
        if extracted_text:
            with st.expander("View extracted document text"):
                st.text(extracted_text[:12000])
            st.caption("Review the extracted text and confirm medicine names on the right.")
    with right:
        st.markdown("**Confirm medicine names and strengths**")
        st.caption("Start with one medicine. Add another field only when you need it.")
        if "medicine_entry_count" not in st.session_state:
            st.session_state["medicine_entry_count"] = 1
        entry_count = st.session_state["medicine_entry_count"]
        add_col, remove_col = st.columns([1,1], gap="small")
        with add_col:
            if st.button("＋ Add medicine", key="add_medicine_entry", use_container_width=True, disabled=entry_count >= 10):
                st.session_state["medicine_entry_count"] = min(10, entry_count + 1)
                entry_count = st.session_state["medicine_entry_count"]
        with remove_col:
            if st.button("− Remove last", key="remove_medicine_entry", use_container_width=True, disabled=entry_count <= 1):
                st.session_state["medicine_entry_count"] = max(1, entry_count - 1)
                entry_count = st.session_state["medicine_entry_count"]
        medicine_entries=[]
        for i in range(st.session_state["medicine_entry_count"]):
            val=st.text_input(
                f"Medicine {i+1}",
                key=f"medicine_entry_{i}",
                placeholder="Medicine name and strength (e.g. amlodipine 5 mg)",
                label_visibility="collapsed" if i == 0 else "visible",
            )
            if val.strip():
                medicine_entries.append(val.strip())
        with st.expander("Paste a list instead"):
            extra=st.text_area("One medicine per line",key="extra_medicine_entries",height=70)
            medicine_entries.extend([x.strip() for x in extra.splitlines() if x.strip()])
    names=list(dict.fromkeys(medicine_entries))
    force_refresh=st.checkbox("Force Fresh Research",value=False,help="Retrieve current medical evidence for this inquiry. No prior inquiry is stored.")
    st.markdown("<span title='Vryx automatically checks research progress every 30 seconds while web research and analysis are running. Checking stops when results are complete.' style='color:#B7A675;cursor:help;font-size:18px'>ⓘ</span>",unsafe_allow_html=True)
    # Keep the primary action wide and the refresh control compact beside it.
    action_col, refresh_col=st.columns([7,1.15],vertical_alignment="center")
    with action_col:
        scanner_col, analyze_col=st.columns([1,9],vertical_alignment="center")
        with scanner_col:
            if SCANNER_GIF.exists(): st.image(str(SCANNER_GIF),width=52)
        with analyze_col:
            analyze_clicked=st.button("ANALYZE MEDICINE",use_container_width=True,key="analyze_medicine")
    with refresh_col:
        refresh_icon_col, refresh_button_col=st.columns([1,1],vertical_alignment="center")
        with refresh_icon_col:
            if REFRESH_GIF.exists(): st.image(str(REFRESH_GIF),width=30)
        with refresh_button_col:
            refresh_clicked=st.button("↻",help="Refresh",key="manual_refresh",use_container_width=True)
    if analyze_clicked or refresh_clicked:
        if not names:
            st.warning("Enter or confirm at least one medicine name before analysis.")
        else:
            st.session_state.pop("last_result",None)
            with st.status("Vryx is retrieving medical evidence and analysing the medicine details…", expanded=True) as research_status:
                st.write("Checking official drug labels and medicine identity sources.")
                st.write("Preparing active ingredients, side effects, warnings and precautions.")
                try:
                    analysis_result=run_agent_safely(
                        analyze_combination(names,force_refresh=(force_refresh or refresh_clicked))
                    )
                    analysis_result["input_sources"]={
                        "uploaded_files":[f.name for f in uploads],
                        "confirmed_medicine_entries":len(names),
                    }
                    st.session_state["last_result"]=analysis_result
                    research_status.update(label="Medicine research completed",state="complete",expanded=False)
                except Exception as exc:
                    st.session_state["last_result"]={
                        "status":"error",
                        "message":f"{type(exc).__name__}: {str(exc)[:500]}",
                        "medicines":names,
                        "findings":{},
                        "evidence":[],
                    }
                    research_status.update(label="Medicine research failed",state="error",expanded=True)
            # Keep the result in the current Streamlit run. A forced full rerun here
            # can clear transient upload/widget state and leave the page looking blank.
    result=st.session_state.get("last_result")
    if result:
        st.markdown("## Vryx Analysis Result")
        if result.get("status")=="new_analysis": st.info("New medicine research and evidence synthesis completed.")
        else: st.error(result.get("message","Analysis unavailable"))
        st.write("**Medicines reviewed:**",", ".join(result.get("medicines",[])))
        findings=result.get("findings",{})
        if isinstance(findings, dict) and (findings.get("summary") or findings.get("medicine_profiles")):
            st.markdown("### Evidence-based assessment")
            st.write(findings.get("summary"))
            profiles=findings.get("medicine_profiles", [])
            if isinstance(profiles, list):
                for profile in profiles:
                    if not isinstance(profile, dict):
                        continue
                    with st.expander(str(profile.get("medicine", "Medicine")), expanded=True):
                        for heading,key in [
                            ("Active chemical ingredients", "active_ingredients"),
                            ("What it is used for", "uses"),
                            ("Common side effects", "common_side_effects"),
                            ("Serious side effects / warnings", "serious_side_effects"),
                            ("Precautions and contraindications", "precautions"),
                        ]:
                            value=profile.get(key)
                            if value:
                                st.markdown(f"**{heading}**")
                                st.write(value)
                        profile_sources=profile.get("source_urls", [])
                        if profile_sources:
                            st.caption("Supporting source URLs: " + " · ".join(profile_sources))
            st.markdown("### Combined side effects and interaction assessment")
            if len(result.get("medicines", [])) >= 2:
                severity=findings.get("interaction_severity","Unable to determine from the sources checked.")
                st.markdown(f"**Interaction severity:** {severity}")
                combined=findings.get("combined_side_effects")
                if combined:
                    st.markdown("**Possible side effects when these medicines are taken together**")
                    st.write(combined)
                else:
                    st.warning("Combined side effects were not established in the returned evidence. Review the interaction findings and source limitations below; this does not mean the combination is safe.")
                mechanism=findings.get("interaction_mechanism")
                if mechanism:
                    st.markdown("**Interaction mechanism**")
                    st.write(mechanism)
            else:
                st.info("Enter at least two confirmed medicines to receive a combined side-effect and interaction assessment.")
            for heading,key in [
                ("Possible medicine interactions", "possible_combination_concerns"),
                ("Evidence gaps", "evidence_gaps"),
                ("When to seek urgent help", "urgent_care_guidance"),
            ]:
                value=findings.get(key)
                if value:
                    st.markdown(f"**{heading}**")
                    st.write(value)
            validated_sources=findings.get("sources", [])
            if validated_sources:
                st.markdown("**Sources & references**")
                for source in validated_sources:
                    if isinstance(source, dict) and source.get("url"):
                        label=source.get("title") or source.get("publisher") or source["url"]
                        st.markdown(f"- [{label}]({source['url']})")
                        if source.get("what_it_supports"):
                            st.caption(source["what_it_supports"])
            validation=findings.get("evidence_validation")
            if validation:
                st.caption(f"Citation validation: {validation.get('validated_source_count', 0)} validated source(s) from {validation.get('retrieved_source_count', 0)} retrieved source(s).")
        else:
            st.warning(findings.get("summary", findings.get("message", "AI synthesis is unavailable.")) if isinstance(findings, dict) else "AI synthesis is unavailable.")
        if result.get("agent_trace"):
            with st.expander("Vryx agent activity and decisions"):
                st.json(result["agent_trace"])
        st.write("**Evidence retrieval log:**")
        for ev in result.get("evidence",[]):
            if not isinstance(ev, dict):
                st.write(str(ev))
                continue
            label=ev.get("medicine") or ", ".join(ev.get("medicines", [])) or ev.get("agent", "Evidence tools")
            with st.expander(f"{ev.get('agent', 'Evidence agent')} — {label}"):
                st.json(ev)
        st.warning("This tool is informational, not a diagnosis or a validated interaction checker. Do not start, stop or change prescribed medicines based on this output. Seek urgent care for severe or rapidly worsening symptoms.")
    with st.expander("System connectivity"):
        st.write("Storage: No database or persistent inquiry history is used.")
        st.write("FastRouter:","Configured" if settings.fastrouter_api_key and settings.fastrouter_model else "Not configured")
        st.write("Free Web Search: DDGS adapter configured; actual availability depends on internet/provider access.")
else:
    st.title(page)
    st.info("This section is part of the approved dashboard navigation. Its detailed management workflow will be implemented in the next development pass.")
    if page=="Settings": st.write("No database is configured or required. Each inquiry is processed without saving its results.")
    if page=="Help": st.write("MedGuardAI provides informational medicine evidence support only. It does not replace a pharmacist or clinician.")

st.markdown("<hr style='border-color:#80631E'><div style='text-align:center;color:#B7A675;font-size:12px'>MEDGUARDAI V2 • INQUIRY ONLY • PUBLIC MEDICAL SOURCES • VRYX ASSISTANT</div>",unsafe_allow_html=True)
