import streamlit as st

from irp_frontend.components.api_client import APIClient, APIError

st.set_page_config(page_title="Response Plan — IRP", page_icon="\U0001f6e1\ufe0f")
st.header("Response Plan")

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
    format_func=lambda x: f"{x['name']} (#{x['id']}, {x['status']})",
)

if not selected:
    st.stop()

incident_id = selected["id"]

# Try to load the plan
try:
    plan = client.get(f"/api/incidents/{incident_id}/plan")
except APIError:
    st.warning("No plan generated for this incident yet.")
    if st.button("Generate Plan"):
        try:
            plan = client.post(f"/api/incidents/{incident_id}/generate-plan")
            st.rerun()
        except APIError as e:
            st.error(f"Error generating plan: {e}")
    st.stop()

# Plan summary
st.subheader("Plan Summary")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Steps", plan["total_steps"])
with col2:
    pending = sum(1 for s in plan["steps"] if s["status"] == "pending")
    st.metric("Pending", pending)
with col3:
    completed = sum(1 for s in plan["steps"] if s["status"] in ("completed", "waived"))
    st.metric("Completed", completed)

if plan.get("summary"):
    st.caption(plan["summary"])

# Regenerate button
if st.button("Regenerate Plan"):
    try:
        plan = client.post(f"/api/incidents/{incident_id}/generate-plan")
        st.rerun()
    except APIError as e:
        st.error(f"Error: {e}")

# Steps table
st.subheader("Action Steps")

STATUS_COLORS = {
    "pending": "\U0001f7e1",
    "in_progress": "\U0001f535",
    "completed": "\u2705",
    "waived": "\u26aa",
}

for step in plan["steps"]:
    icon = STATUS_COLORS.get(step["status"], "")
    jurisdiction = step.get("jurisdiction_name") or "General"
    deadline_str = step["deadline"][:16].replace("T", " ") if step.get("deadline") else ""

    with st.expander(
        f"{icon} Step {step['step_order']}: {step['title']} — {deadline_str}",
        expanded=step["status"] == "pending",
    ):
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(f"**Jurisdiction:** {jurisdiction}")
            st.markdown(f"**Action:** {step['action_type']}")
            st.markdown(f"**Deadline:** {deadline_str}")
            st.markdown(f"**Source:** {step['deadline_source']}")
            if step.get("statute_reference"):
                st.markdown(f"**Statute:** {step['statute_reference']}")
            if step.get("description"):
                st.markdown(step["description"])
            if step.get("exemption_applied"):
                st.info(f"Exemption applied: {step['exemption_applied']}")
            if step.get("notes"):
                st.caption(f"Notes: {step['notes']}")

        with col2:
            if step["status"] in ("pending", "in_progress"):
                new_status = st.selectbox(
                    "Status",
                    ["pending", "in_progress", "completed", "waived"],
                    index=["pending", "in_progress", "completed", "waived"].index(step["status"]),
                    key=f"status_{step['id']}",
                )
                if new_status != step["status"]:
                    if st.button("Update", key=f"update_{step['id']}"):
                        try:
                            client.put(
                                f"/api/incidents/{incident_id}/plan/steps/{step['id']}",
                                json={"status": new_status},
                            )
                            st.rerun()
                        except APIError as e:
                            st.error(f"Error: {e}")
