import streamlit as st

from irp_frontend.components.api_client import APIClient, APIError

st.set_page_config(page_title="Jurisdictions — IRP", page_icon="\U0001f6e1\ufe0f")
st.header("Jurisdiction Database")

client = APIClient()

# Filters
col1, col2 = st.columns([1, 2])
with col1:
    country_filter = st.selectbox(
        "Country",
        ["All", "US", "EU", "UK", "CA", "AU"],
        index=0,
    )
with col2:
    search = st.text_input("Search jurisdictions", placeholder="e.g. California, GDPR...")

try:
    params = {}
    if country_filter != "All":
        params["country"] = country_filter
    if search:
        params["search"] = search

    data = client.get("/api/jurisdictions", params=params)
    jurisdictions = data["items"]

    if not jurisdictions:
        st.info("No jurisdictions found.")
    else:
        st.caption(f"{data['total']} jurisdiction(s) found")

        # Group by country
        by_country: dict[str, list] = {}
        for j in jurisdictions:
            by_country.setdefault(j["country"], []).append(j)

        for country, jlist in sorted(by_country.items()):
            st.subheader(country)
            for j in jlist:
                deadline = ""
                if j.get("notification_deadline_hours"):
                    deadline = f"{j['notification_deadline_hours']}h"
                elif j.get("notification_deadline_days"):
                    deadline = f"{j['notification_deadline_days']}d"
                else:
                    deadline = "ASAP"

                with st.expander(f"{j['code']} — {j['name']} (deadline: {deadline})"):
                    st.markdown(f"**Statute:** {j['statute_name']}")
                    st.markdown(f"**Deadline trigger:** {j['deadline_trigger']}")
                    st.markdown(
                        f"**Authority notice required:** {'Yes' if j['authority_notice_required'] else 'No'}"
                    )
                    st.markdown(
                        f"**Individual notice required:** {'Yes' if j['individual_notice_required'] else 'No'}"
                    )
                    if j.get("authority_name"):
                        st.markdown(f"**Authority:** {j['authority_name']}")

                    # Load full details
                    if st.button(f"View full details", key=f"detail_{j['code']}"):
                        try:
                            detail = client.get(f"/api/jurisdictions/{j['code']}")

                            if detail.get("statute_citation"):
                                st.markdown(f"**Citation:** {detail['statute_citation']}")
                            if detail.get("authority_url"):
                                st.markdown(f"**Authority URL:** {detail['authority_url']}")
                            if detail.get("authority_email"):
                                st.markdown(f"**Authority email:** {detail['authority_email']}")
                            if detail.get("special_provisions"):
                                st.markdown(f"**Special provisions:** {detail['special_provisions']}")

                            # Content requirements
                            if detail.get("content_requirements"):
                                st.markdown("**Required notice content:**")
                                reqs = detail["content_requirements"]
                                if isinstance(reqs, list):
                                    for req in reqs:
                                        st.markdown(f"- {req}")
                                elif isinstance(reqs, dict):
                                    for key, val in reqs.items():
                                        st.markdown(f"- **{key}:** {val}")

                            # Rules
                            if detail.get("rules"):
                                st.markdown("---")
                                st.markdown("**Notification Rules:**")
                                for rule in detail["rules"]:
                                    st.markdown(f"- **{rule['name']}** ({rule['rule_type']}, priority: {rule['priority']})")
                                    if rule.get("description"):
                                        st.caption(rule["description"])

                            # Exemptions
                            if detail.get("exemptions"):
                                st.markdown("---")
                                st.markdown("**Exemptions:**")
                                for ex in detail["exemptions"]:
                                    st.markdown(f"- **{ex['name']}** ({ex['exemption_type']}) — effect: {ex['effect']}")
                                    if ex.get("description"):
                                        st.caption(ex["description"])

                            # Data type thresholds
                            if detail.get("data_type_thresholds"):
                                st.markdown("---")
                                st.markdown("**Covered Data Types:**")
                                for t in detail["data_type_thresholds"]:
                                    triggers = "triggers notification" if t["triggers_notification"] else "does not trigger"
                                    threshold = f" (threshold: {t['threshold_count']}+)" if t.get("threshold_count") else ""
                                    name = t.get("data_type_name", f"ID:{t['data_type_id']}")
                                    st.markdown(f"- {name}: {triggers}{threshold}")

                        except APIError as e:
                            st.error(f"Failed to load details: {e}")

except APIError:
    st.error("Could not connect to the API. Make sure the backend is running.")
