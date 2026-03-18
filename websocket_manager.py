# websocket_manager.py - COMPLETE FIXED VERSION
from fastapi import WebSocket
from typing import List, Dict, Any, Optional
import json
import asyncio
from datetime import datetime, timedelta
import logging
import time

# FIXED: Remove numpy dependency or add try-except
try:
    import numpy as np
except ImportError:
    # Create a simple fallback if numpy is not available
    class SimpleNumpy:
        @staticmethod
        def mean(arr):
            return sum(arr) / len(arr) if arr else 0
    np = SimpleNumpy()

logger = logging.getLogger(__name__)

class WebSocketManager:
    """WebSocket manager with real connection testing and sensor tracking"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_data: Dict[WebSocket, Dict] = {}
        self.message_queue = asyncio.Queue()
        
        # Sensor registry
        self.sensor_registry: Dict[str, Dict] = {}
        self.last_sensor_update: Dict[str, datetime] = {}
        
        # Connection testing
        self.connection_tests = {}
        self.test_results = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept new WebSocket connection with real testing"""
        try:
            await websocket.accept()
            self.active_connections.append(websocket)
            
            # Generate connection ID
            conn_id = f"conn_{len(self.active_connections)}_{int(datetime.now().timestamp())}"
            
            # Store connection metadata
            self.connection_data[websocket] = {
                'id': conn_id,
                'connected_at': datetime.now().isoformat(),
                'last_activity': datetime.now().isoformat(),
                'message_count': 0,
                'type': 'dashboard',  # or 'sensor'
                'status': 'connected',
                'latency': None
            }
            
            logger.info(f"🔗 New connection: {conn_id}. Total: {len(self.active_connections)}")
            
            # Test connection latency (don't await if it takes too long)
            try:
                latency = await asyncio.wait_for(self.test_connection_latency(websocket), timeout=3.0)
                self.connection_data[websocket]['latency'] = latency
            except asyncio.TimeoutError:
                latency = 999.9
                self.connection_data[websocket]['latency'] = latency
                logger.warning(f"Connection latency test timed out for {conn_id}")
            
            # Send welcome message with test results
            await self.send_to_client(websocket, {
                "type": "welcome",
                "message": "Connected to Wokwi IoT AI Dashboard",
                "connection_id": conn_id,
                "timestamp": datetime.now().isoformat(),
                "total_connections": len(self.active_connections),
                "connection_test": {
                    "latency_ms": latency,
                    "status": "success" if latency < 100 else "degraded" if latency < 500 else "poor",
                    "tested_at": datetime.now().isoformat()
                }
            })
            
            # Start message processing for this client
            asyncio.create_task(self.process_client_messages(websocket))
            
        except Exception as e:
            logger.error(f"Connection error: {e}")
            try:
                await websocket.close()
            except:
                pass
    
    async def test_connection_latency(self, websocket: WebSocket) -> float:
        """Test connection latency with ping-pong"""
        try:
            start_time = time.time()
            
            # Send ping
            await websocket.send_text(json.dumps({
                "type": "ping",
                "timestamp": start_time
            }))
            
            # Wait for pong with timeout
            try:
                response = await asyncio.wait_for(websocket.receive_text(), timeout=2.0)
                data = json.loads(response)
                
                if data.get('type') == 'pong':
                    latency = (time.time() - start_time) * 1000  # Convert to ms
                    return round(latency, 2)
            except asyncio.TimeoutError:
                logger.warning(f"Connection test timeout")
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
        
        return 999.9  # High latency indicating poor connection
    
    def disconnect(self, websocket: WebSocket):
        """Remove disconnected WebSocket and update registry"""
        try:
            if websocket in self.active_connections:
                conn_data = self.connection_data.pop(websocket, {})
                self.active_connections.remove(websocket)
                
                # If this was a sensor connection, mark as disconnected
                if conn_data.get('type') == 'sensor':
                    sensor_id = conn_data.get('sensor_id')
                    if sensor_id and sensor_id in self.sensor_registry:
                        self.sensor_registry[sensor_id]['is_active'] = False
                        self.sensor_registry[sensor_id]['last_seen'] = datetime.now().isoformat()
                
                logger.info(f"🔌 Disconnected: {conn_data.get('id', 'unknown')}. "
                           f"Remaining: {len(self.active_connections)}")
        except Exception as e:
            logger.error(f"Disconnect error: {e}")
    
    async def process_client_messages(self, websocket: WebSocket):
        """Process incoming messages from a client"""
        try:
            while True:
                # Receive message with timeout
                try:
                    data = await asyncio.wait_for(websocket.receive_text(), timeout=60.0)
                except asyncio.TimeoutError:
                    # Send heartbeat to check connection
                    try:
                        await websocket.send_text(json.dumps({"type": "ping"}))
                        continue
                    except:
                        break
                
                # Update activity timestamp
                if websocket in self.connection_data:
                    self.connection_data[websocket]['last_activity'] = datetime.now().isoformat()
                    self.connection_data[websocket]['message_count'] += 1
                
                # Parse and process message
                try:
                    message = json.loads(data)
                    await self.handle_client_message(websocket, message)
                except json.JSONDecodeError:
                    await self.send_to_client(websocket, {
                        "type": "error",
                        "message": "Invalid JSON format",
                        "timestamp": datetime.now().isoformat()
                    })
                    
        except Exception as e:
            logger.error(f"❌ Client message processing error: {e}")
        finally:
            self.disconnect(websocket)
    
    async def handle_client_message(self, websocket: WebSocket, message: Dict[str, Any]):
        """Handle different types of client messages"""
        msg_type = message.get('type')
        
        if msg_type == 'ping':
            # Respond to ping
            await self.send_to_client(websocket, {
                "type": "pong",
                "timestamp": datetime.now().isoformat(),
                "original_timestamp": message.get('timestamp')
            })
            
        elif msg_type == 'pong':
            # Just log for debugging
            pass
            
        elif msg_type == 'sensor_register':
            # Register a sensor
            sensor_id = message.get('sensor_id')
            sensor_type = message.get('sensor_type', 'unknown')
            
            if sensor_id:
                self.connection_data[websocket]['type'] = 'sensor'
                self.connection_data[websocket]['sensor_id'] = sensor_id
                
                self.update_sensor_registry(sensor_id, {
                    'sensor_type': sensor_type,
                    'websocket': websocket,
                    'registered_at': datetime.now().isoformat(),
                    'message_count': 0,
                    'is_active': True
                })
                
                await self.send_to_client(websocket, {
                    "type": "sensor_registered",
                    "sensor_id": sensor_id,
                    "message": "Sensor registered successfully",
                    "timestamp": datetime.now().isoformat()
                })
        
        elif msg_type == 'connection_test':
            # Run comprehensive connection test
            test_results = await self.run_comprehensive_test(websocket)
            await self.send_to_client(websocket, {
                "type": "connection_test_results",
                "results": test_results,
                "timestamp": datetime.now().isoformat()
            })
        
        elif msg_type == 'get_sensor_data':
            # Request sensor data
            sensor_id = message.get('sensor_id')
            await self.message_queue.put({
                "websocket": websocket,
                "type": "get_sensor_data",
                "sensor_id": sensor_id,
                "timestamp": datetime.now().isoformat()
            })
        
        elif msg_type == 'switch_mode':
            # Switch system mode
            await self.message_queue.put({
                "websocket": websocket,
                "type": "switch_mode",
                "mode": message.get('mode'),
                "timestamp": datetime.now().isoformat()
            })
        
        else:
            # Unknown message type
            await self.send_to_client(websocket, {
                "type": "error",
                "message": f"Unknown message type: {msg_type}",
                "timestamp": datetime.now().isoformat()
            })
    
    async def run_comprehensive_test(self, websocket: WebSocket) -> Dict[str, Any]:
        """Run comprehensive connection tests"""
        tests = {
            "websocket_latency": {"status": "pending", "details": "", "value": None},
            "message_throughput": {"status": "pending", "details": "", "value": None},
            "connection_stability": {"status": "pending", "details": "", "value": None},
            "data_integrity": {"status": "pending", "details": "", "value": None}
        }
        
        # Test 1: WebSocket Latency
        try:
            latency = await self.test_connection_latency(websocket)
            tests["websocket_latency"] = {
                "status": "pass" if latency < 100 else "warning" if latency < 500 else "fail",
                "details": f"Latency: {latency}ms",
                "value": latency
            }
        except Exception as e:
            tests["websocket_latency"] = {
                "status": "fail",
                "details": f"Test failed: {str(e)}",
                "value": None
            }
        
        # Test 2: Message Throughput
        try:
            throughput = await self.test_message_throughput(websocket)
            tests["message_throughput"] = {
                "status": "pass" if throughput > 10 else "warning" if throughput > 5 else "fail",
                "details": f"Throughput: {throughput:.1f} messages/sec",
                "value": throughput
            }
        except Exception as e:
            tests["message_throughput"] = {
                "status": "fail",
                "details": f"Test failed: {str(e)}",
                "value": None
            }
        
        # Test 3: Connection Stability
        try:
            stability = await self.test_connection_stability(websocket)
            tests["connection_stability"] = {
                "status": "pass" if stability > 0.9 else "warning" if stability > 0.7 else "fail",
                "details": f"Stability score: {stability:.2%}",
                "value": stability
            }
        except Exception as e:
            tests["connection_stability"] = {
                "status": "fail",
                "details": f"Test failed: {str(e)}",
                "value": None
            }
        
        # Test 4: Data Integrity
        try:
            integrity = await self.test_data_integrity(websocket)
            tests["data_integrity"] = {
                "status": "pass" if integrity else "fail",
                "details": "Data integrity verified" if integrity else "Data corruption detected",
                "value": integrity
            }
        except Exception as e:
            tests["data_integrity"] = {
                "status": "fail",
                "details": f"Test failed: {str(e)}",
                "value": False
            }
        
        # Overall status
        overall_status = "pass"
        fail_count = 0
        warning_count = 0
        
        for test in tests.values():
            if test["status"] == "fail":
                fail_count += 1
            elif test["status"] == "warning":
                warning_count += 1
        
        if fail_count > 0:
            overall_status = "fail"
        elif warning_count > 0:
            overall_status = "warning"
        
        return {
            "overall_status": overall_status,
            "tests": tests,
            "tested_at": datetime.now().isoformat(),
            "summary": {
                "fail_count": fail_count,
                "warning_count": warning_count,
                "pass_count": 4 - fail_count - warning_count
            }
        }
    
    async def test_message_throughput(self, websocket: WebSocket) -> float:
        """Test message throughput"""
        test_messages = 5  # Reduced from 10 for faster testing
        start_time = time.time()
        
        for i in range(test_messages):
            try:
                await websocket.send_text(json.dumps({
                    "type": "throughput_test",
                    "message_id": i,
                    "timestamp": time.time()
                }))
                
                # Wait for acknowledgment
                try:
                    response = await asyncio.wait_for(websocket.receive_text(), timeout=0.5)
                    data = json.loads(response)
                    if data.get('type') != 'throughput_ack':
                        return 0
                except asyncio.TimeoutError:
                    return 0
            except:
                return 0
        
        end_time = time.time()
        duration = end_time - start_time
        
        return test_messages / duration if duration > 0 else 0
    
    async def test_connection_stability(self, websocket: WebSocket) -> float:
        """Test connection stability with multiple rapid messages"""
        successful_tests = 0
        total_tests = 3  # Reduced from 5 for faster testing
        
        for i in range(total_tests):
            try:
                await websocket.send_text(json.dumps({
                    "type": "stability_test",
                    "test_id": i,
                    "timestamp": time.time()
                }))
                
                # Wait for response
                response = await asyncio.wait_for(websocket.receive_text(), timeout=0.3)
                data = json.loads(response)
                
                if data.get('type') == 'stability_response':
                    successful_tests += 1
                    
            except (asyncio.TimeoutError, Exception):
                continue
        
        return successful_tests / total_tests if total_tests > 0 else 0
    
    async def test_data_integrity(self, websocket: WebSocket) -> bool:
        """Test data integrity with checksum verification"""
        test_data = {
            "type": "integrity_test",
            "data": "The quick brown fox jumps over the lazy dog",
            "checksum": "9e107d9d372bb6826bd81d3542a419d6",  # MD5 of the data
            "timestamp": time.time()
        }
        
        try:
            await websocket.send_text(json.dumps(test_data))
            
            # Wait for response
            response = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
            data = json.loads(response)
            
            if data.get('type') == 'integrity_response':
                received_checksum = data.get('checksum', '')
                
                # Verify checksum
                expected_checksum = "9e107d9d372bb6826bd81d3542a419d6"
                return received_checksum == expected_checksum
            
        except (asyncio.TimeoutError, Exception):
            return False
        
        return False
    
    def update_sensor_registry(self, sensor_id: str, data: Dict[str, Any]):
        """Update or create sensor registry entry"""
        try:
            if sensor_id not in self.sensor_registry:
                self.sensor_registry[sensor_id] = {
                    'sensor_id': sensor_id,
                    'sensor_type': data.get('sensor_type', 'unknown'),
                    'registered_at': datetime.now().isoformat(),
                    'last_seen': datetime.now().isoformat(),
                    'message_count': 1,
                    'is_active': True,
                    'active': True,  # Added for compatibility
                    'websocket': data.get('websocket')
                }
            else:
                current_count = self.sensor_registry[sensor_id].get('message_count', 0)
                self.sensor_registry[sensor_id].update({
                    'last_seen': datetime.now().isoformat(),
                    'is_active': True,
                    'active': True,
                    'message_count': current_count + 1
                })
            
            self.last_sensor_update[sensor_id] = datetime.now()
        except Exception as e:
            logger.error(f"Error updating sensor registry: {e}")
    
    def get_sensor_registry(self) -> Dict[str, Dict]:
        """Get current sensor registry"""
        try:
            # Clean up inactive sensors (not seen for 5 minutes)
            cutoff_time = datetime.now() - timedelta(minutes=5)
            active_sensors = {}
            
            for sensor_id, sensor_info in self.sensor_registry.items():
                last_seen_str = sensor_info.get('last_seen')
                if last_seen_str:
                    try:
                        last_seen = datetime.fromisoformat(last_seen_str.replace('Z', '+00:00'))
                        if last_seen > cutoff_time:
                            sensor_info['status'] = 'active'
                            sensor_info['is_active'] = True
                            sensor_info['active'] = True
                        else:
                            sensor_info['status'] = 'inactive'
                            sensor_info['is_active'] = False
                            sensor_info['active'] = False
                    except:
                        sensor_info['status'] = 'unknown'
                    
                    active_sensors[sensor_id] = sensor_info
            
            return active_sensors
        except Exception as e:
            logger.error(f"Error getting sensor registry: {e}")
            return {}
    
    async def send_to_client(self, websocket: WebSocket, message: Dict[str, Any]):
        """Send message to specific client"""
        try:
            await websocket.send_text(json.dumps(message))
            return True
        except Exception as e:
            logger.error(f"❌ Failed to send to client: {e}")
            self.disconnect(websocket)
            return False
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        if not self.active_connections:
            return
        
        json_message = json.dumps(message)
        disconnected = []
        
        for websocket in self.active_connections:
            try:
                await websocket.send_text(json_message)
            except Exception:
                disconnected.append(websocket)
        
        # Cleanup disconnected clients
        for ws in disconnected:
            self.disconnect(ws)
        
        if disconnected:
            logger.debug(f"Cleaned up {len(disconnected)} disconnected clients")
    
    async def broadcast_sensor_update(self, sensor_data: Dict[str, Any]):
        """Broadcast sensor data update"""
        try:
            await self.broadcast({
                "type": "sensor_update",
                "data": sensor_data,
                "timestamp": datetime.now().isoformat(),
                "sensor_id": sensor_data.get('sensor_id'),
                "processing_mode": sensor_data.get('_mode', sensor_data.get('_processing_mode', 'unknown'))
            })
        except Exception as e:
            logger.error(f"Error broadcasting sensor update: {e}")
    
    async def broadcast_system_status(self, status_data: Dict[str, Any]):
        """Broadcast system status update"""
        try:
            # Ensure status_data is a dict
            if not isinstance(status_data, dict):
                status_data = {"data": status_data}
            
            await self.broadcast({
                "type": "system_status",
                "data": status_data,
                "timestamp": datetime.now().isoformat()
            })
        except Exception as e:
            logger.error(f"Error broadcasting system status: {e}")
    
    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        try:
            dashboard_count = sum(1 for data in self.connection_data.values() 
                                if data.get('type') == 'dashboard')
            sensor_count = sum(1 for data in self.connection_data.values() 
                              if data.get('type') == 'sensor')
            
            # Calculate average latency
            latencies = [data.get('latency', 0) for data in self.connection_data.values() 
                        if data.get('latency') is not None and data.get('latency') < 1000]
            avg_latency = np.mean(latencies) if latencies else 0
            
            return {
                "total_connections": len(self.active_connections),
                "dashboard_connections": dashboard_count,
                "sensor_connections": sensor_count,
                "avg_latency_ms": round(avg_latency, 2),
                "connections": [
                    {
                        "id": data['id'],
                        "type": data.get('type', 'unknown'),
                        "connected_at": data['connected_at'],
                        "last_activity": data['last_activity'],
                        "message_count": data['message_count'],
                        "latency_ms": data.get('latency'),
                        "status": data.get('status', 'unknown')
                    }
                    for ws, data in self.connection_data.items()
                ]
            }
        except Exception as e:
            logger.error(f"Error getting connection stats: {e}")
            return {
                "total_connections": len(self.active_connections),
                "error": str(e)
            }
    
    async def get_next_message(self):
        """Get next message from queue (for main system to process)"""
        try:
            return await self.message_queue.get()
        except Exception as e:
            logger.error(f"Error getting next message: {e}")
            return None

# Singleton instance
websocket_manager = WebSocketManager()