# test_connection.py - Test all connections
import requests
import json
import time

def test_all():
    print("=" * 60)
    print("🔍 TESTING ALL CONNECTIONS")
    print("=" * 60)
    
    # Test 1: Backend health
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        print(f"\n1. Backend Health: ✅ {response.status_code}")
        data = response.json()
        print(f"   Mode: {data.get('current_mode', 'unknown')}")
        print(f"   Firebase: {data.get('components', {}).get('firebase_connection', {}).get('status', 'unknown')}")
    except Exception as e:
        print(f"\n1. Backend Health: ❌ {e}")
        return False
    
    # Test 2: Mode endpoint
    try:
        response = requests.get("http://localhost:8000/mode/current", timeout=5)
        print(f"\n2. Mode Endpoint: ✅ {response.status_code}")
        data = response.json()
        print(f"   Mode: {data.get('mode', 'unknown')}")
        print(f"   Status: {data.get('status', 'unknown')}")
    except Exception as e:
        print(f"\n2. Mode Endpoint: ❌ {e}")
    
    # Test 3: Send test data
    print("\n3. Sending test sensor data...")
    test_payload = {
        "sensor_id": "test_sensor_01",
        "sensor_type": "dht22",
        "temperature": 23.5,
        "humidity": 45.0,
        "timestamp": int(time.time() * 1000)
    }
    
    try:
        response = requests.post(
            "http://localhost:8000/sensor/data",
            json=test_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        print(f"   Response: ✅ {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   Mode: {data.get('mode', 'unknown')}")
            print(f"   Storage: {data.get('storage', 'unknown')}")
    except Exception as e:
        print(f"   Response: ❌ {e}")
    
    # Test 4: Check if data was received
    try:
        response = requests.get("http://localhost:8000/sensors", timeout=5)
        print(f"\n4. Sensor Registry: ✅ {response.status_code}")
        data = response.json()
        sensors = data.get('sensors', [])
        print(f"   Total sensors: {len(sensors)}")
        for sensor in sensors:
            print(f"   - {sensor.get('id')}: {sensor.get('type')} ({sensor.get('status')})")
    except Exception as e:
        print(f"\n4. Sensor Registry: ❌ {e}")
    
    print("\n" + "=" * 60)
    return True

if __name__ == "__main__":
    test_all()