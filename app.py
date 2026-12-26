"""DeployFix AI — evidence-first incident investigation workspace."""
import io
import json
import zipfile
from dataclasses import asdict
from html import escape

import streamlit as st
from agent import Case, Gemini, MODEL, SAMPLES, normalize_repo, redact, run_agent, run_demo

st.set_page_config(page_title="DeployFix AI | Incident workspace", page_icon="🛠️",
                   layout="wide", initial_sidebar_state="expanded")

# No remote fonts, scripts or tracking. All dynamic HTML below is escaped.
st.markdown("""
<style>
:root {
  --bg:#0b1420; --surface:#101e2d; --surface-raised:#152636;
  --edge:#294050; --ink:#eef6fc; --muted:#a6b9ca;
  --mint:#48dfc2; --blue:#61a8f8; --amber:#f5c481;
}
.stApp {
  background:radial-gradient(ellipse at 92% 0%,#132d3c 0,transparent 38%),
             radial-gradient(ellipse at 0% 86%,#112735 0,transparent 38%),var(--bg);
  color:var(--ink);
}
[data-testid="stHeader"] {background:rgba(11,20,32,.96);}
[data-testid="stSidebar"] {
  background:linear-gradient(160deg,#132332,#0d1825 65%);
  border-right:1px solid #294050;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {color:#cfe0ec;}
[data-testid="stSidebar"] [role="radiogroup"] {gap:.5rem;}
[data-testid="stSidebar"] [role="radiogroup"] label {
  display:flex;align-items:center;padding:9px 11px;border-radius:9px;
  min-height:40px;transition:background .15s;font-weight:600;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background:#1b3b43;border:1px solid #3b6668;color:#eafff9;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:#21384a;}
.block-container {max-width:1300px;padding-top:3rem;padding-bottom:2.4rem;}
h1,h2,h3,h4 {letter-spacing:-.025em;color:var(--ink);}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p,
[data-testid="stCaptionContainer"] span,.stCaption,small {color:var(--muted)!important;}
[data-testid="stWidgetLabel"] p {font-size:.88rem;font-weight:640;color:#d6e5ef!important;}
[data-testid="stSidebar"] hr,.stApp hr {border-color:#294050!important;}
[data-testid="stText"] {color:#d9e6ef!important;}
[data-testid="stText"] pre,[data-testid="stText"] span {white-space:pre-wrap!important;overflow-wrap:anywhere!important;}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background:rgba(17,31,45,.92)!important;border:1px solid #294050!important;
  border-radius:18px!important;box-shadow:0 12px 25px rgba(3,10,18,.12);
}
div[data-baseweb="input"],div[data-baseweb="base-input"],div[data-baseweb="textarea"],
div[data-baseweb="select"]>div {background:#0d1a27!important;border-color:#324b5b!important;color:#ecf6fc!important;border-radius:9px;}
div[data-baseweb="select"] span,div[data-baseweb="select"] svg,
div[data-baseweb="select"] input {color:#e3f0f8!important;fill:#c8d9e7!important;}
input:disabled,textarea:disabled {-webkit-text-fill-color:#95a9bc!important;color:#95a9bc!important;}
[data-testid="stCodeBlock"] pre,[data-testid="stCodeBlock"] code {
  background:#091724!important;color:#d9e6f3!important;
}
[data-testid="stCodeBlock"] pre {border:1px solid #273e50;border-radius:11px;}
[data-testid="stCodeBlock"] code span {color:#d9e6f3!important;}
.stButton>button,.stDownloadButton>button {border-radius:10px!important;font-weight:660!important;min-height:43px;}
.stButton>button[kind="primary"] {background:linear-gradient(120deg,#71f0d7,#3adbc0)!important;color:#0a2328!important;border:0;}
.stButton>button[kind="primary"]:hover {box-shadow:0 0 0 3px #48dfc229;}
.stDownloadButton>button {border:1px solid #39776f!important;color:#adf4e6!important;background:#11302f!important;}
.stDownloadButton>button:hover {border-color:var(--mint)!important;}
.df-brand {display:flex;align-items:center;gap:11px;margin:4px 0 12px;}
.df-mark {
  display:flex;align-items:center;justify-content:center;width:46px;height:46px;
  background:linear-gradient(135deg,#69efcf,#2caaa8);border-radius:13px;color:#0a2530;
  font-size:.95rem;letter-spacing:-.06em;font-weight:900;font-family:ui-monospace,monospace;
}
.df-name {font-weight:800;color:#f4f9fc;font-size:1.22rem;letter-spacing:-.04em;line-height:1.14;}
.df-brand small {display:block;letter-spacing:.09em;font-size:.62rem;font-weight:700;margin-top:4px;}
.kicker {color:#71e3cc;text-transform:uppercase;letter-spacing:.14em;font-size:.66rem;font-weight:800;}
.side-case {display:flex;gap:9px;align-items:flex-start;font-size:.83rem;color:#bfd1df;padding:5px 0;}
.side-case b {font-family:ui-monospace,monospace;color:#69e4d0;font-weight:700;font-size:.68rem;padding-top:2px;}
.side-note {border:1px solid #36505b;border-radius:12px;padding:12px 13px;background:#142c35;}
.side-note b {color:#a4f0dc;font-size:.84rem;}
.side-note p {margin:.3rem 0 0;color:#b3c7d4;font-size:.75rem;line-height:1.5;}
.hero {
  position:relative;overflow:hidden;border:1px solid #385460;border-radius:21px;
  background:linear-gradient(118deg,#1c383f 0%,#11293a 54%,#142c3b 100%);
  padding:25px 29px 23px;margin-bottom:4px;box-shadow:0 16px 48px #050b1240;
}
.hero:after {
  content:"";position:absolute;z-index:0;right:-20px;top:0;width:244px;height:190px;opacity:.21;
  background-image:linear-gradient(#68d8cb 1px,transparent 1px),linear-gradient(90deg,#68d8cb 1px,transparent 1px);
  background-size:25px 25px;mask-image:linear-gradient(90deg,transparent,#000);
  pointer-events:none;transform:rotate(-10deg) scale(1.15);
}
.hero-body {position:relative;z-index:1;max-width:760px;}
.hero-tag {
  display:inline-flex;align-items:center;gap:8px;font-size:.7rem;font-weight:730;
  border:1px solid #47736e;background:#1b4244;color:#b2f8e8;border-radius:999px;padding:6px 11px;
}
.hero-tag:before {content:"";height:7px;width:7px;border-radius:50%;background:var(--mint);}
.hero h1 {margin:12px 0 4px;line-height:1.12;font-size:2.4rem;letter-spacing:-.055em;}
.hero p {color:#c0d5e1;margin:0;font-size:.98rem;line-height:1.55;}
.hero-flow {display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:15px;font-size:.73rem;color:#b5cdd9;}
.hero-flow strong {font-family:ui-monospace,monospace;color:#90edd5;font-weight:700;}
.hero-arrow {color:#80a6b0;}
.fact-grid,.result-grid {
  display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:8px 0 4px;
}
.fact,.result-stat {
  border:1px solid #294555;border-radius:13px;background:#102131;padding:12px 13px;
  min-width:0;overflow:hidden;
}
.fact b,.result-stat b {display:block;color:#f2f9fc;font-size:1.30rem;letter-spacing:-.025em;line-height:1.15;}
.fact span,.result-stat span {font-size:.72rem;color:#aac0d1;overflow-wrap:anywhere;}
.section-title {display:flex;align-items:center;gap:12px;margin-bottom:2px;}
.section-num {
  display:inline-flex;align-items:center;justify-content:center;color:#a8f4e6;
  background:#1f4146;border:1px solid #3f6668;border-radius:9px;width:35px;height:35px;
  font-size:.76rem;font-family:ui-monospace,monospace;font-weight:700;flex-shrink:0;
}
.section-title h2 {font-size:1.15rem;letter-spacing:-.02em;line-height:1.15;margin:0!important;padding:0!important;}
.section-title p {color:#afc3d1;font-size:.75rem;line-height:1.45;margin:3px 0 0;}
.fixture-note,.live-note {padding:10px 11px;border-radius:9px;font-size:.78rem;line-height:1.5;}
.fixture-note {color:#e9d8b9;border:1px solid #685b45;background:#302c27;}
.live-note {color:#b9e7f8;border:1px solid #35596b;background:#102d3f;}
.fixture-note b,.live-note b {font-weight:750;}
.input-meta {display:flex;flex-wrap:wrap;gap:6px;margin:2px 0 4px;}
.input-meta span {border:1px solid #324c5a;border-radius:7px;padding:5px 8px;font-size:.72rem;color:#b5c8d6;overflow-wrap:anywhere;max-width:100%;}
.input-meta strong {color:#d5e8f2;margin-right:4px;}
.trace-empty {
  background:#0d1b28;border:1px dashed #35505f;border-radius:13px;text-align:center;padding:23px 12px 21px;
}
.trace-empty span {display:block;color:#6bdfce;font-family:ui-monospace,monospace;font-size:1.5rem;margin-bottom:6px;}
.trace-empty b {font-size:.92rem;color:#e1f2f7;}
.trace-empty p {font-size:.78rem;line-height:1.5;color:#a7bfce;margin:5px auto 0;max-width:240px;}
.tool-head {display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:9px;}
.tool-head strong {color:#e5f6f9;font-size:.86rem;}
.tool-head span {color:#9bc5cd;font-size:.68rem;background:#19343d;border-radius:6px;padding:4px 7px;font-weight:650;}
.trace {display:flex;align-items:flex-start;gap:11px;padding:12px 0;border-bottom:1px solid #2a4251;}
.trace:last-child {border-bottom:0;}
.dot {width:31px;height:31px;min-width:31px;border-radius:9px;display:flex;align-items:center;justify-content:center;background:#173d37;color:#75ebc1;font-size:.9rem;font-weight:800;}
.dot.warn {background:#443625;color:#f5ce92;}
.trace-body {flex:1;min-width:0;}
.trace b {color:#e7f1f8;font-size:.83rem;overflow-wrap:anywhere;}
.trace small {display:block;font-size:.73rem;color:#a6baca!important;margin-top:2px;line-height:1.38;overflow-wrap:anywhere;}
.trace-index {color:#80a7b8;font-size:.65rem;letter-spacing:.04em;font-family:ui-monospace,monospace;padding-top:4px;}
.last-session {color:#abc7d5;font-size:.76rem;padding:10px 11px;margin-bottom:8px;border-left:3px solid #56c8b3;background:#162c38;border-radius:6px;overflow-wrap:anywhere;}
.result {
  padding:22px 24px;border-radius:17px;background:linear-gradient(120deg,#193740,#152838 75%);
  border:1px solid #3b5b65;margin:4px 0 8px;
}
.result .badge,.result .severity {display:inline-flex;align-items:center;font-size:.68rem;font-weight:750;border-radius:999px;padding:6px 10px;letter-spacing:.035em;}
.result .badge {background:#1d4946;color:#aaf6df;border:1px solid #46837a;}
.result .severity {margin-left:6px;border:1px solid #856744;background:#413328;color:#f9d7a0;}
.result .severity.low {color:#a3f3d0;background:#1a3c3a;border-color:#447767;}
.result .severity.critical {color:#ffb8b4;background:#4b282d;border-color:#92535b;}
.result h2 {font-size:1.65rem;line-height:1.22;margin:12px 0 6px!important;padding:0!important;overflow-wrap:anywhere;}
.result p {color:#bdd0dc;font-size:.84rem;margin:0;overflow-wrap:anywhere;}
.result-copy {white-space:pre-wrap;overflow-wrap:anywhere;font-size:.9rem;line-height:1.62;color:#d4e3ee;margin:0;}
.result-label {font-size:.69rem;font-weight:800;letter-spacing:.11em;color:#72dfcd;text-transform:uppercase;margin:0 0 8px;}
.result-meta-divider {height:1px;background:#284551;margin:10px 0;}
.guide-note {background:#102836;border:1px solid #375966;border-radius:12px;padding:12px;margin:8px 0;color:#bdd2dd;font-size:.81rem;line-height:1.5;}
.guide-note b {color:#74e7d0;}
.footer {color:#91acbc;font-size:.75rem;text-align:center;margin-top:22px;border-top:1px solid #2a4251;padding-top:14px;}
@media(max-width:780px) {
  .block-container {padding:3.35rem 1rem 1.5rem;}
  .hero {padding:17px 16px 16px;}
  .hero h1 {font-size:1.66rem;}
  .hero p {font-size:.86rem;}
  .hero-flow {font-size:.66rem;gap:5px;}
  .fact-grid,.result-grid {gap:5px;}
  .fact,.result-stat {padding:9px 7px;}
  .fact b,.result-stat b {font-size:1.1rem;}
  .fact span,.result-stat span {font-size:.64rem;}
  .result {padding:16px 14px;}
  .result h2 {font-size:1.24rem;}
  .section-title h2 {font-size:1rem;}
  .trace b {font-size:.79rem;}
}
</style>
""", unsafe_allow_html=True)

LABELS = {
    "read_error_log": "Read error log",
    "inspect_repository": "Inspect repository",
    "check_configuration": "Check configuration",
    "check_api_health": "Check API health",
    "propose_missing_file": "Generate missing file",
    "write_diagnostic_report": "Write diagnostic report",
}
TOOL_DETAILS = {
    "read_error_log": "Extract relevant sanitized traceback evidence.",
    "inspect_repository": "Review permitted public repository files.",
    "check_configuration": "Inspect dependencies and environment references.",
    "check_api_health": "Check endpoint status without reading its response body.",
    "propose_missing_file": "Create a review-only replacement proposal.",
    "write_diagnostic_report": "Save the evidence-based assessment.",
}

if "runs" not in st.session_state:
    st.session_state.runs = []
if "active" not in st.session_state:
    st.session_state.active = None


def section(num, title, subtitle):
    st.markdown(
        '<div class="section-title"><span class="section-num">' + escape(num) +
        '</span><div><h2>' + escape(title) + '</h2><p>' + escape(subtitle) +
        '</p></div></div>', unsafe_allow_html=True)


def facts(items, cls="fact-grid", item_cls="fact"):
    st.markdown('<div class="' + cls + '">' + "".join(
        '<div class="' + item_cls + '"><b>' + escape(str(value)) +
        '</b><span>' + escape(label) + '</span></div>'
        for value, label in items) + '</div>', unsafe_allow_html=True)


def trace_html(trace):
    if not trace:
        return ('<div class="trace-empty"><span>›_</span><b>Ready for input</b>'
                '<p>Run a diagnosis to see its actual tool actions here.</p></div>')
    completed = sum(t["status"] == "ok" for t in trace)
    header = ('<div class="tool-head"><strong>' + str(len(trace)) +
              ' tool calls executed</strong><span>' + str(completed) +
              ' successful · ' + str(len(trace) - completed) + ' errors</span></div>')
    rows = []
    for i, t in enumerate(trace, 1):
        tool = str(t["tool"])
        rows.append(
            '<div class="trace"><div class="dot' + (' warn' if t["status"] != "ok" else '') +
            '">' + ('✓' if t["status"] == "ok" else '!') + '</div>'
            '<div class="trace-body"><b>' + escape(LABELS.get(tool, tool)) +
            '</b><small>' + escape(t["status"].capitalize()) + ' · ' +
            escape(str(t["elapsed_ms"])) + ' ms</small><small>' +
            escape(TOOL_DETAILS.get(tool, "Review the sanitized tool evidence.")) +
            '</small></div><span class="trace-index">' + str(i).zfill(2) + '</span></div>')
    return header + "".join(rows)


def proposal_zip(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for p, c in files.items():
            z.writestr(p, c)
    return b.getvalue()


def show_result(r, key="current"):
    if r is None:
        return
    # The success flag denotes a completed evidence/report workflow, not a verified repair.
    label = "Evidence-based assessment" if r.success else "Incomplete investigation"
    severity = str(r.severity)
    css_severity = severity.lower() if severity.lower() in {"low", "critical"} else ""
    summary = r.summary or "No confirmed diagnosis"
    st.markdown('<div class="result"><span class="badge">' +
                escape(label) + '</span><span class="severity ' + css_severity + '">' +
                escape(severity) + '</span><h2>' + escape(summary) +
                '</h2><p>' + escape(r.case + " · " + r.mode) + '</p></div>',
                unsafe_allow_html=True)
    if not r.success:
        st.warning("Investigation incomplete. Review gathered evidence and the model message.")
    facts([(len(r.trace), "Tool calls"),
           (sum(t["status"] == "ok" for t in r.trace), "Successful calls"),
           (len(r.files), "File proposals")], "result-grid", "result-stat")
    if r.final:
        with st.expander("Agent response", expanded=False):
            st.text(r.final)
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown('<div class="result-label">Evidence collected</div><p class="result-copy">' +
                        escape(r.evidence or "No verified conclusion.") + '</p>', unsafe_allow_html=True)
    with c2:
        with st.container(border=True):
            st.markdown('<div class="result-label">Recommended fixes</div><p class="result-copy">' +
                        escape(r.steps or "See tool details.") + '</p>', unsafe_allow_html=True)
    if r.files:
        with st.container(border=True):
            section("04", "Review proposed files", "Download only • the original repository remains unchanged.")
            st.success("Missing-file proposal available. Review it before adding it to your repository.")
            for p, c in r.files.items():
                with st.expander(p, expanded=True):
                    st.code(c, language="css" if p.endswith(".css") else "text")
                    st.download_button("Download " + p.split("/")[-1], c,
                                       file_name=p.split("/")[-1], key=key + "_file_" + p)
            st.download_button("Download all proposed files (ZIP)", proposal_zip(r.files),
                               file_name="proposed_files.zip", mime="application/zip", key=key + "_zip")
    with st.container(border=True):
        section("05", "Export investigation", "Keep the report and raw sanitized execution trace for review.")
        col1, col2 = st.columns(2)
        with col1:
            st.download_button("Download report", r.report, file_name="diagnostic_report.md",
                               mime="text/markdown", key=key + "_report", use_container_width=True)
        with col2:
            st.download_button("Download tool trace", json.dumps(asdict(r), indent=2),
                               file_name="run_trace.json", mime="application/json",
                               key=key + "_trace", use_container_width=True)
        with st.expander("Tool evidence (raw sanitized results)"):
            for t in r.trace:
                st.text(LABELS.get(t["tool"], t["tool"]))
                st.json(t["result"])


with st.sidebar:
    st.markdown('<div class="df-brand"><div class="df-mark" aria-hidden="true">D/F</div>'
                '<div class="df-name">DeployFix AI<small>INCIDENT WORKSPACE</small></div></div>',
                unsafe_allow_html=True)
    st.markdown('<div class="kicker">Workspace</div>', unsafe_allow_html=True)
    page = st.radio("Navigation", ["New investigation", "History", "Reports", "Settings"],
                    label_visibility="collapsed")
    st.divider()
    st.markdown('<div class="kicker">Included incident fixtures</div>', unsafe_allow_html=True)
    for ix, title in enumerate(SAMPLES, 1):
        st.markdown('<div class="side-case"><b>' + str(ix).zfill(2) + '</b>' +
                    escape(title) + '</div>', unsafe_allow_html=True)
    st.divider()
    st.markdown('<div class="side-note"><b>Read-only workspace</b>'
                '<p>No repository writes or generated-code execution. Investigations are kept in session memory, not a durable database.</p></div>',
                unsafe_allow_html=True)


if page == "New investigation":
    st.markdown(
        '<div class="hero"><div class="hero-body"><span class="hero-tag">Evidence-driven engineering</span>'
        '<h1>Investigate deployment issues.</h1>'
        '<p>Inspect an incident, review the actual tool evidence, and turn a diagnosis into a practical repair plan.</p>'
        '<div class="hero-flow"><strong>01</strong> Collect evidence <span class="hero-arrow">→</span>'
        '<strong>02</strong> Diagnose <span class="hero-arrow">→</span><strong>03</strong> Review &amp; export</div>'
        '</div></div>', unsafe_allow_html=True)
    facts([(str(len(LABELS)).zfill(2), "Available tools"),
           (str(len(SAMPLES)).zfill(2), "Included demo cases"),
           (str(len(st.session_state.runs)).zfill(2), "Session investigations")])
    a, b = st.columns([1.2, 1], gap="medium")
    with a:
        with st.container(border=True):
            section("01", "Investigation inputs", "Choose a safe demonstration or provide authorized project evidence.")
            mode = st.selectbox("Execution mode", ["Offline demo (no key)", "Gemini agent (real tool selection)"])
            source = "Example incident" if mode.startswith("Offline") else st.selectbox("Data source", ["Example incident", "Your public project"])
            title = st.selectbox("Example incident", list(SAMPLES), disabled=source != "Example incident")
            if source == "Example incident":
                case = SAMPLES[title]
                st.markdown('<div class="fixture-note"><b>Fixture evidence.</b> Included illustrative incident — the repository and endpoint are not live.</div>',
                            unsafe_allow_html=True)
                st.markdown('<div class="input-meta"><span><strong>Repository</strong>' +
                            escape(case.repo) + '</span>' +
                            ('<span><strong>Endpoint</strong>' + escape(case.endpoint) + '</span>' if case.endpoint else '') +
                            '</div>', unsafe_allow_html=True)
                st.code(case.log, language="text")
            else:
                st.markdown('<div class="live-note"><b>Live input mode.</b> Public repositories and supported public health URLs only. Remove sensitive information from logs.</div>',
                            unsafe_allow_html=True)
                repo = st.text_input("Public GitHub repository", placeholder="owner/project")
                endpoint = st.text_input("Health endpoint (optional)", placeholder="https://your-app.streamlit.app/_stcore/health")
                up = st.file_uploader("Upload error log (.txt / .log)", type=["txt", "log"])
                log = st.text_area("Or paste the error log", height=130, placeholder="Paste a sanitized traceback or error message")
                if up:
                    if up.size > 100_000:
                        st.error("Log file exceeds 100 KB.")
                        log = ""
                    else:
                        log = up.getvalue().decode("utf-8", "replace")
                question = st.text_input("Investigation objective", value="Find the root cause and suggest a fix.")
                case = Case("Custom investigation", log, repo, endpoint, question=question)
            key = ""
            model = MODEL
            if mode.startswith("Gemini"):
                key = st.text_input("Gemini API key", type="password", help="Your key is used only in the current session.")
                model = st.text_input("Gemini model", value=MODEL)
                st.caption("Gemini receives sanitized log and relevant repository evidence. Do not submit confidential logs, credentials, or customer data.")
                consent = st.checkbox("I have permission to inspect these inputs and send relevant sanitized evidence to Gemini.")
            else:
                consent = True
                st.caption("No API key or external model call. Uses a deterministic fixture workflow, not an AI model run.")
            submit = st.button("▶  Run diagnosis", type="primary", use_container_width=True)
    with b:
        with st.container(border=True):
            section("02", "Agent activity", "Evidence timeline")
            previous = st.session_state.active
            header = st.empty()
            if previous:
                header.markdown('<div class="last-session">Last executed: <strong>' +
                                escape(previous.case) + '</strong> · ' + escape(previous.mode) + '</div>',
                                unsafe_allow_html=True)
            else:
                header.caption("No investigation run yet.")
            live = st.empty()
            live.markdown(trace_html(previous.trace if previous else []), unsafe_allow_html=True)
            st.caption("Each item is generated from an actual tool invocation, not pre-rendered progress.")
            if previous:
                status = "Report prepared" if previous.success else "Investigation incomplete"
                st.markdown("**" + status + "**")
            else:
                st.markdown('<div class="guide-note"><b>What happens next?</b> Select an incident, run the investigation, '
                            'then open the tool evidence and download the assessment. Demo and live results are labeled separately.</div>',
                            unsafe_allow_html=True)

    if submit:
        error = None
        if mode.startswith("Gemini") and (not key.strip() or not consent):
            error = "Enter your Gemini key and confirm permission."
        elif source == "Your public project" and not (case.log.strip() or case.repo.strip() or case.endpoint.strip()):
            error = "Provide at least one input."
        elif source == "Your public project" and len(case.log) > 40_000:
            error = "Paste no more than 40,000 characters of relevant logs."
        if not error and source == "Your public project" and case.repo.strip():
            try:
                case.repo = normalize_repo(case.repo)
            except ValueError as e:
                error = str(e)
        if error:
            st.error(error)
        else:
            st.session_state.active = None
            header.markdown('<div class="last-session">Executing: <strong>' + escape(case.title) + '</strong></div>',
                            unsafe_allow_html=True)
            live.markdown(trace_html([]), unsafe_allow_html=True)
            events = []

            def update(t):
                events.append(t)
                live.markdown(trace_html(events), unsafe_allow_html=True)

            with st.spinner("Investigating…"):
                try:
                    r = run_demo(case, update) if mode.startswith("Offline") else run_agent(case, Gemini(key, model), update)
                    st.session_state.active = r
                    st.session_state.runs.append(r)
                    st.session_state.runs = st.session_state.runs[-15:]
                    st.rerun()
                except Exception as ex:
                    safe_message = redact(str(ex))[:500]
                    if key:
                        safe_message = safe_message.replace(key, "[REDACTED]")
                    st.error(safe_message)
    if st.session_state.active:
        st.divider()
        section("03", "Investigation result", "Review the latest executed case before making changes.")
        show_result(st.session_state.active)
elif page in ("History", "Reports"):
    section("↺" if page == "History" else "↓", page,
            "Server session memory only. No durable history database; the session may reset.")
    runs = st.session_state.runs
    facts([(len(runs), "Investigations"), (sum(r.success for r in runs), "Reports prepared"),
           (sum(len(r.files) for r in runs), "File proposals")])
    if not runs:
        st.info("Run your first investigation to see it here.")
    else:
        for ix, r in reversed(list(enumerate(runs))):
            with st.expander(f"{r.case} · {r.mode} · " + ("Complete" if r.success else "Incomplete")):
                show_result(r, "h" + str(ix))
        if st.button("Clear session history"):
            st.session_state.runs = []
            st.session_state.active = None
            st.rerun()
else:
    section("⚙", "Settings and safety", "Transparent boundaries for a read-only engineering assistant.")
    a, b = st.columns(2, gap="medium")
    with a:
        with st.container(border=True):
            st.subheader("Execution modes")
            st.write("Offline demo is a deterministic fixture demonstration, not an AI model run. Choose Gemini agent for genuine model-driven tool selection.")
            st.caption("Default model (editable on the investigation page)")
            st.code(MODEL, language="text")
        with st.container(border=True):
            st.subheader("Input access")
            st.write("Public GitHub only; no repository tokens. Health requests are limited to supported public hosting domains and standard health paths.")
    with b:
        with st.container(border=True):
            st.subheader("Review-only proposed files")
            st.write("Preview and download only. Review before use. The agent never runs generated code or changes a repository.")
        with st.container(border=True):
            st.subheader("Privacy and redaction")
            st.write("Session-memory results. Automated redaction is best-effort; remove all secrets and personal data before submission. Live model mode sends relevant sanitized evidence to Gemini only after consent.")
    st.markdown('<div class="guide-note"><b>Validation reminder:</b> proposed changes are not applied or tested automatically. Review the evidence and validate fixes in your development environment.</div>',
                unsafe_allow_html=True)
st.markdown('<div class="footer">DeployFix AI · Evidence-first software engineering · Created by Shehryar Ali</div>',
            unsafe_allow_html=True)
