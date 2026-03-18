# test_backend.py
import requests

try:
    response = requests.get("http://localhost:8000/health", timeout=5)
    print(f"✅ Backend is running! Status: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"❌ Backend not running: {e}")