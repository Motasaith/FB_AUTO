import streamlit as st
import requests
import json

# --- CONFIGURATION ---
# Paste your N8N Webhook URL here (The "Production URL" or "Test URL")
N8N_WEBHOOK_URL = "https://iq-manuals.com/webhook-test/analyze-post" 

# --- UI LAYOUT ---
st.set_page_config(page_title="Agent Commander", page_icon="🤖", layout="centered")

st.title("🤖 Social Media Agent Commander")
st.markdown("---")

# --- CONFIGURATION ---
LOCAL_API_URL = "http://127.0.0.1:8000"

st.subheader("Authentication")
with st.expander("🔑 Facebook Login & Cookies"):
    st.info("Click below to open a browser window on the server/laptop. Log in manually, and the system will auto-save your cookies.")
    if st.button("Login to Facebook"):
        with st.spinner("Opening browser for login..."):
            try:
                # Call local API to trigger login flow
                resp = requests.post(f"{LOCAL_API_URL}/login")
                if resp.status_code == 200:
                    st.success("✅ Cookies Saved Successfully!")
                    st.json(resp.json())
                else:
                    st.error(f"❌ Login Failed: {resp.text}")
            except Exception as e:
                st.error(f"🚨 Could not connect to local server: {e}")

# --- INPUT SECTION ---
st.subheader("Target Configuration")

# The Input Box
target_url = st.text_input(
    "Target Facebook Profile URL", 
    placeholder="https://www.facebook.com/KnowledgeJunctionMedia",
    help="Paste the full URL of the Facebook page you want to analyze."
)

# --- ACTION SECTION ---
col1, col2 = st.columns([1, 3])

with col1:
    start_btn = st.button("🚀 Launch Agent", type="primary")

# --- LOGIC ---
if start_btn:
    if not target_url:
        st.error("⚠️ Please enter a URL first!")
    else:
        with st.spinner("Contacting n8n HQ..."):
            try:
                # 1. Construct the Payload
                payload = {"profile_url": target_url}
                
                # 2. Send to n8n
                response = requests.post(N8N_WEBHOOK_URL, json=payload)
                
                # 3. Handle Response
                if response.status_code == 200:
                    st.success("✅ Mission Started Successfully!")
                    st.json(response.json()) # Show what n8n sent back
                else:
                    st.error(f"❌ Failed to start. Status: {response.status_code}")
                    st.text(response.text)
                    
            except Exception as e:
                st.error(f"🚨 Connection Error: {e}")

st.markdown("---")
st.caption("🔒 Secured Dashboard | Connected to n8n VPS")
