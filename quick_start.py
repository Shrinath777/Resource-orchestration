# quick_start.py - Emergency Backend for Wokwi
from fastapi import FastAPI
import uvicorn
from datetime import datetime
import json

app = FastAPI(title="Emergency Wokwi Backend")

# Store data in memory
sensor_data_store = {}

@app.get("/")
def root():
    return {"status": "running", "service": "emergency_wokwi_backend"}

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "ai_processor": "simulated",
            "firebase": "simulated",
            "dashboard_ws": "0 clients"
        },
        "ai_stats": {
            "total_optimizations": len(sensor_data_store),
            "active_sensors": len(set(d.get('sensor_id') for d in sensor_data_store.values())),
            "average_score": 85.5
        },
        "current_mode": "ai_optimized"
    }

@app.post("/sensor/data")
def receive_sensor_data(data: dict):
    sensor_id = data.get('sensor_id', 'unknown')
    timestamp = datetime.now().isoformat()
    
    # Store data
    key = f"{sensor_id}_{timestamp}"
    sensor_data_store[key] = {
        **data,
        "received_at": timestamp,
        "processed": True
    }
    
    return {
        "status": "success",
        "message": f"Data received for {sensor_id}",
        "mode": "ai_optimized",
        "timestamp": timestamp
    }

@app.get("/sensors")
def get_sensors():
    sensors = {}
    for data in sensor_data_store.values():
        sensor_id = data.get('sensor_id')
        if sensor_id not in sensors:
            sensors[sensor_id] = {
                "id": sensor_id,
                "type": data.get('sensor_type', 'unknown'),
                "last_update": data.get('received_at'),
                "count": 0
            }
        sensors[sensor_id]["count"] += 1
    
    return {
        "timestamp": datetime.now().isoformat(),
        "total_sensors": len(sensors),
        "sensors": list(sensors.values()),
        "current_mode": "ai_optimized"
    }

if __name__ == "__main__":
    print("🚀 Starting Emergency Wokwi Backend on http://localhost:8000")
    print("📊 Dashboard: http://localhost:8501")
    print("🔧 Use this for quick testing with Wokwi")
    uvicorn.run(app, host="0.0.0.0", port=8000)