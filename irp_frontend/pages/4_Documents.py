import streamlit as st

from irp_frontend.components.api_client import APIClient, APIError

st.set_page_config(page_title="Documents — IRP", page_icon="\U0001f6e1\ufe0f", layout="wide")
st.header("Document Generator")

client = APIClient()

# Get incidents
try:
    incidents_resp = client.get("/api/incidents")
    incidents = incidents_resp["items"]
except APIError:
    st.error("Could not connect to the API.")
    st.stop()

if not incidents:
    st.info("No incidents yet. Create one from the **New Incident** page.")
    st.stop()

# Get templates
try:
    templates = client.get("/api/documents/templates")
except APIError:
    st.error("Could not load document templates.")
    st.stop()

available = [t for t in templates if t["available"]]
if not available:
    st.warning(
        "No document templates found. Run `python -m scripts.create_templates` "
        "to create them."
    )
    st.stop()

# Select incident
col1, col2 = st.columns(2)
with col1:
    default_idx = 0
    if "last_incident_id" in st.session_state:
        for i, inc in enumerate(incidents):
            if inc["id"] == st.session_state["last_incident_id"]:
                default_idx = i
                break

    selected_incident = st.selectbox(
        "Select incident",
        incidents,
        index=default_idx,
        format_func=lambda x: f"{x['name']} (#{x['id']})",
    )

with col2:
    selected_template = st.selectbox(
        "Document type",
        available,
        format_func=lambda x: x["name"],
    )

if not selected_incident or not selected_template:
    st.stop()

# Check for plan
try:
    plan = client.get(f"/api/incidents/{selected_incident['id']}/plan")
except APIError:
    st.warning(
        "No plan generated for this incident. Generate a plan first from the "
        "**Response Plan** page to include deadline and step information in documents."
    )

st.markdown("---")

# Override fields
st.subheader("Customize Fields")
st.caption("Fill in any fields you want to customize. Leave blank to use defaults.")

overrides = {}

col1, col2 = st.columns(2)
with col1:
    org = st.text_input("Organization Name")
    if org:
        overrides["organization_name"] = org

    contact = st.text_input("Contact Name")
    if contact:
        overrides["contact_name"] = contact

    contact_title = st.text_input("Contact Title")
    if contact_title:
        overrides["contact_title"] = contact_title

    phone = st.text_input("Contact Phone")
    if phone:
        overrides["contact_phone"] = phone

with col2:
    email = st.text_input("Contact Email")
    if email:
        overrides["contact_email"] = email

    signatory = st.text_input("Signatory Name")
    if signatory:
        overrides["signatory_name"] = signatory

    sig_title = st.text_input("Signatory Title")
    if sig_title:
        overrides["signatory_title"] = sig_title

    if selected_template["template_type"] == "individual_notice":
        recipient = st.text_input("Recipient Name")
        if recipient:
            overrides["recipient_name"] = recipient

    if selected_template["template_type"] == "privilege_protocol":
        attorney = st.text_input("Attorney Name")
        if attorney:
            overrides["attorney_name"] = attorney

# Text area overrides
template_type = selected_template["template_type"]
if template_type in ("regulator_notice", "individual_notice"):
    remedial = st.text_area("Remedial Actions Taken")
    if remedial:
        overrides["remedial_actions"] = remedial

if template_type == "individual_notice":
    recommended = st.text_area("Recommended Actions for Individuals")
    if recommended:
        overrides["recommended_actions"] = recommended

if template_type == "privilege_protocol":
    legal = st.text_area("Legal Analysis")
    if legal:
        overrides["legal_analysis"] = legal

st.markdown("---")

# Generate button
if st.button("Generate Document", type="primary", use_container_width=True):
    with st.spinner("Generating document..."):
        try:
            import requests
            from irp_frontend.config import API_URL

            resp = requests.post(
                f"{API_URL}/api/documents/generate",
                json={
                    "incident_id": selected_incident["id"],
                    "template_type": template_type,
                    "overrides": overrides if overrides else None,
                },
                timeout=30,
            )
            if resp.status_code == 200:
                filename = f"{template_type}_incident_{selected_incident['id']}.docx"
                st.download_button(
                    label=f"Download {selected_template['name']}",
                    data=resp.content,
                    file_name=filename,
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )
                st.success("Document generated successfully!")
            else:
                detail = resp.json().get("detail", "Unknown error")
                st.error(f"Generation failed: {detail}")
        except Exception as e:
            st.error(f"Error: {e}")
