import streamlit as st

from irp_frontend.components.api_client import APIClient, APIError
from irp_frontend.components.timeline_chart import build_gantt_chart

st.set_page_config(page_title="Timeline — IRP", page_icon="\U0001f6e1\ufe0f", layout="wide")
st.header("Incident Timeline")

client = APIClient()

# Get incident list
try:
    incidents_resp = client.get("/api/incidents")
    incidents = incidents_resp["items"]
except APIError:
    st.error("Could not connect to the API.")
    st.stop()

if not incidents:
    st.info("No incidents yet. Create one from the **New Incident** page.")
    st.stop()

# Select incident
default_idx = 0
if "last_incident_id" in st.session_state:
    for i, inc in enumerate(incidents):
        if inc["id"] == st.session_state["last_incident_id"]:
            default_idx = i
            break

selected = st.selectbox(
    "Select incident",
    incidents,
    index=default_idx,
    format_func=lambda x: f"{x['name']} (#{x['id']})",
)

if not selected:
    st.stop()

# Load plan
try:
    plan = client.get(f"/api/incidents/{selected['id']}/plan")
except APIError:
    st.warning("No plan generated for this incident.")
    st.stop()

steps = plan.get("steps", [])
if not steps:
    st.info("Plan has no steps.")
    st.stop()

# View toggle
view = st.radio("View", ["Table", "Gantt Chart"], horizontal=True)

# Filters
col1, col2, col3 = st.columns(3)
with col1:
    jurisdictions = sorted({s.get("jurisdiction_name") or "General" for s in steps})
    j_filter = st.multiselect("Filter by jurisdiction", jurisdictions, default=jurisdictions)
with col2:
    action_types = sorted({s["action_type"] for s in steps})
    a_filter = st.multiselect("Filter by action type", action_types, default=action_types)
with col3:
    statuses = sorted({s["status"] for s in steps})
    s_filter = st.multiselect("Filter by status", statuses, default=statuses)

# Apply filters
filtered = [
    s for s in steps
    if (s.get("jurisdiction_name") or "General") in j_filter
    and s["action_type"] in a_filter
    and s["status"] in s_filter
]

if not filtered:
    st.info("No steps match the current filters.")
    st.stop()

if view == "Table":
    # Sortable table
    import pandas as pd

    table_data = []
    for s in filtered:
        deadline = s.get("deadline", "")
        if deadline:
            deadline = deadline[:16].replace("T", " ")
        table_data.append({
            "Step": s["step_order"],
            "Title": s["title"],
            "Jurisdiction": s.get("jurisdiction_name") or "General",
            "Action": s["action_type"],
            "Deadline": deadline,
            "Source": s["deadline_source"],
            "Status": s["status"],
            "Exemption": s.get("exemption_applied") or "",
        })

    df = pd.DataFrame(table_data)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Step": st.column_config.NumberColumn(width="small"),
            "Title": st.column_config.TextColumn(width="large"),
        },
    )

else:
    # Gantt chart
    fig = build_gantt_chart(filtered, selected.get("discovery_date"))
    st.plotly_chart(fig, use_container_width=True)

# Summary metrics
st.markdown("---")
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Steps", len(filtered))
with col2:
    st.metric("Pending", sum(1 for s in filtered if s["status"] == "pending"))
with col3:
    st.metric("Completed", sum(1 for s in filtered if s["status"] == "completed"))
with col4:
    st.metric("Exemptions", sum(1 for s in filtered if s.get("exemption_applied")))
