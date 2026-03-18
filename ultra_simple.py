# ultra_simple.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simple storage
sensor_data = []
sensors = {}

@app.get("/")
async def root():
    return {"status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/mode/current")
async def mode_current():
    return {"mode": "ai", "status": "success"}

@app.get("/sensors")
async def get_sensors():
    return {
        "timestamp": datetime.now().isoformat(),
        "total_sensors": len(sensors),
        "sensors": [{"id": sid, "type": info["type"], "status": "active"} 
                   for sid, info in sensors.items()]
    }

@app.post("/sensor/data")
async def receive_data(request: Request):
    try:
        data = await request.json()
        sensor_id = data.get("sensor_id", "unknown")
        sensor_type = data.get("sensor_type", "unknown")
        
        # Store data
        sensor_data.append(data)
        sensors[sensor_id] = {"type": sensor_type, "last_seen": datetime.now().isoformat()}
        
        print(f"\n✅ RECEIVED: {data}")
        print(f"📊 TOTAL SENSORS: {len(sensors)}")
        
        return {"status": "success", "sensor_id": sensor_id}
    except Exception as e:
        print(f"❌ Error: {e}")
        return {"status": "error"}

if __name__ == "__main__":
    print("\n" + "="*50)
    print("🚀 ULTRA SIMPLE BACKEND")
    print("="*50)
    print("📍 http://localhost:8000")
    print("="*50)
    uvicorn.run(app, host="0.0.0.0", port=8000)