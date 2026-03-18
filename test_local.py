# test_local.py
import requests
import time

print("🔍 Testing LOCAL connection...")

# Test health
r = requests.get("http://localhost:8000/health")
print(f"✅ Health: {r.status_code}")
print(f"📊 Response: {r.json()}")

# Test sending data locally
test_data = {
    "sensor_id": "test_local",
    "sensor_type": "test",
    "value": 123,
    "timestamp": int(time.time())
}

r = requests.post("http://localhost:8000/sensor/data", json=test_data)
print(f"\n✅ Local data send: {r.status_code}")
print(f"📦 Response: {r.json()}")

# Check sensors
r = requests.get("http://localhost:8000/sensors")
print(f"\n📡 Sensors: {r.json()}")