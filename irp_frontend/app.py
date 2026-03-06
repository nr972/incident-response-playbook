import streamlit as st
import streamlit.components.v1 as components

from irp_frontend.components.api_client import APIClient, APIError
from irp_frontend.config import API_URL

st.set_page_config(page_title="Incident Response Playbook", page_icon="\U0001f6e1\ufe0f")

# --- Handle post-shutdown state ---
if st.session_state.get("app_shutdown"):
    # Take over the entire page immediately to suppress Streamlit's
    # reconnection UI. The iframe replaces visible content before the
    # framework detects the lost WebSocket connection.
    components.html(
        """
        <style>
            body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
        </style>
        <div style="display:flex; flex-direction:column; align-items:center;
                    justify-content:center; min-height:200px; text-align:center;
                    color:#333;">
            <h2 style="margin-bottom:12px;">App has been shut down.</h2>
            <p style="color:#666; font-size:1.1em;">You can close this tab.</p>
        </div>
        """,
        height=250,
    )
    st.stop()

with st.sidebar:
    st.title("Incident Response Playbook")
    st.markdown("---")
    st.markdown("Navigation placeholder")

client = APIClient()

try:
    client.health_check()
    st.sidebar.success("API connected")
except (APIError, Exception):
    st.sidebar.error("API unavailable")

# --- Shutdown button (sidebar, bottom) ---
with st.sidebar:
    st.markdown("---")
    if st.button("Shutdown App", type="secondary", use_container_width=True):
        try:
            import requests
            requests.post(f"{API_URL}/api/shutdown", timeout=5)
        except Exception:
            pass  # Server may already be terminating
        st.session_state["app_shutdown"] = True
        st.rerun()

st.header("Welcome")
st.write(
    "This tool helps your team manage incident response playbooks. "
    "Create, organise, and execute structured response procedures "
    "so that when an incident occurs, everyone knows what to do."
)
