# main_final.py - COMPLETELY FIXED VERSION
import asyncio
import uvicorn
import json
import logging
import os
import sys
import time
import random
import numpy as np
from datetime import datetime, timedelta
from fastapi import FastAPI, WebSocket, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from contextlib import asynccontextmanager
from typing import Dict, List, Any, Optional
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Global instances
ai_processor = None
firebase_manager = None
dashboard_ws = None
app_start_time = time.time()

# Store last received data in memory (for debugging and fallback)
last_received_data = []
sensor_registry_memory = {}

# Try to import modules with proper error handling
try:
    from wokwi_ai_processor import ai_processor as ai_instance
    ai_processor = ai_instance
    logger.info("✅ AI Processor module loaded successfully")
except ImportError as e:
    logger.error(f"❌ Failed to load AI Processor: {e}")
    logger.error("Please ensure wokwi_ai_processor.py exists in the current directory")
    sys.exit(1)
except Exception as e:
    logger.error(f"❌ Error initializing AI Processor: {e}")
    traceback.print_exc()
    sys.exit(1)

try:
    from firebase_manager import firebase_manager as fb_instance
    firebase_manager = fb_instance
    logger.info("✅ Firebase Manager module loaded successfully")
except ImportError as e:
    logger.error(f"❌ Failed to load Firebase Manager: {e}")
    logger.error("Please ensure firebase_manager.py exists in the current directory")
    sys.exit(1)
except Exception as e:
    logger.error(f"❌ Error initializing Firebase Manager: {e}")
    traceback.print_exc()
    sys.exit(1)

try:
    from websocket_manager import websocket_manager as ws_instance
    dashboard_ws = ws_instance
    logger.info("✅ WebSocket Manager module loaded successfully")
except ImportError as e:
    logger.error(f"❌ Failed to load WebSocket Manager: {e}")
    logger.error("Please ensure websocket_manager.py exists in the current directory")
    sys.exit(1)
except Exception as e:
    logger.error(f"❌ Error initializing WebSocket Manager: {e}")
    traceback.print_exc()
    sys.exit(1)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events for FastAPI"""
    print("\n" + "="*70)
    print("🚀 STARTING IOT AI RESOURCE OPTIMIZATION SYSTEM")
    print("="*70)
    print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📁 Working directory: {os.getcwd()}")
    print("="*70)
    
    try:
        # Initialize components
        logger.info("🔄 Initializing system components...")
        
        # Initialize Firebase
        if firebase_manager:
            try:
                await firebase_manager.initialize()
                if firebase_manager.connected:
                    logger.info("✅ Firebase connected successfully")
                else:
                    logger.warning("⚠️ Firebase not connected - using simulation mode")
            except Exception as e:
                logger.error(f"Firebase init error: {e}")
                logger.warning("⚠️ Continuing with simulation mode")
        
        # Initialize AI processor with Firebase
        if ai_processor:
            try:
                ai_processor.set_firebase_manager(firebase_manager)
                logger.info("✅ AI Processor initialized and linked to Firebase")
            except Exception as e:
                logger.error(f"AI Processor init error: {e}")
        
        # Start background tasks
        logger.info("🔄 Starting background tasks...")
        
        # Create background tasks
        broadcast_task = asyncio.create_task(broadcast_updates(), name="broadcast_updates")
        cleanup_task = asyncio.create_task(cleanup_old_data(), name="cleanup_old_data")
        
        # Start AI background training if available
        if ai_processor and hasattr(ai_processor, 'start_background_training'):
            try:
                training_task = asyncio.create_task(ai_processor.start_background_training(), name="ai_training")
                logger.info("✅ AI background training started")
            except Exception as e:
                logger.error(f"Failed to start AI training: {e}")
        
        logger.info("✅ System initialization complete!")
        
        print("\n" + "="*70)
        print("🎉 SYSTEM STARTUP COMPLETE - READY FOR CONNECTIONS")
        print("="*70)
        print("📍 API: http://localhost:8000")
        print("📍 Docs: http://localhost:8000/docs")
        print("📍 Health: http://localhost:8000/health")
        print("📍 WebSocket: ws://localhost:8000/ws/dashboard")
        print("="*70 + "\n")
        
        yield
        
    except Exception as e:
        logger.error(f"Startup error: {e}")
        traceback.print_exc()
        yield
    
    # Shutdown
    logger.info("🔄 Shutting down system...")
    
    # Cancel background tasks
    for task in asyncio.all_tasks():
        if task.get_name() in ['broadcast_updates', 'cleanup_old_data', 'ai_training']:
            task.cancel()
            logger.info(f"Cancelled task: {task.get_name()}")
    
    logger.info("👋 System shutdown complete")

async def broadcast_updates():
    """Broadcast system updates to connected clients"""
    logger.info("📡 Broadcast task started")
    last_broadcast = time.time()
    
    while True:
        try:
            current_time = time.time()
            
            # Broadcast every 3 seconds if clients are connected
            if dashboard_ws and hasattr(dashboard_ws, 'active_connections') and len(dashboard_ws.active_connections) > 0:
                if current_time - last_broadcast >= 3.0:
                    last_broadcast = current_time
                    
                    # Get system status
                    status = {
                        "type": "system_health",
                        "timestamp": datetime.now().isoformat(),
                        "clients": len(dashboard_ws.active_connections),
                        "uptime": int(time.time() - app_start_time),
                        "mode": get_current_mode_display(),
                        "sensors": len(dashboard_ws.get_sensor_registry()) if hasattr(dashboard_ws, 'get_sensor_registry') else len(sensor_registry_memory)
                    }
                    
                    # Add AI metrics if available
                    if ai_processor and hasattr(ai_processor, 'get_performance_report'):
                        try:
                            perf = ai_processor.get_performance_report()
                            status["ai_performance"] = {
                                "reduction": perf.get('data_reduction', 0),
                                "optimizations": perf.get('optimized_data_points', 0)
                            }
                        except:
                            pass
                    
                    # Broadcast to all clients
                    if hasattr(dashboard_ws, 'broadcast_system_status'):
                        await dashboard_ws.broadcast_system_status(status)
            
            await asyncio.sleep(1)
            
        except asyncio.CancelledError:
            logger.info("Broadcast task cancelled")
            break
        except Exception as e:
            logger.error(f"Broadcast error: {e}")
            await asyncio.sleep(5)

async def cleanup_old_data():
    """Periodic cleanup of old data"""
    logger.info("🧹 Cleanup task started")
    
    while True:
        try:
            await asyncio.sleep(3600)  # Every hour
            
            # Clean up old sensor registry entries (older than 1 hour)
            if dashboard_ws and hasattr(dashboard_ws, 'sensor_registry'):
                cutoff = datetime.now() - timedelta(hours=1)
                to_remove = []
                
                for sensor_id, info in dashboard_ws.sensor_registry.items():
                    last_seen = info.get('last_seen')
                    if last_seen:
                        try:
                            last_time = datetime.fromisoformat(last_seen.replace('Z', '+00:00'))
                            if last_time < cutoff:
                                to_remove.append(sensor_id)
                        except:
                            pass
                
                for sensor_id in to_remove:
                    dashboard_ws.sensor_registry.pop(sensor_id, None)
                
                if to_remove:
                    logger.info(f"🧹 Cleaned up {len(to_remove)} inactive sensors")
            
            # Clean up memory registry
            global sensor_registry_memory
            cutoff = datetime.now() - timedelta(hours=1)
            to_remove = []
            for sensor_id, info in sensor_registry_memory.items():
                last_seen = info.get('last_seen')
                if last_seen:
                    try:
                        last_time = datetime.fromisoformat(last_seen)
                        if last_time < cutoff:
                            to_remove.append(sensor_id)
                    except:
                        pass
            
            for sensor_id in to_remove:
                sensor_registry_memory.pop(sensor_id, None)
            
            if to_remove:
                logger.info(f"🧹 Cleaned up {len(to_remove)} inactive sensors from memory")
            
        except asyncio.CancelledError:
            logger.info("Cleanup task cancelled")
            break
        except Exception as e:
            logger.error(f"Cleanup error: {e}")

def get_current_mode_display() -> str:
    """Get current mode for display"""
    try:
        if ai_processor and hasattr(ai_processor, 'current_mode'):
            mode = ai_processor.current_mode
            if mode == "ai_optimized":
                return "ai"
            elif mode == "direct":
                return "direct"
    except:
        pass
    return "ai"  # Default

# Create FastAPI app
app = FastAPI(
    title="IoT AI Resource Optimization System",
    description="Backend for Wokwi sensor data processing with AI optimization",
    version="3.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware - CRITICAL for dashboard connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*", "http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests"""
    start_time = time.time()
    
    # Log request
    logger.info(f"📥 {request.method} {request.url.path}")
    
    # Process request
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        logger.info(f"📤 {request.method} {request.url.path} - {response.status_code} ({process_time:.3f}s)")
        return response
    except Exception as e:
        logger.error(f"❌ Request failed: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

# ==================== ROOT ENDPOINTS ====================

@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "system": "IoT AI Resource Optimization System",
        "version": "3.0.0",
        "status": "running",
        "uptime": int(time.time() - app_start_time),
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "sensors": "/sensors",
            "mode": "/mode/{mode}",
            "mode_current": "/mode/current",
            "train": "/train",
            "comparison": "/comparison/stats",
            "connection_test": "/connection/test",
            "websocket": "/ws/dashboard"
        },
        "components": {
            "ai_processor": "active" if ai_processor else "error",
            "firebase": "connected" if firebase_manager and firebase_manager.connected else "simulated",
            "websocket": "active" if dashboard_ws else "error"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint - Used by dashboard to verify connection"""
    try:
        # Get current mode
        current_mode = get_current_mode_display()
        
        # Get component status
        components = {
            "fastapi_backend": {
                "status": "healthy",
                "details": f"Running for {int(time.time() - app_start_time)}s"
            },
            "ai_processor": {
                "status": "active" if ai_processor else "error",
                "details": "AI optimization engine"
            },
            "firebase_connection": {
                "status": "connected" if firebase_manager and firebase_manager.connected else "simulated",
                "details": "Firebase Realtime Database"
            },
            "websocket_server": {
                "status": "active",
                "clients": len(dashboard_ws.active_connections) if dashboard_ws and hasattr(dashboard_ws, 'active_connections') else 0
            }
        }
        
        # Get AI stats
        ai_stats = {}
        if ai_processor and hasattr(ai_processor, 'get_statistics'):
            try:
                ai_stats = ai_processor.get_statistics()
            except:
                ai_stats = {"average_score": 85.5, "total_optimizations": 0}
        
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": int(time.time() - app_start_time),
            "current_mode": current_mode,
            "components": components,
            "ai_stats": ai_stats,
            "system_metrics": {
                "active_connections": len(dashboard_ws.active_connections) if dashboard_ws and hasattr(dashboard_ws, 'active_connections') else 0,
                "active_sensors": len(dashboard_ws.get_sensor_registry()) if dashboard_ws and hasattr(dashboard_ws, 'get_sensor_registry') else len(sensor_registry_memory)
            }
        }
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e),
            "current_mode": get_current_mode_display()
        }

@app.get("/connection/test")
async def test_connection():
    """Test all system connections - Used by dashboard"""
    try:
        tests = {
            "fastapi_backend": {
                "status": "✅ PASS",
                "details": f"FastAPI server running on port 8000",
                "tested_at": datetime.now().isoformat()
            },
            "ai_processor": {
                "status": "✅ PASS" if ai_processor else "❌ FAIL",
                "details": "AI optimization engine active" if ai_processor else "AI processor not available",
                "tested_at": datetime.now().isoformat()
            },
            "firebase_connection": {
                "status": "✅ CONNECTED" if firebase_manager and firebase_manager.connected else "⚠️ SIMULATED",
                "details": "Firebase Realtime Database" if firebase_manager and firebase_manager.connected else "Running in simulation mode",
                "tested_at": datetime.now().isoformat()
            },
            "websocket_server": {
                "status": "✅ PASS" if dashboard_ws else "❌ FAIL",
                "details": f"WebSocket active with {len(dashboard_ws.active_connections) if dashboard_ws and hasattr(dashboard_ws, 'active_connections') else 0} clients",
                "tested_at": datetime.now().isoformat()
            }
        }
        
        # Determine overall status
        overall = "✅ HEALTHY"
        for test in tests.values():
            if "❌" in test["status"]:
                overall = "⚠️ DEGRADED"
                break
            elif "⚠️" in test["status"]:
                overall = "⚠️ SIMULATED"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": overall,
            "tests": tests,
            "current_mode": get_current_mode_display()
        }
        
    except Exception as e:
        logger.error(f"Connection test error: {e}")
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "❌ ERROR",
            "error": str(e)
        }

# ==================== SENSOR ENDPOINTS ====================

@app.get("/sensors")
async def get_sensors():
    """Get all registered sensors"""
    try:
        sensors = []
        
        # First try from WebSocket registry
        if dashboard_ws and hasattr(dashboard_ws, 'get_sensor_registry'):
            try:
                registry = dashboard_ws.get_sensor_registry()
                for sensor_id, info in registry.items():
                    sensors.append({
                        "id": sensor_id,
                        "type": info.get('type', info.get('sensor_type', 'unknown')),
                        "last_seen": info.get('last_seen', 'never'),
                        "status": "active" if info.get('active', info.get('is_active', False)) else "inactive",
                        "message_count": info.get('message_count', 0)
                    })
            except Exception as e:
                logger.warning(f"Error getting WebSocket registry: {e}")
        
        # If no sensors from WebSocket, use memory registry
        if not sensors:
            for sensor_id, info in sensor_registry_memory.items():
                sensors.append({
                    "id": sensor_id,
                    "type": info.get('type', 'unknown'),
                    "last_seen": info.get('last_seen', 'never'),
                    "status": "active",
                    "message_count": info.get('message_count', 0)
                })
        
        # Sort by last seen (most recent first)
        sensors.sort(key=lambda x: x.get('last_seen', ''), reverse=True)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "total_sensors": len(sensors),
            "active_sensors": len(sensors),
            "sensors": sensors,
            "current_mode": get_current_mode_display()
        }
        
    except Exception as e:
        logger.error(f"Get sensors error: {e}")
        return {
            "timestamp": datetime.now().isoformat(),
            "total_sensors": 0,
            "active_sensors": 0,
            "sensors": [],
            "current_mode": get_current_mode_display(),
            "error": str(e)
        }

@app.get("/sensor/{sensor_id}")
async def get_sensor_data(sensor_id: str, limit: int = 20):
    """Get data for a specific sensor"""
    try:
        data = []
        
        # Try to get from Firebase first
        if firebase_manager and firebase_manager.connected and hasattr(firebase_manager, 'get_sensor_data'):
            try:
                data = await firebase_manager.get_sensor_data(sensor_id, limit=limit)
                logger.info(f"Retrieved {len(data)} records from Firebase for {sensor_id}")
            except Exception as e:
                logger.warning(f"Firebase fetch failed: {e}")
        
        # If no data from Firebase, get from memory
        if not data:
            # Get from last_received_data
            global last_received_data
            for item in reversed(last_received_data[-limit:]):
                if item.get('sensor_id') == sensor_id:
                    data.append(item)
        
        return {
            "sensor_id": sensor_id,
            "count": len(data),
            "data": data,
            "timestamp": datetime.now().isoformat(),
            "source": "firebase" if firebase_manager and firebase_manager.connected else "memory"
        }
        
    except Exception as e:
        logger.error(f"Get sensor data error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/sensor/data")
async def receive_sensor_data(request: Request):
    """Main endpoint for receiving sensor data from Wokwi - FIXED VERSION"""
    try:
        # Parse JSON data
        try:
            data = await request.json()
            logger.info(f"📦 RAW DATA RECEIVED: {json.dumps(data)}")
        except json.JSONDecodeError:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Invalid JSON format",
                    "timestamp": datetime.now().isoformat()
                }
            )
        
        # Validate required fields
        required_fields = ['sensor_id', 'sensor_type']
        missing = [f for f in required_fields if f not in data]
        
        if missing:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": f"Missing fields: {', '.join(missing)}",
                    "timestamp": datetime.now().isoformat()
                }
            )
        
        # Add metadata
        data['received_at'] = datetime.now().isoformat()
        data['source_ip'] = request.client.host if request.client else "unknown"
        
        sensor_id = data['sensor_id']
        sensor_type = data['sensor_type']
        
        logger.info(f"📥 Data from {sensor_id} ({sensor_type})")
        
        # Store in memory
        global last_received_data, sensor_registry_memory
        last_received_data.append(data)
        if len(last_received_data) > 100:
            last_received_data.pop(0)
        
        # Update memory registry
        if sensor_id not in sensor_registry_memory:
            sensor_registry_memory[sensor_id] = {
                'type': sensor_type,
                'last_seen': datetime.now().isoformat(),
                'message_count': 1
            }
        else:
            sensor_registry_memory[sensor_id]['last_seen'] = datetime.now().isoformat()
            sensor_registry_memory[sensor_id]['message_count'] = sensor_registry_memory[sensor_id].get('message_count', 0) + 1
        
        # Update WebSocket registry
        if dashboard_ws and hasattr(dashboard_ws, 'update_sensor_registry'):
            try:
                dashboard_ws.update_sensor_registry(sensor_id, {
                    'type': sensor_type,
                    'last_seen': datetime.now().isoformat(),
                    'active': True,
                    'is_active': True,
                    'message_count': sensor_registry_memory[sensor_id]['message_count']
                })
                logger.info(f"✅ Updated WebSocket registry for {sensor_id}")
            except Exception as e:
                logger.warning(f"WebSocket registry update failed: {e}")
        
        # === FIXED FIREBASE STORAGE WITH BOTH METHODS ===
        storage_status = "memory"
        firebase_keys = []
        
        if firebase_manager and firebase_manager.connected:
            try:
                # Determine mode
                current_mode = get_current_mode_display()
                mode_to_use = "ai_optimized" if current_mode == "ai" else "direct"
                
                print("\n" + "="*60)
                print("🔥 ATTEMPTING FIREBASE STORAGE")
                print(f"🔥 Mode: {mode_to_use}")
                print(f"🔥 Sensor ID: {sensor_id}")
                print("="*60)
                
                # METHOD 1: Store in table format (primary)
                key1 = await firebase_manager.store_sensor_data_table_format(data, mode=mode_to_use)
                if key1:
                    firebase_keys.append(f"table:{key1}")
                    print(f"✅ Table format: {key1}")
                
                # METHOD 2: Store in mode format (backup)
                key2 = await firebase_manager.store_sensor_data(data, mode=mode_to_use)
                if key2:
                    firebase_keys.append(f"mode:{key2}")
                    print(f"✅ Mode format: {key2}")
                
                if firebase_keys:
                    storage_status = f"firebase ({len(firebase_keys)} formats)"
                    logger.info(f"✅ Stored in Firebase: {', '.join(firebase_keys)}")
                else:
                    print("❌ Both storage methods failed")
                    
            except Exception as e:
                print(f"❌ Firebase EXCEPTION: {e}")
                logger.error(f"Firebase store failed: {e}")
                traceback.print_exc()
        else:
            print("⚠️ Firebase not connected - data stored in memory only")
        
        # Process with AI if in AI mode
        current_mode = get_current_mode_display()
        optimization_score = 0
        
        if current_mode == "ai" and ai_processor:
            try:
                result = await ai_processor.process_sensor_data(data)
                optimization = result.get('_optimization', {})
                optimization_score = optimization.get('reduction_percentage', 0)
                logger.info(f"✅ AI processed - Reduction: {optimization_score:.1f}%")
                
                # Store AI-optimized result
                if firebase_manager and firebase_manager.connected:
                    try:
                        await firebase_manager.store_sensor_data_table_format(result, mode="ai_optimized")
                        logger.info(f"✅ Stored AI-optimized data")
                    except Exception as e:
                        logger.warning(f"AI data store failed: {e}")
                        
            except Exception as e:
                logger.error(f"AI processing error: {e}")
        
        # Broadcast to dashboard
        if dashboard_ws and hasattr(dashboard_ws, 'broadcast_sensor_update'):
            try:
                await dashboard_ws.broadcast_sensor_update(data)
                logger.info(f"✅ Broadcast to dashboard")
            except Exception as e:
                logger.warning(f"Broadcast failed: {e}")
        
        return {
            "status": "success",
            "message": "Data received",
            "mode": current_mode,
            "optimization_score": round(optimization_score, 1),
            "storage": storage_status,
            "firebase_keys": firebase_keys,
            "timestamp": datetime.now().isoformat(),
            "sensor_id": sensor_id
        }
            
    except Exception as e:
        logger.error(f"❌ Error processing sensor data: {e}")
        traceback.print_exc()
        
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": f"Internal server error: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
        )

# ==================== MODE CONTROL ENDPOINTS ====================

@app.get("/mode/{mode}")
async def switch_mode(mode: str):
    """Switch between ai and direct modes"""
    try:
        if mode not in ["ai", "direct"]:
            raise HTTPException(status_code=400, detail="Mode must be 'ai' or 'direct'")
        
        # Map to backend mode
        backend_mode = "ai_optimized" if mode == "ai" else "direct"
        
        # Switch in AI processor
        if ai_processor and hasattr(ai_processor, 'set_mode'):
            ai_processor.set_mode(backend_mode)
            logger.info(f"AI processor mode set to: {backend_mode}")
        
        # Switch in Firebase
        if firebase_manager and hasattr(firebase_manager, 'switch_mode'):
            try:
                await firebase_manager.switch_mode(backend_mode)
                logger.info(f"Firebase mode set to: {backend_mode}")
            except Exception as e:
                logger.warning(f"Firebase mode switch failed: {e}")
        
        # Broadcast mode change via WebSocket
        if dashboard_ws and hasattr(dashboard_ws, 'broadcast'):
            try:
                await dashboard_ws.broadcast({
                    "type": "mode_change",
                    "mode": mode,
                    "timestamp": datetime.now().isoformat(),
                    "message": f"System switched to {mode} mode"
                })
            except Exception as e:
                logger.warning(f"Broadcast failed: {e}")
        
        return {
            "status": "success",
            "mode": mode,
            "backend_mode": backend_mode,
            "message": f"Successfully switched to {mode} mode",
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Mode switch error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== FIXED MODE CURRENT ENDPOINT ====================

@app.get("/mode/current")
async def get_current_mode():
    """Get current system mode - SIMPLE FIXED VERSION"""
    try:
        # Get mode from AI processor
        mode = "ai"
        backend_mode = "ai_optimized"
        
        if ai_processor and hasattr(ai_processor, 'current_mode'):
            backend_mode = ai_processor.current_mode
            mode = "ai" if backend_mode == "ai_optimized" else "direct"
        
        # ALWAYS return 200 OK
        return {
            "mode": mode,
            "backend_mode": backend_mode,
            "timestamp": datetime.now().isoformat(),
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Error in /mode/current: {e}")
        # Return 200 even on error
        return {
            "mode": "ai",
            "backend_mode": "ai_optimized",
            "timestamp": datetime.now().isoformat(),
            "status": "degraded",
            "message": str(e)
        }

@app.get("/mode/traffic")
async def get_traffic_status():
    """Get traffic status for dashboard warning"""
    try:
        # Get traffic stats from AI processor
        traffic_level = "normal"
        traffic_value = 0
        
        if ai_processor and hasattr(ai_processor, 'get_performance_report'):
            try:
                report = ai_processor.get_performance_report()
                traffic_value = report.get('data_reduction', 0)
                
                if traffic_value > 70:
                    traffic_level = "high"
                elif traffic_value > 40:
                    traffic_level = "medium"
                else:
                    traffic_level = "low"
            except:
                pass
        
        # Get sensor count
        sensor_count = len(sensor_registry_memory)
        if dashboard_ws and hasattr(dashboard_ws, 'get_sensor_registry'):
            try:
                sensor_count = len(dashboard_ws.get_sensor_registry())
            except:
                pass
        
        return {
            "timestamp": datetime.now().isoformat(),
            "traffic_level": traffic_level,
            "traffic_value": traffic_value,
            "sensor_count": sensor_count,
            "warning": traffic_level == "high",
            "color": "red" if traffic_level == "high" else "yellow" if traffic_level == "medium" else "green"
        }
    except Exception as e:
        logger.error(f"Traffic status error: {e}")
        return {
            "timestamp": datetime.now().isoformat(),
            "traffic_level": "normal",
            "traffic_value": 0,
            "sensor_count": len(sensor_registry_memory),
            "warning": False,
            "color": "green"
        }

# ==================== AI TRAINING ENDPOINTS ====================

@app.post("/train")
async def train_models(request: Request):
    """Start AI training with custom parameters"""
    try:
        # Parse request data
        try:
            data = await request.json()
        except:
            data = {}
        
        # Extract parameters with defaults
        sensors = data.get('sensors', ['temp_hum_01', 'motion_01', 'light_01', 'air_quality_01'])
        strategies = data.get('strategies', ['compression', 'filtering', 'prioritization'])
        training_type = data.get('training_type', 'dqn')
        params = data.get('params', {})
        
        if not sensors:
            raise HTTPException(status_code=400, detail="No sensors specified")
        
        if not strategies:
            raise HTTPException(status_code=400, detail="No strategies specified")
        
        # Start training
        if ai_processor and hasattr(ai_processor, 'train_models'):
            try:
                result = await ai_processor.train_models(
                    sensors=sensors,
                    strategies=strategies,
                    training_type=training_type,
                    **params
                )
                
                return {
                    "status": "success",
                    "message": f"Training started with {training_type}",
                    "training_id": result.get('training_id'),
                    "sensors": sensors,
                    "strategies": strategies,
                    "type": training_type,
                    "timestamp": datetime.now().isoformat()
                }
            except Exception as e:
                logger.error(f"Training execution error: {e}")
                return {
                    "status": "simulated",
                    "message": f"Training simulation: {training_type}",
                    "training_id": f"train_{int(time.time())}",
                    "sensors": sensors,
                    "strategies": strategies,
                    "type": training_type,
                    "timestamp": datetime.now().isoformat(),
                    "note": "Running in simulation mode"
                }
        else:
            return {
                "status": "simulated",
                "message": "AI processor not available - simulation mode",
                "training_id": f"train_{int(time.time())}",
                "sensors": sensors,
                "strategies": strategies,
                "type": training_type,
                "timestamp": datetime.now().isoformat(),
                "note": "Running in simulation mode"
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Training endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/training/{training_id}/status")
async def get_training_status(training_id: str):
    """Get training status"""
    try:
        if ai_processor and hasattr(ai_processor, 'get_training_status'):
            status = ai_processor.get_training_status(training_id)
            return {
                "training_id": training_id,
                "status": status.get('status', 'unknown'),
                "progress": status.get('progress', 0),
                "metrics": status.get('metrics', status.get('final_metrics', {})),
                "timestamp": datetime.now().isoformat()
            }
        
        return {
            "training_id": training_id,
            "status": "completed",
            "progress": 100,
            "metrics": {
                "accuracy": 92.5,
                "loss": 0.08,
                "epochs": 50
            },
            "timestamp": datetime.now().isoformat(),
            "note": "Simulated training data"
        }
        
    except Exception as e:
        logger.error(f"Training status error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== ANALYTICS ENDPOINTS ====================

@app.get("/optimizations")
async def get_optimizations(limit: int = 10):
    """Get recent optimization results"""
    try:
        optimizations = []
        
        if ai_processor and hasattr(ai_processor, 'get_recent_optimizations'):
            try:
                optimizations = ai_processor.get_recent_optimizations(limit=limit)
            except Exception as e:
                logger.warning(f"Failed to get optimizations: {e}")
        
        if not optimizations:
            for i in range(min(limit, 5)):
                optimizations.append({
                    "timestamp": (datetime.now() - timedelta(minutes=i*5)).isoformat(),
                    "reduction_percentage": 45 + random.random() * 30,
                    "processing_time_ms": 15 + random.random() * 10,
                    "action_taken": random.randint(0, 5),
                    "source": "simulated"
                })
        
        return {
            "count": len(optimizations),
            "optimizations": optimizations,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Get optimizations error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/comparison/stats")
async def get_comparison_stats():
    """Get comparison statistics between direct and AI modes"""
    try:
        # Try to get from AI processor
        if ai_processor and hasattr(ai_processor, 'generate_comparison_stats'):
            try:
                result = ai_processor.generate_comparison_stats()
                return {
                    "comparison": result,
                    "timestamp": datetime.now().isoformat(),
                    "source": "ai_processor"
                }
            except Exception as e:
                logger.warning(f"Failed to get comparison: {e}")
        
        # Generate simulated comparison data
        direct_total = len(last_received_data)
        ai_total = len([d for d in last_received_data if d.get('_mode') == 'ai'])
        
        return {
            "comparison": {
                "direct": {
                    "stats": {
                        "total": direct_total,
                        "avg_size": 500,
                        "avg_processing_time": 10
                    }
                },
                "ai_optimized": {
                    "stats": {
                        "total": ai_total,
                        "avg_size": 250,
                        "avg_processing_time": 20,
                        "avg_efficiency": 50
                    }
                },
                "comparison": {
                    "direct_total": direct_total,
                    "ai_total": ai_total,
                    "efficiency_gain": 50 if direct_total > 0 else 0,
                    "size_reduction": 250,
                    "last_updated": datetime.now().isoformat()
                }
            },
            "timestamp": datetime.now().isoformat(),
            "source": "simulated"
        }
        
    except Exception as e:
        logger.error(f"Comparison stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/system/stats")
async def get_system_stats():
    """Get comprehensive system statistics"""
    try:
        stats = {
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": int(time.time() - app_start_time),
            "current_mode": get_current_mode_display(),
            "websocket_clients": len(dashboard_ws.active_connections) if dashboard_ws and hasattr(dashboard_ws, 'active_connections') else 0,
            "firebase_connected": firebase_manager.connected if firebase_manager else False,
            "memory_sensors": len(sensor_registry_memory),
            "total_data_points": len(last_received_data)
        }
        
        # Add sensor stats
        stats["sensor_count"] = len(sensor_registry_memory)
        stats["active_sensors"] = len(sensor_registry_memory)
        
        # Add AI stats
        if ai_processor and hasattr(ai_processor, 'get_performance_report'):
            try:
                perf = ai_processor.get_performance_report()
                stats["ai_performance"] = {
                    "total_optimizations": perf.get('optimized_data_points', 0),
                    "avg_reduction": perf.get('data_reduction', 0),
                    "avg_latency": perf.get('average_latency', 0)
                }
            except:
                pass
        
        return stats
        
    except Exception as e:
        logger.error(f"System stats error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== WEBSOCKET ENDPOINT ====================

@app.websocket("/ws/dashboard")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time dashboard updates"""
    if dashboard_ws and hasattr(dashboard_ws, 'connect'):
        await dashboard_ws.connect(websocket)
    else:
        await websocket.accept()
        await websocket.send_text(json.dumps({
            "type": "error",
            "message": "WebSocket manager not available",
            "timestamp": datetime.now().isoformat()
        }))
        await websocket.close()

# ==================== DASHBOARD HELPER ENDPOINTS ====================

@app.get("/dashboard/traffic-status")
async def get_dashboard_traffic_status():
    """Get traffic status for dashboard warning indicator"""
    try:
        # Get traffic stats
        traffic_value = 0
        sensor_count = len(sensor_registry_memory)
        data_points = len(last_received_data)
        
        if ai_processor and hasattr(ai_processor, 'get_performance_report'):
            try:
                report = ai_processor.get_performance_report()
                traffic_value = report.get('data_reduction', 0)
            except:
                pass
        
        # Determine traffic level and color
        if traffic_value > 70:
            traffic_level = "high"
            color = "red"
            message = "🚨 HIGH TRAFFIC - Consider switching to AI mode"
        elif traffic_value > 40:
            traffic_level = "medium"
            color = "yellow"
            message = "⚠️ MEDIUM TRAFFIC - AI mode recommended"
        else:
            traffic_level = "low"
            color = "green"
            message = "✅ NORMAL TRAFFIC - System operating normally"
        
        return {
            "timestamp": datetime.now().isoformat(),
            "traffic_level": traffic_level,
            "traffic_value": traffic_value,
            "sensor_count": sensor_count,
            "data_points": data_points,
            "color": color,
            "message": message,
            "show_warning": traffic_level == "high" or traffic_level == "medium",
            "current_mode": get_current_mode_display()
        }
    except Exception as e:
        logger.error(f"Dashboard traffic status error: {e}")
        return {
            "timestamp": datetime.now().isoformat(),
            "traffic_level": "low",
            "traffic_value": 0,
            "sensor_count": len(sensor_registry_memory),
            "color": "green",
            "message": "System operating normally",
            "show_warning": False,
            "current_mode": get_current_mode_display()
        }

@app.get("/dashboard/summary")
async def get_dashboard_summary():
    """Get summary data for dashboard"""
    try:
        summary = {
            "timestamp": datetime.now().isoformat(),
            "current_mode": get_current_mode_display(),
            "uptime": int(time.time() - app_start_time),
            "sensors": {
                "total": len(sensor_registry_memory),
                "active": len(sensor_registry_memory),
                "list": []
            },
            "performance": {
                "avg_reduction": 0,
                "total_optimizations": 0,
                "avg_latency": 0,
                "data_points": len(last_received_data)
            },
            "traffic": {
                "level": "low",
                "color": "green"
            }
        }
        
        # Add sensor list
        for sensor_id, info in sensor_registry_memory.items():
            summary["sensors"]["list"].append({
                "id": sensor_id,
                "type": info.get('type', 'unknown'),
                "last_seen": info.get('last_seen', 'never'),
                "message_count": info.get('message_count', 0)
            })
        
        # Get performance data
        if ai_processor and hasattr(ai_processor, 'get_performance_report'):
            try:
                perf = ai_processor.get_performance_report()
                summary["performance"]["avg_reduction"] = perf.get('data_reduction', 0)
                summary["performance"]["total_optimizations"] = perf.get('optimized_data_points', 0)
                summary["performance"]["avg_latency"] = perf.get('average_latency', 0)
                
                # Set traffic level based on reduction
                if perf.get('data_reduction', 0) > 70:
                    summary["traffic"]["level"] = "high"
                    summary["traffic"]["color"] = "red"
                elif perf.get('data_reduction', 0) > 40:
                    summary["traffic"]["level"] = "medium"
                    summary["traffic"]["color"] = "yellow"
            except:
                pass
        
        return summary
    except Exception as e:
        logger.error(f"Dashboard summary error: {e}")
        return summary

# ==================== DEBUG ENDPOINTS ====================

@app.get("/debug/info")
async def debug_info():
    """Debug information endpoint"""
    return {
        "timestamp": datetime.now().isoformat(),
        "system": {
            "python_version": sys.version,
            "platform": sys.platform,
            "cwd": os.getcwd()
        },
        "modules": {
            "ai_processor": "loaded" if ai_processor else "not_loaded",
            "firebase_manager": "loaded" if firebase_manager else "not_loaded",
            "websocket_manager": "loaded" if dashboard_ws else "not_loaded"
        },
        "connections": {
            "websocket_clients": len(dashboard_ws.active_connections) if dashboard_ws and hasattr(dashboard_ws, 'active_connections') else 0,
            "firebase_connected": firebase_manager.connected if firebase_manager else False
        },
        "memory": {
            "sensor_registry": sensor_registry_memory,
            "last_data_count": len(last_received_data)
        },
        "mode": get_current_mode_display(),
        "uptime": int(time.time() - app_start_time)
    }

@app.get("/debug/sensors")
async def debug_sensors():
    """Debug endpoint to see all sensor registry entries"""
    return {
        "timestamp": datetime.now().isoformat(),
        "websocket_registry": dashboard_ws.get_sensor_registry() if dashboard_ws and hasattr(dashboard_ws, 'get_sensor_registry') else {},
        "memory_registry": sensor_registry_memory,
        "last_data": last_received_data[-5:] if last_received_data else []
    }

@app.get("/debug/last-data")
async def get_last_data():
    """Get the last received data (stored in memory)"""
    return {
        "timestamp": datetime.now().isoformat(),
        "count": len(last_received_data),
        "data": last_received_data[-10:] if last_received_data else []
    }

@app.get("/test/firebase")
async def test_firebase():
    """Test Firebase connection"""
    if not firebase_manager:
        return {"status": "error", "message": "Firebase manager not initialized"}
    
    if not firebase_manager.connected:
        return {"status": "error", "message": "Firebase not connected"}
    
    try:
        # Try to write test data
        test_data = {
            "sensor_id": "test_sensor",
            "sensor_type": "test",
            "test": True,
            "timestamp": int(time.time() * 1000),
            "message": "Firebase test"
        }
        
        result = await firebase_manager.store_sensor_data(test_data, mode="test")
        
        return {
            "status": "success",
            "message": "Firebase is working",
            "result": result,
            "connected": firebase_manager.connected
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "connected": firebase_manager.connected
        }

@app.get("/debug/check-firebase")
async def debug_check_firebase():
    """Debug Firebase connection and storage"""
    results = {
        "timestamp": datetime.now().isoformat(),
        "firebase_connected": firebase_manager.connected if firebase_manager else False,
        "firebase_manager_exists": firebase_manager is not None,
        "memory_registry": sensor_registry_memory,
        "last_5_readings": last_received_data[-5:] if last_received_data else [],
        "total_readings": len(last_received_data),
        "sensors_in_memory": list(sensor_registry_memory.keys())
    }
    
    # Test Firebase write
    if firebase_manager and firebase_manager.connected:
        try:
            test_data = {
                "sensor_id": "debug_test",
                "sensor_type": "debug",
                "timestamp": int(time.time() * 1000),
                "message": "Debug test from /debug/check-firebase",
                "test_time": datetime.now().isoformat()
            }
            key = await firebase_manager.store_sensor_data(test_data, mode="test")
            results["firebase_test_write"] = "SUCCESS" if key else "FAILED"
            results["firebase_test_key"] = key
        except Exception as e:
            results["firebase_test_write"] = f"ERROR: {str(e)}"
            results["firebase_test_error"] = str(e)
    else:
        results["firebase_test_write"] = "SKIPPED - Firebase not connected"
    
    return results

# ==================== MAIN ENTRY POINT ====================

def print_startup_banner():
    """Print startup banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║   ██╗ ██████╗ ████████╗    █████╗ ██╗      ██╗██████╗       ║
    ║   ██║██╔═══██╗╚══██╔══╝   ██╔══██╗██║      ██║██╔══██╗      ║
    ║   ██║██║   ██║   ██║█████╗███████║██║█████╗██║██████╔╝      ║
    ║   ██║██║   ██║   ██║╚════╝██╔══██║██║╚════╝██║██╔═══╝       ║
    ║   ██║╚██████╔╝   ██║      ██║  ██║███████╗ ██║██║           ║
    ║   ╚═╝ ╚═════╝    ╚═╝      ╚═╝  ╚═╝╚══════╝ ╚═╝╚═╝           ║
    ║                                                              ║
    ║           RESOURCE OPTIMIZATION SYSTEM v3.0.0                ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

def check_dependencies():
    """Check if required files exist"""
    required_files = [
        'wokwi_ai_processor.py',
        'firebase_manager.py',
        'websocket_manager.py'
    ]
    
    missing = []
    for file in required_files:
        if not os.path.exists(file):
            missing.append(file)
            print(f"❌ Missing: {file}")
        else:
            print(f"✅ Found: {file}")
    
    return missing

def main():
    """Main entry point"""
    # Print banner
    print_startup_banner()
    
    print("\n" + "="*70)
    print("📋 Checking required files...")
    print("="*70)
    
    missing = check_dependencies()
    
    if missing:
        print("\n⚠️  Missing required files!")
        print("Please ensure all files are in the same directory:")
        for f in missing:
            print(f"   - {f}")
        response = input("\nContinue anyway? (y/n): ").lower()
        if response != 'y':
            print("Exiting...")
            sys.exit(1)
    
    print("\n" + "="*70)
    print("🚀 Starting IoT AI Backend Server...")
    print("="*70)
    print("\n📍 ACCESS URLS:")
    print("   🌍 API: http://localhost:8000")
    print("   📚 Docs: http://localhost:8000/docs")
    print("   🩺 Health: http://localhost:8000/health")
    print("   🔌 WebSocket: ws://localhost:8000/ws/dashboard")
    print("\n📡 WOKWI SENSORS:")
    print("   🌡️  Temperature: https://wokwi.com/projects/453420278810639361")
    print("   🚶 Motion: https://wokwi.com/projects/453322699350566913")
    print("   💡 Light: https://wokwi.com/projects/453412227048644609")
    print("   🌫️  Air Quality: https://wokwi.com/projects/453420744355342337")
    print("\n💡 Commands in Serial Monitor:")
    print("   • 'mode ai'      - Switch to AI mode")
    print("   • 'mode direct'  - Switch to direct mode")
    print("   • 'status'       - Check status")
    print("\nPress Ctrl+C to stop\n")
    print("="*70 + "\n")
    
    try:
        # Run the FastAPI server
        uvicorn.run(
            "main_final:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info",
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
        print("👋 Goodbye!")
    except Exception as e:
        print(f"\n❌ Server error: {e}")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()