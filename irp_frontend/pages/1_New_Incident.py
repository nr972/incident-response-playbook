import streamlit as st

from irp_frontend.components.api_client import APIClient, APIError

st.set_page_config(page_title="New Incident — IRP", page_icon="\U0001f6e1\ufe0f")
st.header("Report New Incident")

client = APIClient()

# Load reference data
try:
    data_types_resp = client.get("/api/data-types")
    jurisdictions_resp = client.get("/api/jurisdictions")
except APIError:
    st.error("Could not connect to the API. Make sure the backend is running.")
    st.stop()

data_types = data_types_resp["items"]
jurisdictions = jurisdictions_resp["items"]

# Group data types by category
dt_by_category: dict[str, list] = {}
for dt in data_types:
    dt_by_category.setdefault(dt["category"], []).append(dt)

# Group jurisdictions by country
j_by_country: dict[str, list] = {}
for j in jurisdictions:
    j_by_country.setdefault(j["country"], []).append(j)

with st.form("new_incident"):
    st.subheader("Incident Details")
    name = st.text_input("Incident name *", placeholder="e.g. Customer database breach")
    description = st.text_area("Description", placeholder="Brief description of the incident...")

    col1, col2 = st.columns(2)
    with col1:
        discovery_date = st.date_input("Discovery date *")
        discovery_time = st.time_input("Discovery time")
    with col2:
        incident_date = st.date_input("Incident date (if known)", value=None)
        num_individuals = st.number_input("Number of individuals affected", min_value=0, value=0)

    st.subheader("Data Types Affected")
    selected_dt_codes: list[str] = []
    for category, dts in sorted(dt_by_category.items()):
        st.caption(category)
        cols = st.columns(min(len(dts), 3))
        for i, dt in enumerate(dts):
            with cols[i % len(cols)]:
                if st.checkbox(dt["name"], key=f"dt_{dt['code']}"):
                    selected_dt_codes.append(dt["code"])

    st.subheader("Jurisdictions Involved")
    selected_j_codes: list[str] = []
    for country, js in sorted(j_by_country.items()):
        st.caption(country)
        cols = st.columns(min(len(js), 3))
        for i, j in enumerate(js):
            with cols[i % len(cols)]:
                deadline = ""
                if j.get("notification_deadline_hours"):
                    deadline = f" ({j['notification_deadline_hours']}h)"
                elif j.get("notification_deadline_days"):
                    deadline = f" ({j['notification_deadline_days']}d)"
                if st.checkbox(f"{j['name']}{deadline}", key=f"j_{j['code']}"):
                    selected_j_codes.append(j["code"])

    st.subheader("Encryption & Risk")
    col1, col2 = st.columns(2)
    with col1:
        encryption_status = st.selectbox(
            "Encryption status",
            ["unknown", "unencrypted", "encrypted", "partial"],
            index=0,
        )
        encryption_key_compromised = None
        if encryption_status == "encrypted":
            key_option = st.selectbox(
                "Was the encryption key compromised?",
                ["Unknown", "No", "Yes"],
            )
            encryption_key_compromised = {"Unknown": None, "No": False, "Yes": True}[key_option]

    with col2:
        risk_of_harm = st.selectbox(
            "Risk of harm assessment",
            ["not_assessed", "high", "medium", "low", "none"],
            index=0,
        )

    notes = st.text_area("Additional notes", placeholder="Any other relevant information...")

    submitted = st.form_submit_button("Create Incident & Generate Plan", type="primary")

if submitted:
    if not name:
        st.error("Incident name is required.")
    elif not selected_dt_codes:
        st.error("Select at least one data type.")
    elif not selected_j_codes:
        st.error("Select at least one jurisdiction.")
    else:
        from datetime import datetime

        discovery_dt = datetime.combine(discovery_date, discovery_time).isoformat()
        incident_dt = datetime.combine(incident_date, discovery_time).isoformat() if incident_date else None

        payload = {
            "name": name,
            "description": description or None,
            "discovery_date": discovery_dt,
            "incident_date": incident_dt,
            "encryption_status": encryption_status,
            "encryption_key_compromised": encryption_key_compromised,
            "risk_of_harm_assessment": risk_of_harm,
            "num_individuals": num_individuals,
            "data_type_codes": selected_dt_codes,
            "jurisdiction_codes": selected_j_codes,
            "notes": notes or None,
        }

        try:
            with st.spinner("Creating incident..."):
                incident = client.post("/api/incidents", json=payload)
            with st.spinner("Generating response plan..."):
                plan = client.post(f"/api/incidents/{incident['id']}/generate-plan")
            st.success(f"Incident created and plan generated with {plan['total_steps']} steps.")
            st.info("Navigate to **Response Plan** in the sidebar to view the plan.")
            st.session_state["last_incident_id"] = incident["id"]
        except APIError as e:
            st.error(f"Error: {e}")
