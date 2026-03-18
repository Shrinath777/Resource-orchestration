# wokwi_bridge.py - COMPLETE VERSION
import asyncio
import websockets
import json
from datetime import datetime
from typing import Dict, Set
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WokwiWebSocketBridge:
    """Bridge between Wokwi simulations and AI system"""
    
    def __init__(self, host="0.0.0.0", port=8001):
        self.host = host
        self.port = port
        self.connected_sensors: Set[websockets.WebSocketServerProtocol] = set()
        self.sensor_data_buffer = []
        self.ai_processor = None
        
        # Sensor registry
        self.sensor_registry = {}
        
        # WebSocket server
        self.server = None
        
    async def start_server(self):
        """Start WebSocket server"""
        self.server = await websockets.serve(
            self.handle_sensor_connection,
            self.host,
            self.port
        )
        logger.info(f"🌐 Wokwi WebSocket Bridge started on ws://{self.host}:{self.port}")
        
    async def handle_sensor_connection(self, websocket, path):
        """Handle incoming sensor connections from Wokwi"""
        sensor_id = None
        
        try:
            # Register sensor
            self.connected_sensors.add(websocket)
            logger.info(f"🔗 New Wokwi sensor connected. Total: {len(self.connected_sensors)}")
            
            # Send welcome message
            await websocket.send(json.dumps({
                "type": "welcome",
                "message": "Connected to AI Optimization System",
                "timestamp": datetime.now().isoformat()
            }))
            
            # Main loop for receiving data
            async for message in websocket:
                try:
                    # Parse sensor data
                    sensor_data = json.loads(message)
                    
                    # Validate sensor data
                    if self.validate_sensor_data(sensor_data):
                        # Add metadata
                        sensor_data['received_at'] = datetime.now().isoformat()
                        sensor_data['source'] = 'wokwi'
                        
                        # Extract sensor ID
                        sensor_id = sensor_data.get('sensor_id', 'unknown')
                        
                        # Update registry
                        self.update_sensor_registry(sensor_id, sensor_data)
                        
                        # Buffer data
                        self.sensor_data_buffer.append(sensor_data)
                        
                        # Log received data
                        logger.info(f"📥 Received from {sensor_id}: {self.format_sensor_data(sensor_data)}")
                        
                        # Process through AI (if available)
                        if self.ai_processor:
                            try:
                                optimization_result = await self.ai_processor.process_sensor_data(sensor_data)
                                
                                # Send optimization result back to sensor
                                await websocket.send(json.dumps({
                                    "type": "optimization",
                                    "sensor_id": sensor_id,
                                    "result": optimization_result,
                                    "timestamp": datetime.now().isoformat()
                                }))
                                
                                logger.info(f"🤖 AI optimized {sensor_id}")
                                
                            except Exception as e:
                                logger.error(f"AI processing error: {e}")
                                await websocket.send(json.dumps({
                                    "type": "error",
                                    "message": f"AI processing failed: {str(e)}"
                                }))
                        else:
                            # Send acknowledgment
                            await websocket.send(json.dumps({
                                "type": "acknowledge",
                                "message": "Data received, waiting for AI",
                                "timestamp": datetime.now().isoformat()
                            }))
                    
                    else:
                        logger.warning(f"Invalid sensor data from {sensor_id}")
                        await websocket.send(json.dumps({
                            "type": "error",
                            "message": "Invalid sensor data format"
                        }))
                        
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON received")
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "Invalid JSON format"
                    }))
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"🔌 Wokwi sensor disconnected: {sensor_id}")
            
        finally:
            # Cleanup
            if websocket in self.connected_sensors:
                self.connected_sensors.remove(websocket)
                logger.info(f"📊 Active sensors: {len(self.connected_sensors)}")
    
    def validate_sensor_data(self, data: Dict) -> bool:
        """Validate sensor data from Wokwi"""
        required_fields = ['sensor_id', 'sensor_type', 'timestamp']
        
        if not all(field in data for field in required_fields):
            return False
        
        # Validate based on sensor type
        sensor_type = data.get('sensor_type', '')
        
        if 'dht22' in sensor_type:
            return 'temperature' in data and 'humidity' in data
        elif 'pir' in sensor_type:
            return 'motion_detected' in data
        elif 'ldr' in sensor_type:
            return 'lux' in data or 'raw_value' in data
        elif 'mq135' in sensor_type:
            return 'ppm' in data or 'aqi' in data
        
        return True
    
    def format_sensor_data(self, data: Dict) -> str:
        """Format sensor data for logging"""
        sensor_type = data.get('sensor_type', '')
        
        if 'dht22' in sensor_type:
            return f"Temp: {data.get('temperature', 'N/A')}°C, Hum: {data.get('humidity', 'N/A')}%"
        elif 'pir' in sensor_type:
            motion = "Detected" if data.get('motion_detected') else "No Motion"
            return f"Motion: {motion}, Count: {data.get('motion_count', 0)}"
        elif 'ldr' in sensor_type:
            return f"Lux: {data.get('lux', 'N/A')}, Level: {data.get('light_level', 'N/A')}"
        elif 'mq135' in sensor_type:
            return f"PPM: {data.get('ppm', 'N/A')}, AQI: {data.get('aqi', 'N/A')}, Quality: {data.get('quality', 'N/A')}"
        
        return str(data)
    
    def update_sensor_registry(self, sensor_id: str, data: Dict):
        """Update sensor information in registry"""
        if sensor_id not in self.sensor_registry:
            self.sensor_registry[sensor_id] = {
                'first_seen': datetime.now().isoformat(),
                'sensor_type': data.get('sensor_type', 'unknown'),
                'total_messages': 0,
                'last_message': None,
                'last_data': {}
            }
        
        registry = self.sensor_registry[sensor_id]
        registry['last_seen'] = datetime.now().isoformat()
        registry['total_messages'] += 1
        registry['last_message'] = data.get('timestamp')
        registry['last_data'] = data
    
    def get_sensor_stats(self):
        """Get statistics for all connected sensors"""
        connected_ids = set()
        
        return {
            'total_connected': len(self.connected_sensors),
            'total_registered': len(self.sensor_registry),
            'sensors': [
                {
                    'id': sensor_id,
                    'type': info['sensor_type'],
                    'total_messages': info['total_messages'],
                    'last_seen': info.get('last_seen', 'never'),
                    'status': 'connected' if info.get('last_seen') and (datetime.now().timestamp() - datetime.fromisoformat(info['last_seen'].replace('Z', '+00:00')).timestamp()) < 30 else 'disconnected'
                }
                for sensor_id, info in self.sensor_registry.items()
            ]
        }
    
    def set_ai_processor(self, ai_processor):
        """Set the AI processor for optimization"""
        self.ai_processor = ai_processor
        logger.info("🤖 AI processor connected to Wokwi bridge")
    
    async def broadcast_to_sensors(self, message: Dict):
        """Broadcast message to all connected sensors"""
        if not self.connected_sensors:
            return
        
        json_message = json.dumps(message)
        
        disconnected = []
        for websocket in self.connected_sensors:
            try:
                await websocket.send(json_message)
            except:
                disconnected.append(websocket)
        
        # Cleanup disconnected
        for ws in disconnected:
            if ws in self.connected_sensors:
                self.connected_sensors.remove(ws)
    
    async def stop(self):
        """Stop the WebSocket server"""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            logger.info("🛑 Wokwi WebSocket Bridge stopped")

async def main():
    """Main function to run the bridge"""
    bridge = WokwiWebSocketBridge(port=8001)
    
    try:
        await bridge.start_server()
        await asyncio.Future()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    finally:
        await bridge.stop()

if __name__ == "__main__":
    asyncio.run(main())