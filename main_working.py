# main_working.py - COMPLETE UPDATED VERSION with Firebase Integration
import asyncio
import uvicorn
import json
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Dict, List, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Import Firebase manager
try:
    from firebase_manager import firebase_manager
    FIREBASE_AVAILABLE = True
    logger.info("✅ Firebase Manager module loaded successfully")
except ImportError as e:
    logger.error(f"❌ Failed to load Firebase Manager: {e}")
    FIREBASE_AVAILABLE = False
    firebase_manager = None
    logger.warning("⚠️ Continuing without Firebase - using memory only")

# Global variables
app_start_time = time.time()
sensor_data_store = []  # Stores all sensor readings
sensor_registry = {}    # Stores sensor information
MAX_STORE_SIZE = 1000    # Maximum number of readings to keep

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("\n" + "="*60)
    print("🚀 WORKING BACKEND WITH FIREBASE STARTED")
    print("="*60)
    
    # Initialize Firebase if available
    if firebase_manager:
        try:
            connected = await firebase_manager.initialize()
            if firebase_manager.connected:
                print("✅✅✅ Firebase CONNECTED successfully!")
                print(f"   Project: {firebase_manager.project_id}")
            else:
                print("⚠️ Firebase not connected - using memory only")
                print("   Check your serviceAccountKey.json file")
        except Exception as e:
            print(f"❌ Firebase init error: {e}")
    else:
        print("⚠️ Firebase manager not available - running in memory mode")
    
    print(f"📍 API: http://localhost:8000")
    print("="*60 + "\n")
    yield
    print("\n👋 Shutting down...")

# Create app
app = FastAPI(
    title="Working IoT AI Backend with Firebase",
    version="3.0.0",
    lifespan=lifespan
)

# CORS - allow everything
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== ROOT ENDPOINT ====================

@app.get("/")
async def root():
    """Root endpoint showing all available endpoints"""
    return {
        "system": "Working IoT AI Backend with Firebase",
        "version": "3.0.0",
        "status": "running",
        "firebase": "connected" if firebase_manager and firebase_manager.connected else "simulated",
        "uptime": int(time.time() - app_start_time),
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "health": "/health",
            "mode_current": "/mode/current",
            "mode_switch": "/mode/{mode}",
            "sensors": "/sensors",
            "sensor_detail": "/sensor/{sensor_id}",
            "sensor_data": "/sensor/data (POST)",
            "firebase_status": "/firebase/status",
            "test_firebase": "/test/firebase"
        },
        "stats": {
            "total_sensors": len(sensor_registry),
            "total_readings": len(sensor_data_store)
        }
    }

# ==================== MODE ENDPOINTS ====================

@app.get("/mode/current")
async def get_current_mode():
    """Get current mode - ALWAYS returns 200 OK"""
    logger.info("✅ /mode/current called - returning 200 OK")
    return {
        "mode": "ai",
        "backend_mode": "ai_optimized",
        "timestamp": datetime.now().isoformat(),
        "status": "success"
    }

@app.get("/mode/{mode}")
async def switch_mode(mode: str):
    """Switch between modes"""
    if mode not in ["ai", "direct"]:
        return {
            "mode": "ai",
            "status": "error",
            "message": "Invalid mode, defaulting to ai"
        }
    
    # Update Firebase mode if connected
    if firebase_manager and firebase_manager.connected:
        backend_mode = "ai_optimized" if mode == "ai" else "direct"
        try:
            await firebase_manager.switch_mode(backend_mode)
            logger.info(f"✅ Firebase mode updated to: {backend_mode}")
        except Exception as e:
            logger.error(f"❌ Firebase mode switch failed: {e}")
    
    logger.info(f"🔄 Switched to {mode} mode")
    return {
        "status": "success",
        "mode": mode,
        "timestamp": datetime.now().isoformat()
    }

# ==================== HEALTH ENDPOINT ====================

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "firebase": "connected" if firebase_manager and firebase_manager.connected else "simulated",
        "timestamp": datetime.now().isoformat(),
        "uptime": int(time.time() - app_start_time),
        "current_mode": "ai",
        "sensor_count": len(sensor_registry)
    }

# ==================== SENSOR ENDPOINTS ====================

@app.get("/sensors")
async def get_sensors():
    """Get all registered sensors"""
    sensors_list = []
    for sensor_id, info in sensor_registry.items():
        sensors_list.append({
            "id": sensor_id,
            "type": info.get("type", "unknown"),
            "last_seen": info.get("last_seen", "never"),
            "status": "active",
            "message_count": info.get("message_count", 0)
        })
    
    # Sort by last seen (most recent first)
    sensors_list.sort(key=lambda x: x.get('last_seen', ''), reverse=True)
    
    logger.info(f"📊 Returning {len(sensors_list)} sensors")
    
    return {
        "timestamp": datetime.now().isoformat(),
        "total_sensors": len(sensors_list),
        "sensors": sensors_list
    }

@app.get("/sensor/{sensor_id}")
async def get_sensor_data(sensor_id: str, limit: int = 10):
    """Get data for a specific sensor"""
    # Try to get from Firebase first (if connected)
    firebase_data = []
    if firebase_manager and firebase_manager.connected:
        try:
            firebase_data = await firebase_manager.get_sensor_data(sensor_id, limit=limit)
            logger.info(f"📥 Retrieved {len(firebase_data)} records from Firebase for {sensor_id}")
        except Exception as e:
            logger.warning(f"⚠️ Firebase fetch failed: {e}")
    
    # Also get from memory (for recent data)
    memory_data = [d for d in sensor_data_store if d.get("sensor_id") == sensor_id]
    memory_data.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
    
    # Combine both sources (prioritize Firebase if available)
    if firebase_data:
        return {
            "sensor_id": sensor_id,
            "count": len(firebase_data),
            "data": firebase_data[:limit],
            "source": "firebase"
        }
    else:
        return {
            "sensor_id": sensor_id,
            "count": len(memory_data),
            "data": memory_data[:limit],
            "source": "memory"
        }

@app.post("/sensor/data")
async def receive_sensor_data(request: Request):
    """Main endpoint for receiving sensor data"""
    try:
        # Parse JSON data
        data = await request.json()
        
        # Get sensor info
        sensor_id = data.get("sensor_id")
        sensor_type = data.get("sensor_type")
        
        if not sensor_id or not sensor_type:
            logger.error(f"❌ Missing sensor_id or sensor_type in data: {data}")
            return {
                "status": "error",
                "message": "Missing sensor_id or sensor_type"
            }
        
        # Add received timestamp
        data["received_at"] = datetime.now().isoformat()
        data["received_timestamp"] = int(time.time() * 1000)
        
        # Store data in memory
        sensor_data_store.append(data)
        if len(sensor_data_store) > MAX_STORE_SIZE:
            sensor_data_store.pop(0)
        
        # Update or create sensor registry
        if sensor_id not in sensor_registry:
            sensor_registry[sensor_id] = {
                "type": sensor_type,
                "first_seen": datetime.now().isoformat(),
                "last_seen": datetime.now().isoformat(),
                "message_count": 1,
                "last_data": data
            }
            logger.info(f"✅✅✅ NEW SENSOR REGISTERED: {sensor_id} ({sensor_type})")
            logger.info(f"📊 TOTAL SENSORS NOW: {len(sensor_registry)}")
        else:
            sensor_registry[sensor_id]["last_seen"] = datetime.now().isoformat()
            sensor_registry[sensor_id]["message_count"] += 1
            sensor_registry[sensor_id]["last_data"] = data
            logger.info(f"✅ Data from {sensor_id} ({sensor_type}) - Total messages: {sensor_registry[sensor_id]['message_count']}")
        
        logger.info(f"📊 TOTAL SENSORS: {len(sensor_registry)}, TOTAL READINGS: {len(sensor_data_store)}")
        logger.info(f"📋 Current sensors in registry: {list(sensor_registry.keys())}")
        
        # ========== FIREBASE STORAGE ==========
        firebase_status = "not_attempted"
        firebase_key = None
        
        if firebase_manager and firebase_manager.connected:
            try:
                # Determine mode
                mode = "ai_optimized"  # Default for now
                
                print("\n" + "="*60)
                print("🔥 ATTEMPTING FIREBASE STORAGE")
                print("="*60)
                print(f"🔥 Mode: {mode}")
                print(f"🔥 Sensor ID: {sensor_id}")
                print("="*60)
                
                # METHOD 1: Store in table format (primary)
                key1 = await firebase_manager.store_sensor_data_table_format(data, mode=mode)
                if key1:
                    print(f"✅ Table format success: {key1}")
                    firebase_key = key1
                    firebase_status = "success"
                else:
                    print("❌ Table format failed")
                
                # METHOD 2: Store in mode format (backup)
                key2 = await firebase_manager.store_sensor_data(data, mode=mode)
                if key2:
                    print(f"✅ Mode format success: {key2}")
                    firebase_status = "success"
                    if not firebase_key:
                        firebase_key = key2
                else:
                    print("❌ Mode format failed")
                
                if firebase_key:
                    logger.info(f"✅ Stored in Firebase: {firebase_key}")
                    print(f"✅ Firebase storage successful!")
                else:
                    firebase_status = "failed"
                    print("❌ Both storage methods failed")
                    
            except Exception as e:
                logger.error(f"❌ Firebase store error: {e}")
                firebase_status = f"error: {str(e)}"
                import traceback
                traceback.print_exc()
                print(f"❌ Firebase exception: {e}")
        else:
            firebase_status = "firebase_not_connected"
            if not firebase_manager:
                print("⚠️ Firebase manager not available")
            elif not firebase_manager.connected:
                print("⚠️ Firebase not connected - check credentials")
        
        return {
            "status": "success",
            "mode": "ai",
            "firebase": firebase_status,
            "firebase_key": firebase_key,
            "message": "Data received",
            "timestamp": datetime.now().isoformat(),
            "sensor_id": sensor_id,
            "total_sensors": len(sensor_registry)
        }
        
    except Exception as e:
        logger.error(f"❌ Error processing sensor data: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": str(e)
        }

# ==================== FIREBASE SPECIFIC ENDPOINTS ====================

@app.get("/firebase/status")
async def firebase_status():
    """Check Firebase connection status"""
    if not firebase_manager:
        return {
            "connected": False,
            "reason": "Firebase manager not loaded",
            "file_exists": os.path.exists("firebase_manager.py"),
            "credentials_exist": os.path.exists("firebase_config/serviceAccountKey.json")
        }
    
    return {
        "connected": firebase_manager.connected,
        "mode": firebase_manager.mode if hasattr(firebase_manager, 'mode') else "unknown",
        "project_id": firebase_manager.project_id if hasattr(firebase_manager, 'project_id') else "unknown",
        "class_loaded": True
    }

@app.get("/test/firebase")
async def test_firebase_endpoint():
    """Test Firebase connection with a test write"""
    if not firebase_manager or not firebase_manager.connected:
        return {
            "status": "error",
            "message": "Firebase not connected",
            "firebase_available": firebase_manager is not None,
            "firebase_connected": firebase_manager.connected if firebase_manager else False
        }
    
    try:
        test_data = {
            "sensor_id": "api_test",
            "sensor_type": "test",
            "message": "Test from API endpoint",
            "timestamp": int(time.time() * 1000),
            "test_time": datetime.now().isoformat()
        }
        
        print("\n" + "="*50)
        print("🧪 TESTING FIREBASE FROM API ENDPOINT")
        print("="*50)
        
        key = await firebase_manager.store_sensor_data(test_data, mode="test")
        
        if key:
            print(f"✅ Test write successful: {key}")
            return {
                "status": "success",
                "message": "Test data written to Firebase",
                "key": key,
                "project": firebase_manager.project_id
            }
        else:
            print("❌ Test write failed - no key returned")
            return {
                "status": "error",
                "message": "Test write failed - no key returned"
            }
    except Exception as e:
        print(f"❌ Test write error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": str(e)
        }

# ==================== DEBUG ENDPOINTS ====================

@app.get("/debug/info")
async def debug_info():
    """Debug information"""
    return {
        "timestamp": datetime.now().isoformat(),
        "uptime": int(time.time() - app_start_time),
        "sensor_registry": sensor_registry,
        "total_readings": len(sensor_data_store),
        "recent_readings": sensor_data_store[-5:] if sensor_data_store else [],
        "firebase_connected": firebase_manager.connected if firebase_manager else False,
        "firebase_project": firebase_manager.project_id if firebase_manager and hasattr(firebase_manager, 'project_id') else None
    }

@app.get("/debug/last-data")
async def get_last_data():
    """Get last 10 data points"""
    return {
        "timestamp": datetime.now().isoformat(),
        "count": len(sensor_data_store),
        "data": sensor_data_store[-10:] if sensor_data_store else []
    }

@app.get("/debug/sensors")
async def debug_sensors():
    """Debug endpoint for sensors"""
    return {
        "timestamp": datetime.now().isoformat(),
        "sensor_registry": sensor_registry,
        "sensor_count": len(sensor_registry)
    }

# ==================== MAIN ENTRY POINT ====================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 WORKING BACKEND WITH FIREBASE")
    print("="*60)
    print("📍 API: http://localhost:8000")
    print("📍 Health: http://localhost:8000/health")
    print("📍 Sensors: http://localhost:8000/sensors")
    print("📍 Firebase Status: http://localhost:8000/firebase/status")
    print("📍 Test Firebase: http://localhost:8000/test/firebase")
    print("📍 Debug: http://localhost:8000/debug/info")
    print("="*60 + "\n")
    
    uvicorn.run(
        "main_working:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )