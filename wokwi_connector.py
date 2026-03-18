# wokwi_connector.py - Direct Firebase Bridge for Wokwi
import requests
import json
import time
from datetime import datetime
import threading

class WokwiConnector:
    def __init__(self, dashboard_url="http://localhost:8501", backend_url="http://localhost:8000"):
        self.dashboard_url = dashboard_url
        self.backend_url = backend_url
        self.running = False
        
    def simulate_sensors(self):
        """Simulate Wokwi sensors for testing"""
        sensors = [
            {
                "id": "temp_hum_01",
                "type": "dht22",
                "data": {
                    "temperature": 23.5,
                    "humidity": 45.2
                }
            },
            {
                "id": "motion_01", 
                "type": "pir",
                "data": {
                    "motion_detected": True,
                    "motion_count": 15
                }
            },
            {
                "id": "light_01",
                "type": "ldr", 
                "data": {
                    "lux": 450.5,
                    "light_level": "bright"
                }
            },
            {
                "id": "air_quality_01",
                "type": "mq135",
                "data": {
                    "ppm": 320.5,
                    "aqi": 85,
                    "quality": "Moderate"
                }
            }
        ]
        
        print("🎯 Simulating Wokwi sensors...")
        print(f"📡 Sending to: {self.backend_url}")
        
        count = 0
        while self.running:
            for sensor in sensors:
                try:
                    payload = {
                        "sensor_id": sensor["id"],
                        "sensor_type": sensor["type"],
                        "timestamp": int(time.time() * 1000),
                        **sensor["data"]
                    }
                    
                    # Add some randomness
                    if sensor["type"] == "dht22":
                        payload["temperature"] = 22 + (count % 10)
                        payload["humidity"] = 40 + (count % 20)
                    
                    response = requests.post(
                        f"{self.backend_url}/sensor/data",
                        json=payload,
                        timeout=5
                    )
                    
                    if response.status_code == 200:
                        print(f"✅ {sensor['id']}: Sent successfully")
                    else:
                        print(f"❌ {sensor['id']}: Failed (HTTP {response.status_code})")
                        
                except Exception as e:
                    print(f"⚠️ {sensor['id']}: Error - {e}")
            
            count += 1
            print(f"📊 Batch {count} complete")
            time.sleep(5)
    
    def start(self):
        """Start the connector"""
        self.running = True
        thread = threading.Thread(target=self.simulate_sensors, daemon=True)
        thread.start()
        print("🚀 Wokwi Connector Started")
        print(f"📊 Dashboard: {self.dashboard_url}")
        print(f"🔗 Backend: {self.backend_url}")
        print("🎯 Simulating 4 sensors every 5 seconds")
        
        # Keep main thread alive
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.running = False
            print("\n🛑 Connector Stopped")

if __name__ == "__main__":
    connector = WokwiConnector()
    connector.start()