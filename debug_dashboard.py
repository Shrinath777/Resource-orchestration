# debug_dashboard.py
import streamlit as st
import requests
from datetime import datetime

st.set_page_config(page_title="Debug Dashboard", layout="wide")

st.title("🔍 Debug Dashboard")

# Simple connection test
st.subheader("1. Backend Connection Test")
try:
    r = requests.get("http://localhost:8000/health", timeout=5)
    if r.status_code == 200:
        st.success(f"✅ Backend Connected! Status: {r.status_code}")
        st.json(r.json())
    else:
        st.error(f"❌ Backend returned {r.status_code}")
except Exception as e:
    st.error(f"❌ Connection failed: {e}")

# Test sensors endpoint
st.subheader("2. Sensors Test")
try:
    r = requests.get("http://localhost:8000/sensors", timeout=5)
    if r.status_code == 200:
        data = r.json()
        st.success(f"✅ Sensors endpoint OK - Found {data.get('total_sensors', 0)} sensors")
        st.json(data)
    else:
        st.error(f"❌ Sensors endpoint failed: {r.status_code}")
except Exception as e:
    st.error(f"❌ Sensors error: {e}")

# Test mode endpoint
st.subheader("3. Mode Test")
try:
    r = requests.get("http://localhost:8000/mode/current", timeout=5)
    if r.status_code == 200:
        st.success(f"✅ Mode endpoint OK")
        st.json(r.json())
    else:
        st.error(f"❌ Mode endpoint failed: {r.status_code}")
except Exception as e:
    st.error(f"❌ Mode error: {e}")

# Show what would be displayed
st.subheader("4. What Dashboard Would Show")
if st.button("🔄 Refresh"):
    st.rerun()

st.info("If all tests pass above but dashboard is blank, the issue is in the dashboard code itself")