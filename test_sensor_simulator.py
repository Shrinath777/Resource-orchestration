# test_sensor_simulator.py - Simple Sensor Simulator
import requests
import json
import random
import time
from datetime import datetime

def simulate_sensors():
    """Simulate Wokwi sensor data for testing"""
    
    print("🎯 WOKWI SENSOR SIMULATOR")
    print("=" * 40)
    
    # Backend URL
    backend_url = "http://localhost:8000"
    
    # Test connection
    try:
        response = requests.get(f"{backend_url}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Backend connected!")
            mode = response.json().get('current_mode', 'unknown')
            print(f"   Current mode: {mode}")
        else:
            print(f"❌ Backend not ready (HTTP {response.status_code})")
            return
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        print("Please start the backend first: python main_integrated.py")
        return
    
    # Sensor definitions
    sensors = [
        {
            "name": "🌡️ Temperature",
            "id": "temp_hum_01",
            "type": "dht22",
            "interval": 5,
            "data_generator": lambda: {
                "temperature": round(20 + random.random() * 10, 1),
                "humidity": round(40 + random.random() * 30, 1)
            }
        },
        {
            "name": "🚶 Motion",
            "id": "motion_01",
            "type": "pir",
            "interval": 3,
            "data_generator": lambda: {
                "motion_detected": random.choice([True, False]),
                "motion_count": random.randint(1, 100)
            }
        },
        {
            "name": "💡 Light",
            "id": "light_01",
            "type": "ldr",
            "interval": 4,
            "data_generator": lambda: {
                "lux": round(random.random() * 1000, 1),
                "light_level": random.choice(["dark", "dim", "bright", "very_bright"])
            }
        },
        {
            "name": "🌫️ Air Quality",
            "id": "air_quality_01",
            "type": "mq135",
            "interval": 6,
            "data_generator": lambda: {
                "ppm": round(200 + random.random() * 800, 1),
                "aqi": random.randint(0, 200),
                "quality": random.choice(["Good", "Moderate", "Unhealthy"])
            }
        }
    ]
    
    print(f"\n📡 Simulating {len(sensors)} sensors...")
    print("Press Ctrl+C to stop")
    print("-" * 40)
    
    count = 0
    last_sent = {sensor["id"]: 0 for sensor in sensors}
    
    try:
        while True:
            current_time = time.time()
            
            for sensor in sensors:
                # Check if it's time to send data for this sensor
                if current_time - last_sent[sensor["id"]] >= sensor["interval"]:
                    try:
                        # Create sensor data
                        data = {
                            "sensor_id": sensor["id"],
                            "sensor_type": sensor["type"],
                            "timestamp": int(time.time() * 1000)
                        }
                        data.update(sensor["data_generator"]())
                        
                        # Send to backend
                        response = requests.post(
                            f"{backend_url}/sensor/data",
                            json=data,
                            headers={"Content-Type": "application/json"},
                            timeout=5
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            print(f"{sensor['name']}: ✓ Sent (Mode: {result.get('mode', 'unknown')})")
                        else:
                            print(f"{sensor['name']}: ✗ Failed (HTTP {response.status_code})")
                        
                        # Update last sent time
                        last_sent[sensor["id"]] = current_time
                        
                    except Exception as e:
                        print(f"{sensor['name']}: ⚠️ Error - {e}")
            
            # Sleep a bit to avoid overwhelming the system
            time.sleep(0.5)
            
            # Show status every 10 iterations
            count += 1
            if count % 10 == 0:
                print(f"\n📊 Sent {count * len(sensors)} total data points")
                print("-" * 30)
                
    except KeyboardInterrupt:
        print("\n\n🛑 Simulator stopped by user")
        print(f"Total data points sent: {count * len(sensors)}")

if __name__ == "__main__":
    simulate_sensors()
