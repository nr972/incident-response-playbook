import json

import streamlit as st

from irp_frontend.components.api_client import APIClient, APIError

st.set_page_config(page_title="Admin — IRP", page_icon="\U0001f6e1\ufe0f", layout="wide")
st.header("Admin: Jurisdiction Management")

client = APIClient()

tab1, tab2, tab3 = st.tabs(["LLM Extraction", "Manual Entry", "Manage Jurisdictions"])

# --- Tab 1: LLM Extraction ---
with tab1:
    st.subheader("Extract from Statute Text")
    st.caption(
        "Paste the text of a breach notification statute below. The system will use "
        "Claude to extract structured jurisdiction data. You must review and approve "
        "the extraction before it is saved."
    )

    statute_text = st.text_area(
        "Statute text",
        height=300,
        placeholder="Paste the full text of the breach notification statute here...",
    )

    if st.button("Extract", type="primary", disabled=not statute_text):
        with st.spinner("Extracting with Claude..."):
            try:
                extraction = client.post("/api/admin/extract", json={
                    "statute_text": statute_text,
                })
                st.session_state["extraction"] = extraction
                st.session_state["statute_text"] = statute_text
                st.success("Extraction complete! Review the results below.")
            except APIError as e:
                st.error(f"Extraction failed: {e}")

    if "extraction" in st.session_state:
        extraction = st.session_state["extraction"]

        st.markdown("---")
        st.subheader("Review Extraction")

        # Show extracted data
        st.json(extraction)

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("Request LLM Review"):
                with st.spinner("Reviewing with Claude..."):
                    try:
                        review = client.post("/api/admin/review", json={
                            "extraction": extraction,
                            "statute_text": st.session_state.get("statute_text", ""),
                        })
                        st.session_state["review"] = review
                    except APIError as e:
                        st.error(f"Review failed: {e}")

        with col2:
            if st.button("Edit Extraction"):
                st.session_state["editing_extraction"] = True

        with col3:
            if st.button("Save to Database", type="primary"):
                try:
                    result = client.post("/api/admin/jurisdictions", json=extraction)
                    st.success(
                        f"Saved: {result['name']} ({result['code']}) — ID {result['id']}"
                    )
                    # Clean up session
                    for key in ["extraction", "statute_text", "review", "editing_extraction"]:
                        st.session_state.pop(key, None)
                    st.rerun()
                except APIError as e:
                    st.error(f"Save failed: {e}")

        # Show review results
        if "review" in st.session_state:
            review = st.session_state["review"]
            st.markdown("---")
            st.subheader("LLM Review Results")

            status = review.get("status", "unknown")
            confidence = review.get("confidence", 0)

            if status == "approved":
                st.success(f"Status: Approved (confidence: {confidence:.0%})")
            else:
                st.warning(f"Status: Needs Revision (confidence: {confidence:.0%})")

            issues = review.get("issues", [])
            if issues:
                st.markdown("**Issues found:**")
                for issue in issues:
                    icon = {"error": "!!!", "warning": "!", "info": "i"}
                    severity = issue.get("severity", "info")
                    st.markdown(
                        f"- **[{severity.upper()}]** `{issue.get('field', '')}`: "
                        f"{issue.get('message', '')}  \n"
                        f"  Suggestion: {issue.get('suggestion', 'None')}"
                    )

            if review.get("revised_data"):
                if st.button("Apply Revised Data"):
                    st.session_state["extraction"] = review["revised_data"]
                    st.session_state.pop("review", None)
                    st.rerun()

        # Inline editor
        if st.session_state.get("editing_extraction"):
            st.markdown("---")
            st.subheader("Edit Extraction JSON")
            edited = st.text_area(
                "Edit JSON",
                value=json.dumps(extraction, indent=2),
                height=400,
            )
            if st.button("Apply Edits"):
                try:
                    st.session_state["extraction"] = json.loads(edited)
                    st.session_state.pop("editing_extraction", None)
                    st.rerun()
                except json.JSONDecodeError as e:
                    st.error(f"Invalid JSON: {e}")

# --- Tab 2: Manual Entry ---
with tab2:
    st.subheader("Add Jurisdiction Manually")

    with st.form("manual_jurisdiction"):
        col1, col2 = st.columns(2)
        with col1:
            code = st.text_input("Jurisdiction Code", placeholder="US-FL")
            name = st.text_input("Name", placeholder="Florida")
            country = st.text_input("Country Code", placeholder="US")
            subdivision = st.text_input("Subdivision", placeholder="Florida")
            statute_name = st.text_input("Statute Name")
            statute_citation = st.text_input("Statute Citation")
        with col2:
            deadline_hours = st.number_input("Deadline (hours)", min_value=0, value=0)
            deadline_days = st.number_input("Deadline (days)", min_value=0, value=0)
            deadline_trigger = st.selectbox(
                "Deadline Trigger",
                ["discovery", "determination", "reasonable_belief"],
            )
            authority_name = st.text_input("Authority Name")
            authority_email = st.text_input("Authority Email")
            individual_notice = st.checkbox("Individual Notice Required", value=True)
            authority_notice = st.checkbox("Authority Notice Required", value=True)

        special = st.text_area("Special Provisions")

        submitted = st.form_submit_button("Create Jurisdiction", type="primary")
        if submitted and code and name and statute_name and statute_citation:
            payload = {
                "jurisdiction": {
                    "code": code.upper(),
                    "name": name,
                    "country": country.upper(),
                    "subdivision": subdivision or None,
                    "statute_name": statute_name,
                    "statute_citation": statute_citation,
                    "notification_deadline_hours": deadline_hours or None,
                    "notification_deadline_days": deadline_days or None,
                    "deadline_trigger": deadline_trigger,
                    "authority_name": authority_name or None,
                    "authority_email": authority_email or None,
                    "individual_notice_required": individual_notice,
                    "authority_notice_required": authority_notice,
                    "special_provisions": special or None,
                },
                "rules": [],
                "exemptions": [],
                "data_type_thresholds": [],
            }
            try:
                result = client.post("/api/admin/jurisdictions", json=payload)
                st.success(f"Created: {result['name']} ({result['code']})")
            except APIError as e:
                st.error(f"Failed: {e}")

# --- Tab 3: Manage ---
with tab3:
    st.subheader("Existing Jurisdictions")

    try:
        resp = client.get("/api/jurisdictions", params={"active_only": False})
        jurisdictions = resp["items"]
    except APIError:
        st.error("Could not load jurisdictions.")
        st.stop()

    if not jurisdictions:
        st.info("No jurisdictions in the database.")
    else:
        for j in jurisdictions:
            col1, col2, col3 = st.columns([4, 1, 1])
            with col1:
                st.write(f"**{j['name']}** (`{j['code']}`) — {j['statute_name']}")
            with col2:
                active = "Active" if j["is_active"] else "Inactive"
                st.write(active)
            with col3:
                if st.button("Delete", key=f"del_{j['code']}"):
                    try:
                        client.delete(f"/api/admin/jurisdictions/{j['code']}")
                        st.success(f"Deleted {j['code']}")
                        st.rerun()
                    except APIError as e:
                        st.error(f"Failed: {e}")
