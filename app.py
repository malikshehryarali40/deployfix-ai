"""Streamlit UI for DeployFix AI."""
import io
import json
import zipfile
from dataclasses import asdict
from html import escape
import streamlit as st
from agent import Case, Gemini, MODEL, SAMPLES, normalize_repo, redact, run_agent, run_demo

st.set_page_config(page_title="DeployFix AI | Investigation Workspace",page_icon="🛠️",layout="wide",initial_sidebar_state="expanded")
st.markdown("""
<style>
:root {--panel:#142235;--edge:#263b51;--muted:#99aac0;--cyan:#22d3ee}
.stApp {background:#0b1422;color:#ecf3fa;}
[data-testid="stSidebar"] {background:#101b2c;border-right:1px solid #26394b;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {color:#c1d0df;}
[data-testid="stHeader"] {background:rgba(11,20,34,.93);}
.block-container {max-width:1440px;padding-top:2.6rem;padding-bottom:1.5rem;}
h1,h2,h3 {letter-spacing:-.026em;color:#f4f7fb;}
.stCaption,small {color:#a9bdcf!important;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:5px 6px;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#0c4760;border-radius:7px;}
div[data-testid="stVerticalBlockBorderWrapper"] {border:1px solid #2a4056!important;background:#142235!important;border-radius:15px!important;}
div[data-baseweb="input"],div[data-baseweb="base-input"],div[data-baseweb="textarea"],div[data-baseweb="select"]>div, input, textarea {background:#0d1b2a!important;border-color:#34495e!important;color:#edf5ff!important;}
div[data-baseweb="select"] span,div[data-baseweb="select"] svg,div[data-baseweb="select"] input {color:#edf5ff!important;fill:#c6d4df!important;}
input:disabled,textarea:disabled {color:#9cafc5!important;-webkit-text-fill-color:#9cafc5!important;}
[data-testid="stWidgetLabel"] p,[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p,[data-testid="stCaptionContainer"] span {color:#a9bdcf!important;}
[data-testid="stCodeBlock"],[data-testid="stCodeBlock"] pre,[data-testid="stCodeBlock"] code {background:#0d1b2a!important;color:#e0ebf5!important;}
[data-testid="stCodeBlock"] pre {border:1px solid #33495e;border-radius:8px;}
[data-testid="stCodeBlock"] code span {color:#e0ebf5!important;}
[data-testid="stText"],[data-testid="stText"] div,[data-testid="stText"] span,[data-testid="stText"] pre {color:#d5e3f2!important;background:transparent!important;white-space:pre-wrap!important;overflow-wrap:anywhere!important;}
[data-testid="stVerticalBlock"] div[style*="border"] {border-color:#2a4056!important;}
[data-testid="stVerticalBlockBorderWrapper"]>div {background:#142235!important;border-radius:15px;}
[data-testid="stSidebar"] label {color:#c3d4e5!important;}
[data-testid="stSidebar"] hr,.stApp hr {border-color:#263b51!important;}

.stButton>button,.stDownloadButton>button {border-radius:9px!important;font-weight:650!important;}
.stButton>button[kind="primary"] {background:#22d3ee!important;color:#071925!important;border:0;}
.stDownloadButton>button {border:1px solid #22d3ee!important;color:#67e8f9!important;background:transparent!important;}
.stCodeBlock {background:#0b1726;}
.brand {font-size:1.5rem;font-weight:750;letter-spacing:-.04em;color:#f1f5f9;margin:0 0 1rem;}
.brand span {color:#22d3ee;font-family:monospace;}
.badge {display:inline-block;border:1px solid #34546c;padding:5px 10px;border-radius:6px;color:#8ee7f3!important;font-size:.72rem;font-weight:650;letter-spacing:.06em;text-transform:uppercase;}
.hero {padding:0 0 1.15rem;border-bottom:1px solid #26394b;margin-bottom:1.1rem;}
.hero h1 {margin:.55rem 0 .15rem;font-size:2.1rem;line-height:1.2;}
.hero p {margin:0;color:#a4b7cd;font-size:.96rem;}
.trace {display:flex;align-items:flex-start;gap:12px;padding:11px 0;border-bottom:1px solid #263b51;}
.dot {border-radius:50%;width:29px;height:29px;min-width:29px;display:flex;align-items:center;justify-content:center;background:#153f36;color:#5de9af;font-weight:800;}
.dot.warn {background:#543b21;color:#ffd48a;}
.trace b {color:#f1f6fc;font-size:.91rem;}
.trace small {display:block;color:#9cafc5!important;font-size:.78rem;}
.result {padding:17px 19px;border-radius:12px;background:#112136;border:1px solid #31485e;margin:4px 0 12px;}
.severity {display:inline-block;margin-left:.5rem;color:#ffd48a;border:1px solid #866732;background:#42301e;border-radius:5px;padding:3px 8px;font-size:.75rem;}
.result h2 {font-size:1.6rem;margin:.5rem 0;}
.muted {color:#a4b7cd;font-size:.82rem;}
@media(max-width:640px){.block-container{padding:1rem 1rem 2rem}.hero h1{font-size:1.55rem}.result h2{font-size:1.2rem}.badge{font-size:.66rem}}
</style>
""",unsafe_allow_html=True)
LABELS={"read_error_log":"Read error log","inspect_repository":"Inspect repository","check_configuration":"Check configuration","check_api_health":"Check API health","propose_missing_file":"Generate missing file","write_diagnostic_report":"Write diagnostic report"}
if "runs" not in st.session_state: st.session_state.runs=[]
if "active" not in st.session_state: st.session_state.active=None

with st.sidebar:
    st.markdown('<div class="brand"><span>▱ &gt;_</span> DeployFix AI</div>',unsafe_allow_html=True)
    st.caption("ENGINEERING WORKSPACE")
    page=st.radio("Navigation",["New investigation","History","Reports","Settings"],label_visibility="collapsed")
    st.divider()
    st.caption("EXAMPLE INCIDENTS")
    for title in SAMPLES: st.markdown("▪ "+title)
    st.divider()
    st.caption("Read-only • No repository writes • Session-only history")

def trace_html(trace):
    if not trace: return '<div class="muted">The timeline will show each tool after it actually executes.</div>'
    return "".join('<div class="trace"><div class="dot'+(' warn' if t["status"]!="ok" else '')+'">'+('✓' if t["status"]=="ok" else '!')+'</div><div><b>'+escape(LABELS.get(t["tool"],t["tool"]))+'</b><small>'+escape(t["status"].capitalize())+' · '+str(t["elapsed_ms"])+' ms</small></div></div>' for t in trace)

def proposal_zip(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        for p,c in files.items(): z.writestr(p,c)
    return b.getvalue()

def show_result(r,key="current"):
    if r is None: return
    if r.success:
        st.markdown('<div class="result"><span class="badge">Root cause / assessment</span><span class="severity">'+escape(r.severity)+'</span><h2>'+escape(r.summary)+'</h2><div class="muted">'+escape(r.case+" · "+r.mode)+'</div></div>',unsafe_allow_html=True)
    else: st.warning("Investigation incomplete. Review gathered evidence and the model message.")
    if r.final:
        with st.expander("Agent response",expanded=False): st.text(r.final)
    c1,c2=st.columns(2)
    with c1:
        st.markdown("#### Evidence"); st.text(r.evidence or "No verified conclusion.")
    with c2:
        st.markdown("#### Recommended fixes"); st.text(r.steps or "See tool details.")
    if r.files:
        st.success("Missing-file proposal available. Review it before adding it to your repository.")
        for p,c in r.files.items():
            with st.expander(p,expanded=True):
                st.code(c,language="css" if p.endswith(".css") else "text")
                st.download_button("Download "+p.split("/")[-1],c,file_name=p.split("/")[-1],key=key+"_file_"+p)
        st.download_button("Download all proposed files (ZIP)",proposal_zip(r.files),file_name="proposed_files.zip",mime="application/zip",key=key+"_zip")
    col1,col2=st.columns(2)
    with col1: st.download_button("Download report",r.report,file_name="diagnostic_report.md",mime="text/markdown",key=key+"_report",use_container_width=True)
    with col2: st.download_button("Download tool trace",json.dumps(asdict(r),indent=2),file_name="run_trace.json",mime="application/json",key=key+"_trace",use_container_width=True)
    with st.expander("Tool evidence (raw sanitized results)"):
        for t in r.trace:
            st.markdown("**"+LABELS.get(t["tool"],t["tool"])+"**");st.json(t["result"])

if page=="New investigation":
    st.markdown('<div class="hero"><span class="badge">AI · Incident diagnosis</span><h1>Investigate a deployment issue</h1><p>From error logs to actionable fixes. Select a realistic demo or investigate your own project.</p></div>',unsafe_allow_html=True)
    a,b=st.columns([1.13,1],gap="large")
    with a:
        with st.container(border=True):
            st.markdown("### Investigation inputs")
            mode=st.selectbox("Execution mode",["Offline demo (no key)","Gemini agent (real tool selection)"])
            source="Example incident" if mode.startswith("Offline") else st.selectbox("Data source",["Example incident","Your public project"])
            title=st.selectbox("Example incident",list(SAMPLES),disabled=source!="Example incident")
            if source=="Example incident":
                case=SAMPLES[title];st.caption("Illustrative fixture; the repository and endpoint are not live.")
                st.markdown("**Repository** · `"+case.repo+"`")
                if case.endpoint: st.markdown("**Endpoint** · `"+case.endpoint+"`")
                st.code(case.log,language="text")
            else:
                repo=st.text_input("Public GitHub repository",placeholder="owner/project")
                endpoint=st.text_input("Health endpoint (optional)",placeholder="https://your-app.streamlit.app/_stcore/health")
                up=st.file_uploader("Upload error log (.txt / .log)",type=["txt","log"])
                log=st.text_area("Or paste the error log",height=130,placeholder="Paste a sanitized traceback or error message")
                if up:
                    if up.size>100_000: st.error("Log file exceeds 100 KB.");log=""
                    else: log=up.getvalue().decode("utf-8","replace")
                question=st.text_input("Investigation objective",value="Find the root cause and suggest a fix.")
                case=Case("Custom investigation",log,repo,endpoint,question=question)
            key="";model=MODEL
            if mode.startswith("Gemini"):
                key=st.text_input("Gemini API key",type="password",help="Your key is used only for the current session.")
                model=st.text_input("Gemini model",value=MODEL)
                st.caption("Gemini receives sanitized log and relevant repository evidence. Do not submit confidential logs, credentials, or customer data.")
                consent=st.checkbox("I have permission to inspect these inputs and send relevant sanitized evidence to Gemini.")
            else: consent=True
            submit=st.button("▶  Run diagnosis",type="primary",use_container_width=True)
    with b:
        with st.container(border=True):
            st.markdown("### Agent activity")
            live=st.empty()
            live.markdown(trace_html(st.session_state.active.trace if st.session_state.active else []),unsafe_allow_html=True)
            st.caption("Every item is generated from actual tool execution, not pre-rendered progress.")
            if st.session_state.active: st.markdown("**"+("Diagnosis complete" if st.session_state.active.success else "Investigation incomplete")+"**")
    if submit:
        st.session_state.active=None
        live.markdown(trace_html([]),unsafe_allow_html=True)
        error=None
        if mode.startswith("Gemini") and (not key.strip() or not consent): error="Enter your Gemini key and confirm permission."
        elif source=="Your public project" and not (case.log.strip() or case.repo.strip() or case.endpoint.strip()): error="Provide at least one input."
        elif source=="Your public project" and len(case.log)>40_000: error="Paste no more than 40,000 characters of relevant logs."
        if not error and source=="Your public project" and case.repo.strip():
            try: case.repo=normalize_repo(case.repo)
            except ValueError as e: error=str(e)
        if error: st.error(error)
        else:
            events=[]
            def update(t):
                events.append(t);live.markdown(trace_html(events),unsafe_allow_html=True)
            with st.spinner("Investigating…"):
                try:
                    r=run_demo(case,update) if mode.startswith("Offline") else run_agent(case,Gemini(key,model),update)
                    st.session_state.active=r;st.session_state.runs.append(r)
                    st.session_state.runs=st.session_state.runs[-15:]
                    st.rerun()
                except Exception as ex: st.error(redact(str(ex))[:500])
    if st.session_state.active:
        st.divider();show_result(st.session_state.active)
elif page in ("History","Reports"):
    st.markdown("## "+page);st.caption("Only this browser session. Nothing is saved to a server database.")
    if not st.session_state.runs: st.info("Run your first investigation to see it here.")
    else:
        for ix,r in reversed(list(enumerate(st.session_state.runs))):
            with st.expander(f"{r.case} · {r.mode} · "+("Complete" if r.success else "Incomplete")): show_result(r,"h"+str(ix))
        if st.button("Clear session history"):
            st.session_state.runs=[];st.session_state.active=None;st.rerun()
else:
    st.markdown("## Settings and safety")
    st.markdown("**Model:** "+MODEL+" (editable on the investigation page).\n\n**Inputs:** Public GitHub only; no repository tokens. Health requests are limited to supported public hosting domains and standard health paths.\n\n**Generated files:** Preview and download only. Review before use. The agent never runs generated code or changes a repository.\n\n**Privacy:** Session-only results. Automated redaction is best-effort; remove all secrets and personal data before submission.\n\n**Offline mode:** A deterministic fixture demonstration, not an AI model run. Choose Gemini agent for genuine model-driven tool selection.")
st.caption("DeployFix AI  •  Software engineering agent  •  Created by Shehryar Ali")
