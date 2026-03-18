# C:\projects\AI-pro\Ai_system\diagnose.py
import streamlit as st
import requests
import sys
import os

st.set_page_config(page_title="Diagnostic Tool", layout="wide")

st.title("🔧 System Diagnostic Tool")
st.write(f"Python version: {sys.version}")
st.write(f"Current directory: {os.getcwd()}")

# Test 1: Backend Connection
st.subheader("1. Backend Connection Test")
try:
    response = requests.get("http://localhost:8000/health", timeout=5)
    if response.status_code == 200:
        st.success("✅ Backend is running!")
        data = response.json()
        st.json(data)
    else:
        st.error(f"❌ Backend returned {response.status_code}")
except Exception as e:
    st.error(f"❌ Cannot connect to backend: {e}")
    st.info("Make sure main_working.py is running in another terminal")
    st.stop()

# Test 2: Sensors Endpoint
st.subheader("2. Sensors Test")
try:
    response = requests.get("http://localhost:8000/sensors", timeout=5)
    if response.status_code == 200:
        data = response.json()
        st.success(f"✅ Found {data.get('total_sensors', 0)} sensors")
        if data.get('sensors'):
            st.write("Sensor list:")
            for sensor in data['sensors']:
                st.write(f"  • {sensor.get('id')} ({sensor.get('type')})")
        else:
            st.warning("No sensors connected yet")
    else:
        st.error(f"❌ Sensors endpoint returned {response.status_code}")
except Exception as e:
    st.error(f"❌ Error: {e}")

# Test 3: Mode Endpoint
st.subheader("3. Mode Test")
try:
    response = requests.get("http://localhost:8000/mode/current", timeout=5)
    if response.status_code == 200:
        data = response.json()
        st.success(f"✅ Current mode: {data.get('mode', 'unknown')}")
    else:
        st.error(f"❌ Mode endpoint returned {response.status_code}")
except Exception as e:
    st.error(f"❌ Error: {e}")

# Test 4: Debug Info
st.subheader("4. Debug Info")
try:
    response = requests.get("http://localhost:8000/debug/info", timeout=5)
    if response.status_code == 200:
        data = response.json()
        st.success("✅ Debug info available")
        st.json(data)
    else:
        st.warning("Debug endpoint not available (normal for some backends)")
except:
    st.warning("Debug endpoint not available")

st.subheader("5. What to do next")
if st.button("🔄 Refresh All Data"):
    st.rerun()

st.info("""
If all tests pass above, your backend is working correctly.
The issue is likely in the dashboard code itself.
""")