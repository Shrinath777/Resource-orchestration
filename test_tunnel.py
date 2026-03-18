# test_tunnel.py
import requests
import time

YOUR_IP = "49.204.112.43"  # Your IP from earlier

print("🔍 Testing TUNNEL connection...")

# Test health via tunnel
r = requests.get(
    "https://iot-system.loca.lt/health",
    headers={
        "Host": YOUR_IP,
        "ngrok-skip-browser-warning": "true"
    }
)
print(f"✅ Tunnel health: {r.status_code}")
print(f"📊 Response: {r.json()}")

# Test sending data via tunnel
test_data = {
    "sensor_id": "test_tunnel",
    "sensor_type": "test",
    "value": 456,
    "timestamp": int(time.time())
}

r = requests.post(
    "https://iot-system.loca.lt/sensor/data",
    json=test_data,
    headers={
        "Host": YOUR_IP,
        "ngrok-skip-browser-warning": "true"
    }
)
print(f"\n✅ Tunnel data send: {r.status_code}")
print(f"📦 Response: {r.json()}")