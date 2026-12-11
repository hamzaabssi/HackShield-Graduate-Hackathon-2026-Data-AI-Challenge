import sys
import json
from pathlib import Path

import streamlit as st
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUTPUT_DIR = ROOT / "data" / "output"
CLAIMS_FILE = ROOT / "data" / "synthetic-dataset" / "claims.json"
MODEL_PATH = ROOT / "models" / "best.pt"
DECISIONS_FILE = OUTPUT_DIR / "pipeline-decisions.json"

st.set_page_config(
    page_title="VeriClaim | AI Claims Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------- DATA ----------------------------

def load_json(path, default=None):
    try:
        with Path(path).open("r", encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return default


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False, default=str)


def load_decisions():
    data = st.session_state.get("pipeline_results")
    if data is None:
        data = load_json(DECISIONS_FILE, [])
    return {
        item.get("claim_id"): item
        for item in (data or [])
        if isinstance(item, dict) and item.get("claim_id")
    }


def humanize(value):
    return str(value or "Not available").replace("_", " ").title()


def citation_valid(value):
    return bool(value.get("valid", False)) if isinstance(value, dict) else bool(value)


def get_records():
    claims = load_json(CLAIMS_FILE, []) or []
    decisions = load_decisions()
    records = []

    for claim in claims:
        claim_id = claim.get("claim_id")
        if not claim_id:
            continue

        store = load_json(OUTPUT_DIR / f"{claim_id}-evidence.json", {}) or {}
        result = decisions.get(claim_id, {})
        decision = result.get("decision", {})
        fraud = store.get("fraud", {})

        records.append({
            "claim": claim,
            "id": claim_id,
            "store": store,
            "decision": decision,
            "citations_valid": result.get("citations_valid", {}),
            "evidence_count": len(store.get("evidences", [])),
            "fraud_score": float(fraud.get("score", 0) or 0),
            "fraud_signals": fraud.get("signals", []),
            "consistency": store.get("consistency", {}),
            "letter": OUTPUT_DIR / f"{claim_id}-decision-letter.txt",
        })
    return records


def risk_level(score):
    if score >= 0.6:
        return "HIGH"
    if score >= 0.3:
        return "MEDIUM"
    return "LOW"


def badge(value):
    key = str(value or "").lower()
    cls = "green" if key == "covered" or key == "consistent" else (
        "red" if key in ("not_covered", "fraud_review", "high", "inconsistent") else "amber"
    )
    return f'<span class="pill {cls}">{humanize(value).upper()}</span>'



def render_dark_table(rows):
    """Render fully styled dark HTML tables."""
    from html import escape

    if not rows:
        st.info("No records to display.")
        return

    columns = list(rows[0].keys())

    table_html = """
    <style>
    .vc-table-wrap {
        width: 100%;
        overflow-x: auto;
        border: 1px solid #303B58;
        border-radius: 12px;
        margin: 12px 0 20px 0;
        background: #111729;
    }
    table.vc-table {
        width: 100%;
        border-collapse: collapse;
        background: #111729;
        color: #E8ECFA;
        font-size: 14px;
    }
    .vc-table th {
        background: #1B2540 !important;
        color: #36D9F5 !important;
        padding: 13px 12px;
        text-align: left;
        font-weight: 700;
        border-bottom: 1px solid #394765;
        white-space: nowrap;
    }
    .vc-table td {
        background: #111729 !important;
        color: #DCE3F7 !important;
        padding: 12px;
        border-bottom: 1px solid #28334D;
        vertical-align: top;
    }
    .vc-table tr:nth-child(even) td {
        background: #151E33 !important;
    }
    .vc-table tr:hover td {
        background: #202C48 !important;
    }
    .vc-table tr:last-child td {
        border-bottom: none;
    }
    </style>
    <div class="vc-table-wrap">
    <table class="vc-table">
    <thead><tr>
    """

    for column in columns:
        table_html += f"<th>{escape(str(column))}</th>"

    table_html += "</tr></thead><tbody>"

    for row in rows:
        table_html += "<tr>"
        for column in columns:
            value = row.get(column, "—")

            if isinstance(value, float):
                value = f"{value:.6f}"

            if value is None:
                value = "—"

            table_html += f"<td>{escape(str(value))}</td>"

        table_html += "</tr>"

    table_html += "</tbody></table></div>"

    st.markdown(table_html, unsafe_allow_html=True)



# ---------------------------- STYLE ----------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root {
 --bg:#080B16; --panel:#111729; --panel2:#151D33; --line:rgba(148,163,184,.16);
 --text:#F4F6FF; --muted:#8D9AB8; --purple:#9B5CFF; --cyan:#36D9F5;
}
html,body,[class*="css"]{font-family:Inter,sans-serif}
.stApp{background:radial-gradient(circle at 78% 4%,rgba(109,59,219,.14),transparent 28%),radial-gradient(circle at 10% 35%,rgba(54,217,245,.06),transparent 25%),var(--bg);color:var(--text)}
.block-container{max-width:1580px;padding-top:1.8rem;padding-bottom:3rem}
[data-testid="stHeader"]{background:rgba(8,11,22,.88)}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0D1222,#090D19);border-right:1px solid rgba(155,92,255,.25)}
[data-testid="stSidebar"] *{color:#E8ECFA}
h1,h2,h3,h4{color:#F5F6FF!important;letter-spacing:-.03em}
p,label,.stMarkdown{color:#C8D0E5}
div[data-testid="stMetric"]{background:linear-gradient(145deg,#151D33,#0E1425);border:1px solid var(--line);border-radius:16px;padding:18px 20px;box-shadow:0 10px 35px rgba(0,0,0,.16)}
div[data-testid="stMetric"] label{color:#9AA8C7!important;font-size:.7rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
div[data-testid="stMetric"] [data-testid="stMetricValue"]{color:white!important;font-weight:800}
.vc-brand{padding:10px 8px 24px;border-bottom:1px solid var(--line);margin-bottom:22px}
.vc-logo{display:flex;align-items:center;gap:10px;font-size:1.45rem;font-weight:800;color:white}
.vc-shield{display:inline-flex;width:38px;height:38px;align-items:center;justify-content:center;border-radius:12px;background:linear-gradient(135deg,#8D4DFF,#36D9F5);box-shadow:0 0 22px rgba(155,92,255,.4);font-size:21px}
.vc-sub{color:#8290B2;font-size:.62rem;letter-spacing:.2em;margin:7px 0 0 49px}
.eyebrow{color:var(--cyan);font-size:.67rem;font-weight:800;letter-spacing:.18em;text-transform:uppercase}
.hero-title{font-size:2.1rem;line-height:1.15;font-weight:800;color:white;margin:5px 0}
.hero-sub{color:var(--muted);font-size:.9rem}
.panel{background:linear-gradient(145deg,rgba(20,28,49,.97),rgba(13,19,35,.98));border:1px solid var(--line);border-radius:16px;padding:19px;box-shadow:0 12px 36px rgba(0,0,0,.13)}
.panel-title{color:#F4F6FF;font-size:.95rem;font-weight:700;margin-bottom:12px}
.pill{display:inline-block;padding:5px 10px;border-radius:99px;font-size:.65rem;font-weight:800;letter-spacing:.04em}
.green{color:#5CE3B2;background:rgba(53,211,154,.12);border:1px solid rgba(53,211,154,.25)}
.amber{color:#FFD16B;background:rgba(245,185,66,.12);border:1px solid rgba(245,185,66,.25)}
.red{color:#FF8296;background:rgba(255,93,120,.12);border:1px solid rgba(255,93,120,.25)}
.pipeline-step{display:flex;gap:12px;align-items:center;padding:11px;margin:7px 0;background:rgba(255,255,255,.025);border:1px solid var(--line);border-radius:11px}
.pipeline-num{color:#A97AFF;font-weight:800}
.pipeline-name{color:#DCE3F7;font-weight:600;font-size:.82rem}
.glow-line{height:1px;background:linear-gradient(90deg,transparent,rgba(155,92,255,.7),rgba(54,217,245,.4),transparent);margin:18px 0}
div.stButton>button{background:linear-gradient(100deg,#7542D8,#9B5CFF);color:white;border:1px solid rgba(193,158,255,.25);border-radius:10px;min-height:43px;font-weight:700;box-shadow:0 5px 22px rgba(117,66,216,.2)}
div.stButton>button:hover{border-color:#B58BFF;color:white;box-shadow:0 0 24px rgba(155,92,255,.35)}
[data-testid="stExpander"]{background:rgba(17,23,41,.72);border:1px solid var(--line);border-radius:12px}
.stSelectbox>div>div,.stTextInput>div>div{background:#111729;color:#F4F6FF;border-color:var(--line)}
.stProgress>div>div>div>div{background:linear-gradient(90deg,#7542D8,#36D9F5)}
hr{border-color:var(--line)}
footer,#MainMenu{visibility:hidden}
</style>
""", unsafe_allow_html=True)


# ---------------------------- NAVIGATION ----------------------------

with st.sidebar:
    st.markdown("""
    <div class="vc-brand">
      <div class="vc-logo"><span class="vc-shield">⬡</span><span>VeriClaim</span></div>
      <div class="vc-sub">AI INSURANCE INTELLIGENCE</div>
    </div>
    <div class="eyebrow">WORKSPACE</div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigation",
        ["Dashboard", "Run Analysis", "Claims", "Evidence Review", "Reports"],
        label_visibility="collapsed",
    )

    st.markdown('<div class="glow-line"></div><div class="eyebrow">SYSTEM STATUS</div>', unsafe_allow_html=True)
    model_ok = MODEL_PATH.is_file()
    st.markdown(
        f'<p><span class="pill {"green" if model_ok else "amber"}">'
        f'{"YOLO MODEL AVAILABLE" if model_ok else "YOLO MODEL NOT FOUND"}</span></p>',
        unsafe_allow_html=True,
    )
    st.caption("HackShield 2026 · Prototype 1.0")


def header(title, subtitle, section="VERICLAIM INTELLIGENCE"):
    st.markdown(
        f'<div class="eyebrow">{section}</div><div class="hero-title">{title}</div>'
        f'<div class="hero-sub">{subtitle}</div>',
        unsafe_allow_html=True,
    )


records = get_records()
by_id = {r["id"]: r for r in records}


# ---------------------------- DASHBOARD ----------------------------

if page == "Dashboard":
    header("Claims Intelligence Dashboard",
           "Real-time overview of automobile claims, AI decisions and fraud indicators.")
    total = len(records)
    processed = sum(bool(r["decision"]) for r in records)
    pending = sum(r["decision"].get("route") in ("human_review", "fraud_review") for r in records)
    alerts = sum(r["fraud_score"] >= .3 for r in records)

    st.write("")
    cols = st.columns(4)
    for col, (label, value, help_text) in zip(cols, [
        ("TOTAL CLAIMS", total, "Claims in the current dataset"),
        ("PROCESSED", processed, "Claims with final decisions"),
        ("PENDING REVIEW", pending, "Human or fraud investigation"),
        ("FRAUD ALERTS", alerts, "Fraud score at or above 0.30"),
    ]):
        col.metric(label, value, help=help_text)

    st.write("")
    left, right = st.columns([1.65, 1])
    with left:
        st.markdown('<div class="panel-title">RECENT CLAIMS</div>', unsafe_allow_html=True)
        rows = []
        for r in records:
            d = r["decision"]
            rows.append({
                "Claim ID": r["id"],
                "Coverage": humanize(d.get("coverage_decision")),
                "Route": humanize(d.get("route")),
                "Fraud Score": f'{r["fraud_score"]:.3f}',
                "Evidence": r["evidence_count"],
                "Citations": "VALID" if citation_valid(r["citations_valid"]) else "CHECK",
            })
        if rows:
            render_dark_table(rows)
        else:
            st.info("No claim records found. Run the pipeline first.")

    with right:
        st.markdown('<div class="panel-title">AI PROCESSING PIPELINE</div>', unsafe_allow_html=True)
        for n, name in enumerate([
            "Claim form analysis", "Vehicle damage detection",
            "Repair document intelligence", "Contract retrieval (RAG)",
            "Fraud risk analysis", "Consistency audit",
            "Decision and citation validation",
        ], 1):
            st.markdown(
                f'<div class="pipeline-step"><span class="pipeline-num">{n:02}</span>'
                f'<span class="pipeline-name">{name}</span></div>',
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    with a:
        st.markdown('<div class="panel-title">COVERAGE DISTRIBUTION</div>', unsafe_allow_html=True)
        counts = {}
        for r in records:
            label = humanize(r["decision"].get("coverage_decision"))
            counts[label] = counts.get(label, 0) + 1
        if counts:
            st.bar_chart(counts, color="#9B5CFF")
    with b:
        st.markdown('<div class="panel-title">FRAUD RISK BY CLAIM</div>', unsafe_allow_html=True)
        risk = {r["id"].replace("CLM-SYN-", ""): r["fraud_score"] for r in records}
        if risk:
            st.bar_chart(risk, color="#36D9F5")


# ---------------------------- RUN ANALYSIS ----------------------------

elif page == "Run Analysis":
    header("Run AI Analysis",
           "Execute the existing VeriClaim pipeline against the synthetic claims dataset.",
           "AI EXECUTION CENTER")
    claims = load_json(CLAIMS_FILE, []) or []
    st.write("")
    c1, c2 = st.columns(2)
    c1.metric("Claims queued", len(claims))
    c2.markdown(
        f'<div class="panel"><div class="panel-title">MODEL STATUS</div>'
        f'<span class="pill {"green" if MODEL_PATH.is_file() else "amber"}">'
        f'{"YOLO MODEL AVAILABLE" if MODEL_PATH.is_file() else "YOLO MODEL NOT FOUND"}</span></div>',
        unsafe_allow_html=True,
    )
    st.write("")
    st.markdown('<div class="panel-title">FULL CLAIM PROCESSING</div>', unsafe_allow_html=True)
    st.write("Runs image analysis, repair-estimate extraction, evidence generation, contract reasoning, fraud analysis, consistency checks and decision validation.")
    if not CLAIMS_FILE.exists():
        st.error("Synthetic claims file not found.")
    if st.button("⚡ EXECUTE FULL AI PIPELINE", type="primary",
                 use_container_width=True, disabled=not CLAIMS_FILE.exists()):
        try:
            with st.spinner("VeriClaim is analyzing the claims..."):
                # Existing backend pipeline is intentionally unchanged.
                from vericlaim.reasoning.pipeline import run_pipeline
                results = run_pipeline()
                st.session_state.pipeline_results = results
                save_json(DECISIONS_FILE, results)
            st.success(f"Pipeline completed. {len(results)} claim results saved.")
            st.rerun()
        except Exception as exc:
            st.error(f"Pipeline execution failed: {exc}")
            st.exception(exc)

    saved = st.session_state.get("pipeline_results")
    if saved is None:
        saved = load_json(DECISIONS_FILE, [])
    if saved:
        st.markdown('<div class="glow-line"></div><div class="panel-title">LATEST EXECUTION RESULTS</div>', unsafe_allow_html=True)
        for item in saved:
            d = item.get("decision", {})
            with st.expander(f'{item.get("claim_id")} · {humanize(d.get("coverage_decision"))}'):
                x, y, z = st.columns(3)
                x.metric("Coverage", humanize(d.get("coverage_decision")))
                y.metric("Route", humanize(d.get("route")))
                z.metric("Citations", "VALID" if citation_valid(item.get("citations_valid")) else "CHECK")
                st.write("**Decision reasons**")
                for reason in d.get("reasons", []):
                    st.write(f"• {reason}")
                st.write("**Contract citations:**", ", ".join(d.get("citations", [])) or "None")


# ---------------------------- CLAIMS ----------------------------

elif page == "Claims":
    header("Claims Management",
           "Browse the claim portfolio and inspect processing outcomes.",
           "CLAIM OPERATIONS")
    if not records:
        st.info("No claims available.")
    for r in records:
        d = r["decision"]
        with st.expander(f'{r["id"]} · {humanize(d.get("coverage_decision"))}'):
            claim = r["claim"]
            incident = claim.get("incident", {})
            x, y, z = st.columns(3)
            x.metric("Declared amount", f'€{float(claim.get("estimated_amount_eur", 0) or 0):,.2f}')
            y.metric("Fraud score", f'{r["fraud_score"]:.3f}')
            z.metric("Evidence records", r["evidence_count"])
            st.markdown("### Incident information")
            st.markdown(f'**Description:** {incident.get("description", "Not provided")}')
            a, b = st.columns(2)
            with a:
                st.markdown(f'**Incident date:** {incident.get("date", "Not provided")}')
                st.markdown(f'**Incident type:** {humanize(incident.get("type"))}')
            with b:
                st.markdown(f'**Policy ID:** {claim.get("policy_id", "Not provided")}')
                st.markdown(f'**Route:** {humanize(d.get("route"))}')
            st.markdown("### Coverage decision")
            st.markdown(badge(d.get("coverage_decision")), unsafe_allow_html=True)
            st.markdown("### Decision reasons")
            reasons = d.get("reasons", [])
            if reasons:
                for reason in reasons:
                    st.markdown(f"- {reason}")
            else:
                st.info("No decision reasons available yet. Run the pipeline first.")


# ---------------------------- EVIDENCE REVIEW ----------------------------

elif page == "Evidence Review":
    header("Evidence Intelligence",
           "Inspect extracted evidence, fraud signals, consistency findings and decision traceability.",
           "EVIDENCE EXPLORER")
    if not records:
        st.info("No evidence stores found. Run the pipeline first.")
    else:
        selected = st.selectbox("Select claim", [r["id"] for r in records])
        r = by_id[selected]
        store, d = r["store"], r["decision"]
        fraud = store.get("fraud", {})
        score = float(fraud.get("score", 0) or 0)

        st.write("")
        cols = st.columns(4)
        cols[0].metric("Evidence records", r["evidence_count"])
        cols[1].metric("Fraud score", f"{score:.3f}")
        cols[2].metric("Risk level", risk_level(score))
        cols[3].metric("Citations", "VALID" if citation_valid(r["citations_valid"]) else "CHECK")

        tab1, tab2, tab3, tab4 = st.tabs([
            "Evidence Store", "Fraud Analysis", "Consistency Audit", "Final Decision"
        ])
        with tab1:
            evidences = store.get("evidences", [])
            if evidences:
                table = []
                for ev in evidences:
                    attrs = ev.get("attributes", {}) or {}
                    table.append({
                        "Evidence ID": ev.get("evidence_id"),
                        "Source": humanize(ev.get("source_type")),
                        "Confidence": ev.get("confidence"),
                        "Description": ev.get("claim"),
                        "Zone": attrs.get("zone", attrs.get("detected_zone", "—")),
                    })
                render_dark_table(table)
                with st.expander("Inspect raw EvidenceStore JSON"):
                    st.json(store)
            else:
                st.warning("No evidence records in this store.")
        with tab2:
            st.markdown('<div class="panel-title">FRAUD RISK PROFILE</div>', unsafe_allow_html=True)
            st.progress(max(0.0, min(1.0, score)))
            st.markdown(badge(risk_level(score)), unsafe_allow_html=True)
            if fraud.get("signals"):
                for signal in fraud["signals"]:
                    st.warning(str(signal))
            else:
                st.success("No fraud signals recorded.")
        with tab3:
            consistency = store.get("consistency", {})
            st.markdown(badge(consistency.get("status", "unknown")), unsafe_allow_html=True)
            issues = consistency.get("issues", [])
            if issues:
                for issue in issues:
                    st.warning(str(issue))
            else:
                st.success("No consistency issues recorded.")
        with tab4:
            if d:
                a, b, c = st.columns(3)
                a.metric("Coverage", humanize(d.get("coverage_decision")))
                b.metric("Route", humanize(d.get("route")))
                amount = d.get("eligible_amount_eur")
                c.metric("Eligible amount", f"€{amount:,.2f}" if amount is not None else "—")
                st.write("**Decision reasons**")
                for reason in d.get("reasons", []):
                    st.write(f"• {reason}")
                st.write("**Contract citations**")
                for citation in d.get("citations", []):
                    st.markdown(f"- `{citation}`")
                if citation_valid(r["citations_valid"]):
                    st.success("Citation validation passed.")
                else:
                    st.error("Citation validation needs attention.")
            else:
                st.info("No final decision available.")
        st.write("")
        x, y = st.columns(2)
        x.download_button("⬇ Download EvidenceStore JSON",
                          json.dumps(store, indent=4, ensure_ascii=False),
                          file_name=f"{selected}-evidence.json",
                          mime="application/json", use_container_width=True)
        if r["letter"].exists():
            y.download_button("⬇ Download Decision Letter",
                              r["letter"].read_bytes(),
                              file_name=r["letter"].name,
                              mime="text/plain", use_container_width=True)
        else:
            y.button("Decision letter unavailable", disabled=True, use_container_width=True)


# ---------------------------- REPORTS ----------------------------

elif page == "Reports":
    header("Risk & Decision Reports",
           "Summary of claim outcomes, fraud exposure and decision validation.",
           "ANALYTICS & REPORTING")
    if not records:
        st.info("Reports will appear after claims are processed.")
    else:
        coverage, routes = {}, {}
        for r in records:
            cov = humanize(r["decision"].get("coverage_decision"))
            route = humanize(r["decision"].get("route"))
            coverage[cov] = coverage.get(cov, 0) + 1
            routes[route] = routes.get(route, 0) + 1
        avg = sum(r["fraud_score"] for r in records) / len(records)
        a, b, c = st.columns(3)
        a.metric("Average fraud score", f"{avg:.3f}")
        b.metric("Processed claims", sum(bool(r["decision"]) for r in records))
        c.metric("Valid citations", f'{sum(citation_valid(r["citations_valid"]) for r in records)}/{len(records)}')
        x, y = st.columns(2)
        with x:
            st.markdown('<div class="panel-title">COVERAGE OUTCOMES</div>', unsafe_allow_html=True)
            st.bar_chart(coverage, color="#9B5CFF")
        with y:
            st.markdown('<div class="panel-title">PROCESSING ROUTES</div>', unsafe_allow_html=True)
            st.bar_chart(routes, color="#36D9F5")
        rows = [{
            "Claim ID": r["id"],
            "Coverage": humanize(r["decision"].get("coverage_decision")),
            "Route": humanize(r["decision"].get("route")),
            "Fraud Score": round(r["fraud_score"], 3),
            "Evidence": r["evidence_count"],
            "Citations Valid": citation_valid(r["citations_valid"]),
        } for r in records]
        render_dark_table(rows)
        csv = "Claim ID,Coverage,Route,Fraud Score,Evidence,Citations Valid\n"
        for row in rows:
            csv += ",".join(str(row[k]) for k in row) + "\n"
        st.download_button("⬇ Export report as CSV", csv,
                           file_name="vericlaim-report.csv", mime="text/csv")


# ---------------------------- FOOTER ----------------------------

st.markdown('<div class="glow-line"></div>', unsafe_allow_html=True)
st.markdown(
    '<div style="text-align:center;color:#667493;font-size:.68rem;letter-spacing:.1em;">'
    'VERICLAIM · AI-POWERED INSURANCE CLAIM INTELLIGENCE · HACKSHIELD 2026'
    '</div>',
    unsafe_allow_html=True,
)
