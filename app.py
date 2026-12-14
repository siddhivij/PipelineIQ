import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import json
import re

ANALYSIS_DATE = pd.Timestamp("2026-11-11")
VALID_STAGES = {"new", "qualified", "discovery", "proposal", "negotiation", "closed won", "closed lost"}

st.set_page_config(
    page_title="PipelineIQ | Revenue workspace",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root {
  --ink:#17243A; --muted:#718096; --line:#E7ECF2; --panel:#FFFFFF;
  --canvas:#F3F6FA; --navy:#101F33; --teal:#0D9488; --blue:#3977D5; --violet:#6D5CE8;
}
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:linear-gradient(180deg,#F7F9FC 0%,#F1F5F9 100%); color:var(--ink); }
.block-container { max-width:1480px; padding-top:1.7rem; padding-bottom:3rem; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; color:var(--ink); letter-spacing:-.035em; }
h1 { font-size:2.25rem !important; font-weight:800 !important; }
h2 { font-size:1.35rem !important; font-weight:750 !important; }
h3 { font-size:1.05rem !important; font-weight:700 !important; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#101F33 0%,#172F49 100%); border-right:1px solid #243B55; }
[data-testid="stSidebar"] * { color:#E8EEF7 !important; }
[data-testid="stSidebar"] [data-testid="stFileUploader"] { background:#20344F; border:1px dashed #526982; border-radius:12px; padding:10px; }
[data-testid="stSidebar"] .stButton button { background:#0D9488; border:0; color:white !important; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#FFFFFF 0%,#FBFCFE 100%); border:1px solid #E5EBF2; padding:19px 20px; border-radius:17px; box-shadow:0 7px 22px rgba(20,36,59,.045); transition:transform .18s ease, box-shadow .18s ease; }
[data-testid="stMetric"]:hover { transform:translateY(-2px); box-shadow:0 12px 26px rgba(20,36,59,.08); }
[data-testid="stMetricLabel"] { color:#718096 !important; font-weight:600; font-size:.82rem; }
[data-testid="stMetricValue"] { color:#17243A !important; font-family:'Manrope',sans-serif; font-weight:800; }
[data-testid="stMetricDelta"] { font-size:.75rem; }
div[data-testid="stTabs"] button { font-weight:700; }
div[data-testid="stTabs"] button[aria-selected="true"] { color:#0D9488; border-bottom-color:#0D9488; }
.stButton button, .stDownloadButton button { border-radius:10px; font-weight:700; }
.stDownloadButton button { border:1px solid #D8E1EB; background:#fff; color:#17243A; }
.stDownloadButton button:hover { border-color:#0D9488; color:#0D9488; }
div[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
div[data-testid="stAlert"] { border-radius:12px; }
hr { border-color:var(--line); }
.brand-lockup { display:flex; align-items:center; gap:12px; margin-bottom:1.2rem; }
.brand-mark { width:44px;height:44px;border-radius:13px;background:linear-gradient(135deg,#0D9488,#3977D5);display:flex;align-items:center;justify-content:center;color:white;font-size:22px;font-weight:800;box-shadow:0 6px 18px rgba(13,148,136,.22); }
.eyebrow { text-transform:uppercase; letter-spacing:.13em; color:#0D9488; font-size:.72rem; font-weight:800; }
.subtle { color:#718096; font-size:.92rem; }
.hero { background:radial-gradient(circle at 88% 12%,rgba(42,190,171,.30),transparent 28%),linear-gradient(115deg,#101F33 0%,#1D3B5A 62%,#176C70 100%); color:white; padding:29px 32px; border-radius:21px; margin:8px 0 24px 0; box-shadow:0 16px 36px rgba(20,36,59,.15); border:1px solid rgba(255,255,255,.08); }
.hero h2 { color:white !important; margin:0 0 6px 0; font-size:1.45rem !important; }
.hero p { color:#D7E4F1; margin:0; }
.pill { display:inline-block; padding:5px 10px; border-radius:99px; font-size:.74rem; font-weight:700; background:#E7F6F4; color:#087E75; }
.section-note { color:#718096; font-size:.83rem; margin-top:-8px; margin-bottom:12px; }
.insight-card { background:#fff; border:1px solid #E5EBF2; border-radius:16px; padding:18px 20px; margin:8px 0; box-shadow:0 5px 16px rgba(20,36,59,.035); }
.insight-kicker { color:#0D9488; font-size:.72rem; text-transform:uppercase; letter-spacing:.12em; font-weight:800; margin-bottom:6px; }
.insight-title { color:#17243A; font-family:Manrope,sans-serif; font-weight:800; font-size:1.02rem; margin-bottom:6px; }
.insight-copy { color:#59697D; font-size:.9rem; line-height:1.55; }
[data-testid="stButton"] button[kind="primary"] { background:linear-gradient(100deg,#0D9488,#167D91); border:0; color:white; box-shadow:0 5px 14px rgba(13,148,136,.2); }
</style>
""", unsafe_allow_html=True)

def money(value):
    return f"₹{value:,.0f}"

def read_and_prepare(raw):
    required = [
        "opportunity_id", "company_name", "industry", "sales_owner",
        "deal_value", "stage", "created_date", "last_activity_date",
        "next_follow_up_date", "expected_close_date", "outcome", "loss_reason"
    ]
    missing = [c for c in required if c not in raw.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    crm = raw.copy()
    crm["deal_value_num"] = pd.to_numeric(crm["deal_value"], errors="coerce")
    for col in ["created_date", "last_activity_date", "next_follow_up_date", "expected_close_date"]:
        crm[col + "_dt"] = pd.to_datetime(crm[col], errors="coerce")

    outcome_open = crm["outcome"].astype(str).str.strip().str.lower().eq("open")
    crm["days_since_activity"] = (ANALYSIS_DATE - crm["last_activity_date_dt"]).dt.days
    crm["days_to_close"] = (crm["expected_close_date_dt"] - ANALYSIS_DATE).dt.days
    crm["overdue_follow_up_calc"] = (
        crm["next_follow_up_date_dt"].notna()
        & (crm["next_follow_up_date_dt"] < ANALYSIS_DATE)
        & outcome_open
    )
    crm["stalled_opportunity_calc"] = crm["days_since_activity"].gt(14) & outcome_open
    crm["approaching_close_calc"] = crm["days_to_close"].between(0, 7, inclusive="both") & outcome_open

    issues = []
    for _, row in crm.iterrows():
        reasons = []
        created, activity = row["created_date_dt"], row["last_activity_date_dt"]
        outcome = str(row["outcome"]).strip().lower()
        loss_reason = row["loss_reason"]
        stage = str(row["stage"]).strip().lower()

        if pd.isna(created): reasons.append("Missing or invalid creation date")
        if pd.isna(activity): reasons.append("Missing or invalid last activity date")
        if pd.notna(created) and pd.notna(activity) and activity < created:
            reasons.append("Last activity date precedes creation date")
        if pd.isna(row["deal_value_num"]) or row["deal_value_num"] < 0:
            reasons.append("Missing or invalid deal value")
        if outcome == "open" and pd.notna(loss_reason) and str(loss_reason).strip():
            reasons.append("Open opportunity has a loss reason")
        if pd.isna(row["sales_owner"]) or not str(row["sales_owner"]).strip():
            reasons.append("Missing sales owner")
        if pd.isna(row["industry"]) or not str(row["industry"]).strip():
            reasons.append("Missing industry")
        if stage not in VALID_STAGES:
            reasons.append("Unrecognised stage")
        if reasons:
            critical = any(x in reasons for x in [
                "Missing or invalid creation date", "Missing or invalid last activity date",
                "Last activity date precedes creation date", "Missing or invalid deal value",
                "Open opportunity has a loss reason", "Unrecognised stage"
            ])
            issues.append({
                "opportunity_id": row["opportunity_id"],
                "quality_issues": "; ".join(reasons),
                "critical_hold": critical
            })

    quality = pd.DataFrame(issues, columns=["opportunity_id", "quality_issues", "critical_hold"])
    hold_ids = quality.loc[quality["critical_hold"], "opportunity_id"].tolist() if not quality.empty else []
    holds = crm[crm["opportunity_id"].isin(hold_ids)].copy()
    open_mask = crm["outcome"].astype(str).str.strip().str.lower().eq("open")
    eligible_open = crm[open_mask & ~crm["opportunity_id"].isin(hold_ids)].copy()

    missing_owner = eligible_open["sales_owner"].isna() | eligible_open["sales_owner"].astype(str).str.strip().eq("")
    unassigned = eligible_open[missing_owner].copy()
    queue = eligible_open[~missing_owner].copy()

    def urgency(row):
        overdue = bool(row["overdue_follow_up_calc"])
        stalled = bool(row["stalled_opportunity_calc"])
        closing = bool(row["approaching_close_calc"])
        if overdue and closing:
            return "High"
        if overdue or stalled or closing:
            return "Medium"
        return "Low"

    def action(row):
        if bool(row["overdue_follow_up_calc"]):
            return "Complete the overdue follow-up and record the customer's response."
        if bool(row["approaching_close_calc"]):
            return "Review deal readiness and confirm the next closing milestone."
        if bool(row["stalled_opportunity_calc"]):
            return "Review the last interaction and agree on a concrete next step."
        return "Continue planned engagement and monitor the opportunity."

    queue["urgency"] = queue.apply(urgency, axis=1)
    queue["recommended_action"] = queue.apply(action, axis=1)
    def evidence(row):
        flags = []
        if row["overdue_follow_up_calc"]: flags.append("Follow-up overdue")
        if row["stalled_opportunity_calc"]:
            days = row["days_since_activity"]
            flags.append(f"No activity for {int(days)} days" if pd.notna(days) else "Activity date unavailable")
        if row["approaching_close_calc"]: flags.append("Expected close within 7 days")
        return "; ".join(flags) if flags else "No active risk flag"
    queue["rule_evidence"] = queue.apply(evidence, axis=1)
    return crm, quality, holds, eligible_open, unassigned, queue

def build_insight_context(queue, eligible_open, holds, unassigned):
    owner_summary = queue.groupby("sales_owner").agg(
        open_deals=("opportunity_id", "count"),
        overdue=("overdue_follow_up_calc", "sum"),
        stalled=("stalled_opportunity_calc", "sum"),
        closing_within_7_days=("approaching_close_calc", "sum"),
        pipeline_value_inr=("deal_value_num", "sum"),
        highest_individual_deal_inr=("deal_value_num", "max"),
    ).reset_index().sort_values("sales_owner")
    high_priority = queue[queue["urgency"] == "High"].sort_values("deal_value_num", ascending=False)
    context = {
        "snapshot_date": str(ANALYSIS_DATE.date()),
        "eligible_open_opportunities": int(len(eligible_open)),
        "assigned_queue": int(len(queue)),
        "pipeline_value_inr": int(queue["deal_value_num"].clip(lower=0).sum()),
        "high_urgency": int((queue["urgency"] == "High").sum()),
        "medium_urgency": int((queue["urgency"] == "Medium").sum()),
        "low_urgency": int((queue["urgency"] == "Low").sum()),
        "overdue_followups": int(queue["overdue_follow_up_calc"].sum()),
        "stalled_opportunities": int(queue["stalled_opportunity_calc"].sum()),
        "closing_within_7_days": int(queue["approaching_close_calc"].sum()),
        "critical_data_holds": int(len(holds)),
        "unassigned_owner_review": int(len(unassigned)),
        # Include every assigned owner so any owner comparison is based on the full set.
        "owner_summary": owner_summary.to_dict(orient="records"),
        "high_priority_examples": high_priority[["opportunity_id", "sales_owner", "stage", "deal_value_num", "rule_evidence"]].head(6).to_dict(orient="records"),
    }
    return context


def rule_based_insights(context):
    items = []
    if context["high_urgency"]:
        items.append(("Immediate attention", f"{context['high_urgency']} opportunities meet the High urgency rule. Review these first, confirm the next customer commitment and update the CRM after each interaction."))
    if context["overdue_followups"]:
        items.append(("Follow-up backlog", f"{context['overdue_followups']} assigned open opportunities have an overdue follow-up. Consider assigning a daily follow-up block and reviewing completion with owners."))
    if context["stalled_opportunities"]:
        items.append(("Stalled pipeline", f"{context['stalled_opportunities']} opportunities have had no recorded activity for more than 14 days. Segment by owner and stage to distinguish genuine stalls from missing CRM updates."))
    if context["closing_within_7_days"]:
        items.append(("Near-term close review", f"{context['closing_within_7_days']} opportunities have an expected close date within seven days. Validate decision-maker access, procurement steps and the next dated milestone."))
    if context["critical_data_holds"] or context["unassigned_owner_review"]:
        items.append(("Data governance", f"{context['critical_data_holds']} critical records are held out of the action queue and {context['unassigned_owner_review']} open records need owner assignment. Resolve these before using the pipeline for management reporting."))
    if not items:
        items.append(("Pipeline hygiene", "No material operational risk flags were detected in the eligible action queue. Continue planned engagement and maintain complete next-step records."))
    return items



def build_deterministic_management_brief(context):
    """Create the displayed brief from Python-calculated facts only."""
    high = int(context["high_urgency"])
    overdue = int(context["overdue_followups"])
    stalled = int(context["stalled_opportunities"])
    closing = int(context["closing_within_7_days"])
    holds = int(context["critical_data_holds"])
    unassigned = int(context["unassigned_owner_review"])
    pipeline = int(context["pipeline_value_inr"])
    queue_count = int(context["assigned_queue"])
    avg_value = round(pipeline / queue_count) if queue_count else 0

    insights = []
    if high:
        insights.append((
            "Prioritise opportunities with overdue follow-ups and near-term close dates",
            f"{high} assigned open opportunities meet the High urgency rule: each has an overdue follow-up AND an expected close date within 0–7 days of {context['snapshot_date']}.",
            "Review these records first and confirm the next dated customer commitment with each owner.",
            "This is an operational flag, not a probability of winning or a guarantee of closing."
        ))
    if overdue:
        insights.append((
            "Review the overdue follow-up backlog",
            f"{overdue} assigned open opportunities have a next follow-up date earlier than {context['snapshot_date']}.",
            "Review the overdue list by owner, complete or reschedule each follow-up, and record the next step.",
            "These records may overlap with stalled or near-term close categories."
        ))
    if stalled:
        insights.append((
            "Review opportunities with no recent recorded activity",
            f"{stalled} assigned open opportunities have had no recorded activity for more than 14 days.",
            "Check the last recorded interaction and confirm whether a new activity or next step needs to be entered.",
            "Missing CRM updates can look like inactivity; the data does not establish why activity is absent."
        ))
    if closing:
        insights.append((
            "Validate opportunities approaching their expected close date",
            f"{closing} assigned open opportunities have an expected close date between {context['snapshot_date']} and 7 days after it.",
            "Confirm the next milestone and whether the expected close date remains current.",
            "An expected close date is a CRM field, not a confirmed closing outcome."
        ))
    if holds or unassigned:
        insightsights = (
            "Resolve data-quality holds and unassigned ownership",
            f"{holds} records are on critical data hold; {unassigned} eligible open opportunities have no assigned owner.",
            "Review the exception report, correct source records where appropriate, and assign an owner before including those records in the action queue.",
            "Held and unassigned records are excluded from the assigned commercial queue and its pipeline-value calculation."
        )
        insights.append(insightsights)
    if not insights:
        insights.append((
            "Maintain current pipeline hygiene",
            f"No operational risk flags were detected in the current context of {queue_count} assigned open opportunities.",
            "Continue planned engagement and keep activity dates and next steps current.",
            "This reflects the fixed snapshot and configured operating rules."
        ))

    lines = [
        "## Evidence-backed management brief",
        "",
        f"**Snapshot:** {context['snapshot_date']}  ",
        f"**Assigned open pipeline:** {money(pipeline)} across {queue_count} assigned opportunities  ",
        f"**Average assigned deal value:** {money(avg_value)}",
        ""
    ]
    for index, (heading, evidence, action, caveat) in enumerate(insights, 1):
        lines += [
            f"### {index}. {heading}",
            f"- **Evidence:** {evidence}",
            f"- **Recommended action:** {action}",
            f"- **Caveat:** {caveat}",
            ""
        ]

    owners = context.get("owner_summary", [])
    if owners:
        ranked = sorted(owners, key=lambda row: int(row.get("pipeline_value_inr", 0)), reverse=True)
        top_value = int(ranked[0].get("pipeline_value_inr", 0))
        tied = [row for row in ranked if int(row.get("pipeline_value_inr", 0)) == top_value]
        if top_value > 0:
            names = ", ".join(str(row["sales_owner"]) for row in tied)
            qualifier = "has" if len(tied) == 1 else "are tied for"
            lines += [
                f"**Owner-level metric:** {names} {qualifier} the largest assigned open pipeline value "
                f"({money(top_value)}) among {len(owners)} owners represented.",
                ""
            ]
    lines.append(
        "**Management note:** Advisory operational insights from a fixed synthetic CRM snapshot. "
        "Validate source records before acting. Pipeline value is not realised revenue, bookings, or a forecast."
    )
    return "\n".join(lines)


def build_ai_review_questions(context, model_name="qwen2.5:3b"):
    """Ollama may suggest neutral questions only; it cannot write metrics or findings."""
    categories = [
        label for label, count in [
            ("overdue follow-ups", context["overdue_followups"]),
            ("stalled opportunities", context["stalled_opportunities"]),
            ("near-term expected close dates", context["closing_within_7_days"]),
            ("critical data holds", context["critical_data_holds"]),
            ("unassigned ownership", context["unassigned_owner_review"]),
        ] if int(count) > 0
    ]
    prompt = (
        "Based only on these pipeline review categories: " + json.dumps(categories) +
        ". Return exactly three short, neutral questions for a sales manager to ask in a pipeline meeting. "
        "Do not include numbers, currency, names, claims, causes, performance judgements, or predictions. "
        "Return only a numbered list of questions."
    )
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": model_name, "prompt": prompt, "stream": False,
              "options": {"temperature": 0.1, "top_p": 0.7}},
        timeout=180,
    )
    response.raise_for_status()
    result = response.json().get("response", "").strip()
    if not result:
        raise ValueError("Ollama returned an empty response.")
    if re.search(r"₹|\$|\b\d+\b|%|\b(?:Aarav|Kabir|Meera)\b", result, flags=re.I):
        raise ValueError("Ollama returned numeric or owner-specific content; optional questions were skipped.")
    return result


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown('<div class="brand-lockup"><div class="brand-mark">P</div><div><div style="font-family:Manrope;font-size:1.2rem;font-weight:800;color:white">PipelineIQ</div><div style="font-size:.72rem;color:#B8C8D9">REVENUE WORKSPACE</div></div></div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("**DATA SOURCE**")
    uploaded = st.file_uploader("Upload CRM export", type=["csv"], help="Upload a CSV containing opportunity, owner, stage, value and date fields.")
    st.caption("Demo mode • Synthetic CRM records")
    st.markdown("---")
    st.markdown("**SNAPSHOT SETTINGS**")
    st.write("Analysis date")
    st.code("11 Nov 2026", language=None)
    st.caption("Risk thresholds: stalled >14 days • closing window 0–7 days")
    st.markdown("---")
    st.caption("PipelineIQ · Revenue intelligence")

# ---------- Landing state ----------
if uploaded is None:
    st.markdown('<div class="eyebrow">B2B SALES INTELLIGENCE</div>', unsafe_allow_html=True)
    st.title("Turn pipeline data into the next best action.")
    st.markdown('<p class="subtle">A focused workspace for sales leaders to review pipeline health, spot execution risks and organise follow-up.</p>', unsafe_allow_html=True)
    st.markdown("""
    <div class="hero">
      <h2>Know where to focus today.</h2>
      <p>Upload a CRM export to generate an evidence-led sales action queue, pipeline overview and data-quality review.</p>
    </div>
    """, unsafe_allow_html=True)
    a, b, c = st.columns(3)
    with a:
        st.markdown("### 01 · Inspect")
        st.write("Validate opportunity records and separate critical data issues before they distort the view.")
    with b:
        st.markdown("### 02 · Prioritise")
        st.write("Review overdue follow-ups, stalled deals and opportunities approaching their expected close date.")
    with c:
        st.markdown("### 03 · Act")
        st.write("Filter an owner-based action queue and export the list for the sales team.")
    st.info("Start by uploading `pipelineiq_synthetic_crm_100.csv` in the left sidebar.")
    st.stop()

# ---------- Process data ----------
try:
    raw = pd.read_csv(uploaded)
    crm, quality, holds, eligible_open, unassigned, queue = read_and_prepare(raw)
except Exception as exc:
    st.error(f"Unable to process this file: {exc}")
    st.stop()

open_pipeline = queue["deal_value_num"].clip(lower=0).sum()
avg_deal = queue["deal_value_num"].mean() if len(queue) else 0
high_count = int((queue["urgency"] == "High").sum())
medium_count = int((queue["urgency"] == "Medium").sum())
low_count = int((queue["urgency"] == "Low").sum())
overdue_count = int(queue["overdue_follow_up_calc"].sum())
stalled_count = int(queue["stalled_opportunity_calc"].sum())
closing_count = int(queue["approaching_close_calc"].sum())

# ---------- Header ----------
header_left, header_right = st.columns([3, 1])
with header_left:
    st.markdown('<div class="eyebrow">SALES PERFORMANCE / PIPELINE HEALTH</div>', unsafe_allow_html=True)
    st.title("Pipeline overview")
    st.markdown('<p class="subtle">Your pipeline at a glance, with operational risks translated into a clear action queue.</p>', unsafe_allow_html=True)
with header_right:
    st.markdown("<div style='text-align:right;padding-top:14px'><span class='pill'>● DATA LOADED</span><div class='subtle' style='margin-top:8px'>Snapshot · 11 Nov 2026</div></div>", unsafe_allow_html=True)

st.markdown('<div class="hero"><h2>Pipeline health, made actionable.</h2><p>Recommendations are rules-based operational prompts — not win probabilities, revenue forecasts or automated CRM updates.</p></div>', unsafe_allow_html=True)

# KPI row
st.markdown("### Performance snapshot")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Open opportunities", f"{len(eligible_open):,}")
k2.metric("Assigned action queue", f"{len(queue):,}")
k3.metric("Open pipeline value", money(open_pipeline))
k4.metric("Average deal value", money(avg_deal))
k5, k6, k7, k8 = st.columns(4)
k5.metric("High urgency", f"{high_count:,}", help="Overdue follow-up AND expected close within 7 days.")
k6.metric("Overdue follow-ups", f"{overdue_count:,}")
k7.metric("Stalled opportunities", f"{stalled_count:,}")
k8.metric("Closing in 7 days", f"{closing_count:,}")

overview_tab, actions_tab, ai_tab, quality_tab, exports_tab = st.tabs([
    "◫  Overview", "◎  Action center", "✦  AI insights", "◇  Data quality", "⇩  Exports & methodology"
])

with overview_tab:
    st.markdown("### Pipeline composition")
    st.markdown('<div class="section-note">Stage distribution and operational urgency across eligible, assigned open opportunities.</div>', unsafe_allow_html=True)
    chart1, chart2 = st.columns([1.15, 1])
    with chart1:
        stage_summary = queue.groupby("stage", dropna=False).agg(
            opportunities=("opportunity_id", "count"),
            pipeline_value=("deal_value_num", "sum")
        ).reset_index().sort_values("pipeline_value", ascending=True)
        if not stage_summary.empty:
            fig_stage = px.bar(
                stage_summary, x="pipeline_value", y="stage", orientation="h",
                text="opportunities", color="pipeline_value",
                color_continuous_scale=["#B8D9D6", "#0D9488"],
                labels={"pipeline_value":"Pipeline value (₹)", "stage":"Stage", "opportunities":"Deals"},
            )
            fig_stage.update_layout(
                height=350, margin=dict(l=5,r=5,t=15,b=5), showlegend=False,
                coloraxis_showscale=False, paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)", font=dict(family="DM Sans",color="#526174"),
                xaxis=dict(showgrid=True,gridcolor="#E8EDF3",zeroline=False),
                yaxis=dict(showgrid=False)
            )
            st.plotly_chart(fig_stage, use_container_width=True, config={"displayModeBar":False})
        else:
            st.info("No eligible open opportunities to chart.")
    with chart2:
        urgency_summary = pd.DataFrame({"Urgency":["High","Medium","Low"],"Opportunities":[high_count,medium_count,low_count]})
        fig_urgency = px.pie(
            urgency_summary, names="Urgency", values="Opportunities", hole=.68,
            color="Urgency", color_discrete_map={"High":"#D95D5D","Medium":"#E6A23C","Low":"#0D9488"}
        )
        fig_urgency.update_traces(textposition="inside",textinfo="value+percent",marker=dict(line=dict(color="white",width=3)))
        fig_urgency.update_layout(
            height=350, margin=dict(l=5,r=5,t=15,b=5), paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans",color="#526174"), legend=dict(orientation="h",y=-.12)
        )
        st.plotly_chart(fig_urgency, use_container_width=True, config={"displayModeBar":False})
    st.markdown("### Stage breakdown")
    if not stage_summary.empty:
        stage_display = stage_summary.sort_values("pipeline_value", ascending=False).copy()
        stage_display["pipeline_value"] = stage_display["pipeline_value"].map(money)
        stage_display.columns = ["Stage","Opportunities","Pipeline value"]
        st.dataframe(stage_display, use_container_width=True, hide_index=True)
    st.caption("Open pipeline value reflects eligible assigned open opportunities only. It is not realised revenue or a forecast.")

with actions_tab:
    st.markdown("### Sales action center")
    st.markdown('<div class="section-note">Find the deals that need attention. Use filters to create a focused owner-level worklist.</div>', unsafe_allow_html=True)
    f1, f2, f3, f4 = st.columns([1,1.3,1.3,1.5])
    with f1:
        urgency_filter = st.multiselect("Urgency", ["High","Medium","Low"], default=["High","Medium","Low"])
    with f2:
        owner_options = sorted(queue["sales_owner"].dropna().astype(str).unique().tolist())
        owner_filter = st.multiselect("Sales owner", owner_options, default=owner_options)
    with f3:
        stage_options = sorted(queue["stage"].dropna().astype(str).unique().tolist())
        stage_filter = st.multiselect("Stage", stage_options, default=stage_options)
    with f4:
        search = st.text_input("Search opportunity", placeholder="ID or company name")
    filtered = queue[
        queue["urgency"].isin(urgency_filter)
        & queue["sales_owner"].astype(str).isin(owner_filter)
        & queue["stage"].astype(str).isin(stage_filter)
    ].copy()
    if search.strip():
        term = search.strip().lower()
        filtered = filtered[
            filtered["opportunity_id"].astype(str).str.lower().str.contains(term)
            | filtered["company_name"].astype(str).str.lower().str.contains(term)
        ]
    urgency_order = pd.Categorical(filtered["urgency"], categories=["High","Medium","Low"], ordered=True)
    filtered = filtered.assign(_urgency_order=urgency_order).sort_values(
        ["_urgency_order","days_to_close","deal_value_num"],
        ascending=[True,True,False], na_position="last"
    ).drop(columns="_urgency_order")
    st.markdown(f"**{len(filtered):,} opportunities** <span class='subtle'>match the selected filters</span>", unsafe_allow_html=True)
    display_cols = ["opportunity_id","company_name","sales_owner","stage","deal_value_num","urgency","rule_evidence","recommended_action"]
    view = filtered[display_cols].rename(columns={
        "opportunity_id":"Opportunity ID","company_name":"Company","sales_owner":"Owner",
        "stage":"Stage","deal_value_num":"Deal value (₹)","urgency":"Urgency",
        "rule_evidence":"Why it is flagged","recommended_action":"Recommended next action"
    })
    st.dataframe(
        view, use_container_width=True, hide_index=True, height=480,
        column_config={
            "Deal value (₹)": st.column_config.NumberColumn(format="₹%,.0f"),
            "Urgency": st.column_config.TextColumn(help="Transparent rules-based priority label."),
            "Why it is flagged": st.column_config.TextColumn(width="large"),
            "Recommended next action": st.column_config.TextColumn(width="large"),
        }
    )
    st.download_button(
        "↓  Download filtered action queue",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="pipelineiq_sales_action_queue.csv",
        mime="text/csv",
        use_container_width=False,
    )
    st.caption("High = overdue follow-up and expected close within 7 days. Medium = at least one operational risk. Low = no active risk flag.")

with ai_tab:
    st.markdown("### AI sales intelligence")
    st.markdown('<div class="section-note">Python calculates the evidence-backed brief. Ollama optionally suggests neutral management questions; no paid API key is required.</div>', unsafe_allow_html=True)
    context = build_insight_context(queue, eligible_open, holds, unassigned)
    ai_left, ai_right = st.columns([2.2, 1])
    with ai_left:
        st.markdown('<div class="insight-card"><div class="insight-kicker">Insight workspace</div><div class="insight-title">From pipeline signals to management actions</div><div class="insight-copy">Every metric and owner comparison is calculated in Python from the uploaded CRM snapshot. Ollama cannot alter the evidence.</div></div>', unsafe_allow_html=True)
    with ai_right:
        model_name = st.text_input("Local model", value="qwen2.5:3b", help="Ollama model tag. Example: qwen2.5:3b")
        generate_ai = st.button("✦  Generate AI insights", type="primary", use_container_width=True)
    if generate_ai:
        st.session_state["pipelineiq_ai_text"] = build_deterministic_management_brief(context)
        st.session_state["pipelineiq_ai_source"] = "Verified Python analytics"
        st.session_state.pop("pipelineiq_ai_error", None)
        st.session_state.pop("pipelineiq_ai_questions", None)
        with st.spinner("Preparing optional local AI review questions..."):
            try:
                st.session_state["pipelineiq_ai_questions"] = build_ai_review_questions(context, model_name.strip())
                st.session_state["pipelineiq_ai_source"] = f"Verified Python analytics + Ollama · {model_name.strip()}"
            except requests.exceptions.ConnectionError:
                st.session_state["pipelineiq_ai_error"] = "The evidence-backed brief is ready. Ollama is unavailable; optional AI questions were skipped."
            except Exception as exc:
                st.session_state["pipelineiq_ai_error"] = f"The evidence-backed brief is ready. Optional AI questions were skipped: {exc}"
    if st.session_state.get("pipelineiq_ai_text"):
        st.success(f"Generated using {st.session_state.get('pipelineiq_ai_source', 'verified analytics')}")
        st.markdown(st.session_state["pipelineiq_ai_text"])
        if st.session_state.get("pipelineiq_ai_questions"):
            st.markdown("#### Optional AI-generated management questions")
            st.markdown(st.session_state["pipelineiq_ai_questions"])
        if st.session_state.get("pipelineiq_ai_error"):
            st.caption(st.session_state["pipelineiq_ai_error"])
        st.download_button("↓  Download AI management brief", st.session_state["pipelineiq_ai_text"].encode("utf-8"), "pipelineiq_ai_management_brief.md", "text/markdown")
    elif st.session_state.get("pipelineiq_ai_error"):
        st.warning(st.session_state["pipelineiq_ai_error"])
        with st.expander("Set up free local AI with Ollama"):
            st.markdown("""
            1. Install Ollama from [ollama.com/download](https://ollama.com/download).
            2. Open PowerShell and run `ollama pull qwen2.5:3b`.
            3. Confirm Ollama is running, then return here and click **Generate AI insights**.
            4. The model runs on your computer. The app does not call a paid API.
            """)
    st.markdown("#### Evidence-led pipeline signals")
    st.caption("These deterministic highlights are available even when the optional local language model is not installed.")
    for idx, (title, body) in enumerate(rule_based_insights(context), start=1):
        st.markdown(f'<div class="insight-card"><div class="insight-kicker">Signal {idx:02d}</div><div class="insight-title">{title}</div><div class="insight-copy">{body}</div></div>', unsafe_allow_html=True)
    st.info("Human review required: AI-generated text is advisory. Validate every recommendation against the CRM before acting. No customer messages are sent and no CRM records are changed.")

with quality_tab:
    st.markdown("### Data-quality control")
    st.markdown('<div class="section-note">Records with critical issues are held out of the commercial queue. Source values are never silently overwritten.</div>', unsafe_allow_html=True)
    q1,q2,q3 = st.columns(3)
    q1.metric("Records with quality issues",len(quality))
    q2.metric("Critical holds",len(holds))
    q3.metric("Unassigned owner review",len(unassigned))
    if not quality.empty:
        quality_view = quality.merge(
            crm[["opportunity_id","company_name","stage","outcome"]],
            on="opportunity_id",how="left"
        ).rename(columns={
            "opportunity_id":"Opportunity ID","company_name":"Company",
            "quality_issues":"Detected issue(s)","critical_hold":"Critical hold",
            "stage":"Stage","outcome":"Outcome"
        })
        st.dataframe(quality_view,use_container_width=True,hide_index=True)
    else:
        st.success("No data-quality issues detected.")
    if len(unassigned):
        st.warning("One or more open opportunities have no assigned owner and are excluded from the assigned action queue.")
        st.dataframe(
            unassigned[["opportunity_id","company_name","stage","deal_value_num"]].rename(columns={
                "opportunity_id":"Opportunity ID","company_name":"Company","stage":"Stage","deal_value_num":"Deal value (₹)"
            }),
            use_container_width=True,hide_index=True,
            column_config={"Deal value (₹)":st.column_config.NumberColumn(format="₹%,.0f")}
        )
    else:
        st.success("All eligible open opportunities have an assigned owner.")

with exports_tab:
    st.markdown("### Export center")
    st.markdown('<div class="section-note">Download clean worklists and exception reports for offline review.</div>', unsafe_allow_html=True)
    d1,d2 = st.columns(2)
    with d1:
        st.markdown("#### Sales operations")
        st.download_button("↓  Full assigned sales queue",queue.to_csv(index=False).encode("utf-8"),
                           "pipelineiq_full_sales_queue.csv","text/csv",use_container_width=True)
        st.download_button("↓  Current filtered action queue",filtered.to_csv(index=False).encode("utf-8") if "filtered" in locals() else queue.to_csv(index=False).encode("utf-8"),
                           "pipelineiq_filtered_sales_queue.csv","text/csv",use_container_width=True)
    with d2:
        st.markdown("#### Data governance")
        st.download_button("↓  Quality issues report",quality.to_csv(index=False).encode("utf-8"),
                           "pipelineiq_quality_issues.csv","text/csv",use_container_width=True)
        st.download_button("↓  Critical holds report",holds.to_csv(index=False).encode("utf-8"),
                           "pipelineiq_quality_holds.csv","text/csv",use_container_width=True)
    st.markdown("---")
    st.markdown("#### Methodology & limitations")
    with st.expander("How PipelineIQ calculates operational urgency",expanded=True):
        st.markdown("""
        - **Analysis snapshot:** 11 November 2026, fixed for reproducibility with the synthetic dataset.
        - **Overdue follow-up:** next follow-up date is before the snapshot date and the opportunity is open.
        - **Stalled:** more than 14 days since the last recorded activity.
        - **Approaching close:** expected close date falls between the snapshot date and the following 7 days.
        - **High urgency:** both overdue follow-up and approaching close are true.
        - **Medium urgency:** at least one operational risk is true, but the High condition is not met.
        - **Low urgency:** no active risk flag is present.
        - **Critical data holds:** invalid deal value, invalid or contradictory activity dates, an open opportunity with a loss reason, or an unrecognised stage.
        """)
    st.warning("These are configurable operating rules, not universal sales benchmarks. Urgency labels are not win probabilities. Pipeline value is not realised revenue or a forecast. The app does not send messages or update the source CRM. Demo data is synthetic.")

st.markdown("---")
st.markdown("<div style='display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:#8793A3;font-size:.78rem'><span>PipelineIQ · B2B sales intelligence workspace</span><span>Prototype · Synthetic data · Human review required</span></div>", unsafe_allow_html=True)
