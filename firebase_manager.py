# firebase_manager.py - UPDATED WITH PROPER DATE AND TIME FORMATTING
import firebase_admin
from firebase_admin import credentials, db
import json
import asyncio
from datetime import datetime
from typing import Dict, Any, List
import logging
import os

logger = logging.getLogger(__name__)

class FirebaseManager:
    """Complete Firebase integration for Wokwi IoT system with Dual Modes"""
    
    def __init__(self, credential_path="firebase_config/serviceAccountKey.json"):
        self.credential_path = credential_path
        self.connected = False
        self.ref = None
        self.project_id = None
        
        # Dual mode tracking
        self.mode = "ai_optimized"
        
    async def initialize(self):
        """Initialize Firebase connection"""
        try:
            # Get absolute path
            current_dir = os.path.dirname(os.path.abspath(__file__))
            cred_path = os.path.join(current_dir, self.credential_path)

            print(f"Looking for Firebase credentials at: {cred_path}")
            print(f"File exists: {os.path.exists(cred_path)}")
        
            # Check if credentials exist
            if os.path.exists(cred_path):
                with open(cred_path, 'r') as f:
                    cred_data = json.load(f)
                    self.project_id = cred_data.get('project_id')

                print(f"Found Firebase project: {self.project_id}")

                # Initialize Firebase
                # Initialize Firebase
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, {
                    'databaseURL': 'https://Wokwi-IoT-AI-default-rtdb.firebaseio.com/'  # FIXED
                })

                self.ref = db.reference('/')
                self.connected = True

                # Initialize database structure
                await self._initialize_dual_mode_structure()

                logger.info(f"Firebase connected to project: {self.project_id}")
                return True
            else:
                print(f"File NOT FOUND at: {cred_path}")
                logger.error(f"Firebase credentials not found at: {cred_path}")
                return False

        except Exception as e:
            logger.error(f"Firebase initialization failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def _initialize_dual_mode_structure(self):
        """Initialize Firebase database structure for dual modes"""
        initial_data = {
            'system': {
                'name': 'Wokwi IoT AI System',
                'version': '2.0.0',
                'startup_time': datetime.now().isoformat(),
                'status': 'running',
                'current_mode': 'ai_optimized'
            },
            
            'modes': {
                'direct': {
                    'metadata': {
                        'total_count': 0,
                        'last_updated': datetime.now().isoformat(),
                        'description': 'Direct to Firebase'
                    }
                },
                'ai_optimized': {
                    'metadata': {
                        'total_count': 0,
                        'last_updated': datetime.now().isoformat(),
                        'description': 'AI Optimized Data'
                    }
                }
            },
            
            'sensors': {
                'metadata': {
                    'total_count': 0,
                    'last_updated': datetime.now().isoformat()
                }
            },
            
            'ai_performance': {
                'total_optimizations': 0,
                'average_score': 0,
                'last_update': datetime.now().isoformat()
            }
        }
        
        try:
            self.ref.update(initial_data)
            logger.info("Firebase database structure initialized")
        except Exception as e:
            logger.error(f"Failed to initialize structure: {e}")
    
    def set_mode(self, mode: str):
        """Set the current processing mode"""
        valid_modes = ['ai_optimized', 'direct']
        if mode in valid_modes:
            self.mode = mode
            logger.info(f"Firebase manager mode changed to: {mode}")
            
            # Update mode in Firebase
            if self.connected:
                try:
                    self.ref.child('system/current_mode').set(mode)
                except:
                    pass
        else:
            logger.warning(f"Invalid mode: {mode}. Using default: {self.mode}")
    
    async def store_sensor_data(self, sensor_data: Dict[str, Any], mode: str = None) -> str:
        """Store sensor data with specified mode and proper date/time formatting"""
        if not self.connected:
            return None
        
        try:
            mode = mode or self.mode
            sensor_id = sensor_data.get('sensor_id', 'unknown')
            sensor_type = sensor_data.get('sensor_type', 'unknown')
            
            # Get current datetime for multiple formats
            now = datetime.now()
            
            # Create various date/time formats for easy querying
            date_formats = {
                # Human-readable formats
                'date': now.strftime('%Y-%m-%d'),  # 2026-02-23
                'time': now.strftime('%H:%M:%S'),   # 14:30:45
                'datetime': now.isoformat(),         # 2026-02-23T14:30:45.123456
                'readable': now.strftime('%Y-%m-%d %H:%M:%S'),  # 2026-02-23 14:30:45
                
                # For sorting and querying
                'timestamp_ms': int(now.timestamp() * 1000),  # 1708650060000
                'timestamp': int(now.timestamp()),            # 1708650060
                
                # For hierarchical data organization
                'year': now.strftime('%Y'),
                'month': now.strftime('%m'),
                'day': now.strftime('%d'),
                'hour': now.strftime('%H'),
                'minute': now.strftime('%M'),
                'second': now.strftime('%S'),
                
                # For unique keys
                'key': now.strftime('%Y%m%d_%H%M%S'),  # 20260223_143045
            }
            
            # Generate unique key using date and time
            key = f"{sensor_id}_{date_formats['key']}_{date_formats['timestamp_ms']}"
            
            # Store in mode-specific path with date-based organization
            # Format: modes/{mode}/{sensor_id}/{year}/{month}/{day}/{key}
            path = f"modes/{mode}/{sensor_id}/{date_formats['year']}/{date_formats['month']}/{date_formats['day']}/{key}"
            
            # Prepare stored data with all date/time fields
            stored_data = {
                **sensor_data,
                'processing_mode': mode,
                'stored_at': date_formats['datetime'],
                'stored_at_readable': date_formats['readable'],
                'stored_date': date_formats['date'],
                'stored_time': date_formats['time'],
                'timestamp': date_formats['timestamp_ms'],
                'timestamp_seconds': date_formats['timestamp'],
                'year': date_formats['year'],
                'month': date_formats['month'],
                'day': date_formats['day'],
                'hour': date_formats['hour'],
                'minute': date_formats['minute'],
                'second': date_formats['second']
            }
            
            # Store the data
            self.ref.child(path).set(stored_data)
            
            # Also store in a flat structure for easy access (optional)
            flat_path = f"modes/{mode}/{sensor_id}/all_data/{key}"
            self.ref.child(flat_path).set(stored_data)
            
            # Update mode metadata
            mode_ref = self.ref.child(f'modes/{mode}/metadata')
            current_count = mode_ref.child('total_count').get() or 0
            mode_ref.update({
                'last_update': date_formats['datetime'],
                'last_update_readable': date_formats['readable'],
                'total_count': current_count + 1
            })
            
            # Update sensor metadata with latest info
            sensor_meta_ref = self.ref.child(f'sensors/{sensor_id}/metadata')
            sensor_meta_data = sensor_meta_ref.get() or {}
            count_field = f'{mode}_data_count'
            current_sensor_count = sensor_meta_data.get(count_field, 0)
            
            sensor_meta_ref.update({
                'last_update': date_formats['datetime'],
                'last_update_readable': date_formats['readable'],
                'last_data': {
                    'value': sensor_data.get('temperature') or sensor_data.get('lux') or sensor_data.get('ppm') or 'N/A',
                    'timestamp': date_formats['readable']
                },
                'sensor_type': sensor_type,
                count_field: current_sensor_count + 1
            })
            
            logger.info(f"✅ Stored {mode} data for {sensor_id} at {date_formats['readable']}")
            return key
            
        except Exception as e:
            logger.error(f"❌ Failed to store {mode} sensor data: {e}")
            return None
    
    async def store_sensor_data_table_format(self, sensor_data: Dict[str, Any], mode: str = None) -> str:
        """Store sensor data in a more table-like format with proper date/time"""
        if not self.connected:
            return None
        
        try:
            mode = mode or self.mode
            sensor_id = sensor_data.get('sensor_id', 'unknown')
            sensor_type = sensor_data.get('sensor_type', 'unknown')
            
            now = datetime.now()
            
            # Create readable timestamp key
            time_key = now.strftime("%Y-%m-%d_%H:%M:%S")
            
            # Store in table-like structure with date-based organization
            path = f"sensor_data/{sensor_id}/readings/{now.strftime('%Y/%m/%d')}/{time_key}"
            
            # Prepare reading data (remove metadata that belongs elsewhere)
            reading_data = {
                k: v for k, v in sensor_data.items() 
                if k not in ['sensor_id', 'sensor_type', 'processing_mode']
            }
            
            # Add comprehensive timestamp fields
            reading_data.update({
                'timestamp_ms': int(now.timestamp() * 1000),
                'timestamp': int(now.timestamp()),
                'datetime_iso': now.isoformat(),
                'datetime_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                'date': now.strftime('%Y-%m-%d'),
                'time': now.strftime('%H:%M:%S'),
                'year': now.strftime('%Y'),
                'month': now.strftime('%m'),
                'day': now.strftime('%d'),
                'hour': now.strftime('%H'),
                'minute': now.strftime('%M'),
                'second': now.strftime('%S'),
                'received_at': now.isoformat(),
                'processing_mode': mode,
                'sensor_id': sensor_id,
                'sensor_type': sensor_type
            })
            
            # Store the reading
            self.ref.child(path).set(reading_data)
            
            # Update metadata
            metadata_path = f"sensor_data/{sensor_id}/metadata"
            metadata_ref = self.ref.child(metadata_path)
            metadata = metadata_ref.get() or {}
            
            if not metadata:
                metadata_ref.set({
                    'type': sensor_type,
                    'created_at': now.isoformat(),
                    'created_at_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                    'last_update': now.isoformat(),
                    'last_update_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                    'total_readings': 1,
                    'latest_reading': reading_data
                })
            else:
                metadata_ref.update({
                    'last_update': now.isoformat(),
                    'last_update_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                    'total_readings': (metadata.get('total_readings', 0) + 1),
                    'latest_reading': reading_data
                })
            
            logger.info(f"✅ Stored reading for {sensor_id} at {now.strftime('%Y-%m-%d %H:%M:%S')}")
            return time_key
            
        except Exception as e:
            logger.error(f"❌ Failed to store data: {e}")
            return None
    
    async def store_optimization_result(self, optimization_data: Dict[str, Any]) -> str:
        """Store AI optimization results with date/time"""
        if not self.connected:
            return None
        
        try:
            sensor_id = optimization_data.get('sensor_id', 'unknown')
            now = datetime.now()
            
            # Generate unique key with date
            key = f"opt_{now.strftime('%Y%m%d_%H%M%S')}_{int(now.timestamp() * 1000)}"
            
            # Store in optimizations with date-based path
            path = f"optimizations/{sensor_id}/{now.strftime('%Y/%m/%d')}/{key}"
            
            opt_data = {
                **optimization_data,
                'stored_at': now.isoformat(),
                'stored_at_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp_ms': int(now.timestamp() * 1000),
                'timestamp': int(now.timestamp()),
                'date': now.strftime('%Y-%m-%d'),
                'time': now.strftime('%H:%M:%S')
            }
            
            self.ref.child(path).set(opt_data)
            
            # Update optimization metadata
            opt_meta_ref = self.ref.child('optimizations/metadata')
            current_count = opt_meta_ref.child('total_count').get() or 0
            opt_meta_ref.update({
                'last_update': now.isoformat(),
                'last_update_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                'total_count': current_count + 1,
                'last_optimization': {
                    'sensor_id': sensor_id,
                    'timestamp': now.strftime('%Y-%m-%d %H:%M:%S'),
                    'score': optimization_data.get('optimization_metrics', {}).get('optimization_score', 0)
                }
            })
            
            # Update AI performance metrics
            score = optimization_data.get('optimization_metrics', {}).get('optimization_score', 0)
            await self._update_ai_performance(score, sensor_id, now)
            
            logger.info(f"✅ Stored optimization for {sensor_id} at {now.strftime('%Y-%m-%d %H:%M:%S')} (Score: {score:.1f})")
            return key
            
        except Exception as e:
            logger.error(f"❌ Failed to store optimization: {e}")
            return None
    
    async def _update_ai_performance(self, new_score: float, sensor_id: str, timestamp: datetime = None):
        """Update AI performance metrics with date/time"""
        if timestamp is None:
            timestamp = datetime.now()
        
        try:
            # Get current metrics
            perf_ref = self.ref.child('ai_performance')
            current = perf_ref.get() or {
                'total_optimizations': 0, 
                'average_score': 0,
                'sensor_scores': {},
                'history': []
            }
            
            total_opt = current.get('total_optimizations', 0)
            avg_score = current.get('average_score', 0)
            
            # Calculate new average
            new_total = total_opt + 1
            new_avg = ((avg_score * total_opt) + new_score) / new_total if total_opt > 0 else new_score
            
            # Update sensor-specific scores
            sensor_scores = current.get('sensor_scores', {})
            if sensor_id not in sensor_scores:
                sensor_scores[sensor_id] = {'average': 0, 'count': 0, 'history': []}
            
            sensor_data = sensor_scores[sensor_id]
            sensor_count = sensor_data['count'] + 1
            sensor_avg = ((sensor_data['average'] * sensor_data['count']) + new_score) / sensor_count
            
            # Add to history (keep last 10)
            history = sensor_data.get('history', [])
            history.append({
                'score': new_score,
                'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp_ms': int(timestamp.timestamp() * 1000)
            })
            if len(history) > 10:
                history = history[-10:]
            
            sensor_scores[sensor_id] = {
                'average': round(sensor_avg, 2),
                'count': sensor_count,
                'last_score': new_score,
                'last_update': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'history': history
            }
            
            # Update global history
            global_history = current.get('history', [])
            global_history.append({
                'sensor_id': sensor_id,
                'score': new_score,
                'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp_ms': int(timestamp.timestamp() * 1000)
            })
            if len(global_history) > 50:
                global_history = global_history[-50:]
            
            # Update
            perf_ref.update({
                'total_optimizations': new_total,
                'average_score': round(new_avg, 2),
                'sensor_scores': sensor_scores,
                'history': global_history,
                'last_update': timestamp.isoformat(),
                'last_update_readable': timestamp.strftime('%Y-%m-%d %H:%M:%S')
            })
            
        except Exception as e:
            logger.error(f"Failed to update AI performance: {e}")
    
    async def get_sensor_data(self, sensor_id: str, mode: str = None, limit: int = 50) -> List[Dict]:
        """Get recent sensor data with date/time information - FIXED VERSION"""
        if not self.connected:
            return []

        try:
            data_list = []

            # Try both modes if mode is None
            modes_to_check = [mode] if mode else ['direct', 'ai_optimized']

            for current_mode in modes_to_check:
                # Try the table format path first
                table_path = f"sensor_data/{sensor_id}/readings"
                table_ref = self.ref.child(table_path)
                table_snapshot = table_ref.get() or {}

                # Navigate through date structure
                if isinstance(table_snapshot, dict):
                    for year, year_data in table_snapshot.items():
                        if not isinstance(year_data, dict):
                            continue
                        for month, month_data in year_data.items():
                            if not isinstance(month_data, dict):
                                continue
                            for day, day_data in month_data.items():
                                if not isinstance(day_data, dict):
                                    continue
                                for timestamp, reading in day_data.items():
                                    if isinstance(reading, dict):
                                        reading['_firebase_path'] = 'table_format'
                                        data_list.append(reading)

                # Try the modes path as fallback
                modes_path = f"modes/{current_mode}/{sensor_id}"
                modes_ref = self.ref.child(modes_path)
                modes_snapshot = modes_ref.get() or {}

                if isinstance(modes_snapshot, dict):
                    for year, year_data in modes_snapshot.items():
                        if year == 'metadata' or not isinstance(year_data, dict):
                            continue
                        for month, month_data in year_data.items():
                            if not isinstance(month_data, dict):
                                continue
                            for day, day_data in month_data.items():
                                if not isinstance(day_data, dict):
                                    continue
                                for key, value in day_data.items():
                                    if isinstance(value, dict):
                                        value['_firebase_path'] = 'modes_format'
                                        data_list.append(value)

            # Remove duplicates and sort by timestamp_ms
            unique_data = {}
            for item in data_list:
                ts = item.get('timestamp_ms', item.get('timestamp', 0))
                if ts:
                    unique_data[ts] = item

            # Sort by timestamp (newest first)
            sorted_data = sorted(unique_data.values(), 
                               key=lambda x: x.get('timestamp_ms', x.get('timestamp', 0)), 
                               reverse=True)

            logger.info(f"Retrieved {len(sorted_data)} records for {sensor_id}")
            return sorted_data[:limit]

        except Exception as e:
            logger.error(f"Failed to get sensor data: {e}")
            return []
    async def get_sensor_data_by_date(self, sensor_id: str, date: str) -> List[Dict]:
        """Get sensor data for a specific date (format: YYYY-MM-DD)"""
        if not self.connected:
            return []
        
        try:
            data_list = []
            year, month, day = date.split('-')
            
            # Try both modes
            for mode in ['direct', 'ai_optimized']:
                path = f"modes/{mode}/{sensor_id}/{year}/{month}/{day}"
                snapshot = self.ref.child(path).get() or {}
                
                for key, value in snapshot.items():
                    if isinstance(value, dict):
                        data_list.append(value)
            
            # Sort by timestamp
            data_list.sort(key=lambda x: x.get('timestamp_ms', 0), reverse=True)
            
            return data_list
            
        except Exception as e:
            logger.error(f"Failed to get sensor data by date: {e}")
            return []
    
    async def get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        if not self.connected:
            return {}
        
        try:
            stats = {
                'firebase_connected': self.connected,
                'current_mode': self.mode,
                'modes': {},
                'sensors': [],
                'sensor_count': 0,
                'optimizations': 0,
                'ai_performance': {},
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Get mode statistics
            modes_ref = self.ref.child('modes')
            modes_snapshot = modes_ref.get()
            
            if modes_snapshot:
                for mode, mode_data in modes_snapshot.items():
                    if mode != 'metadata' and isinstance(mode_data, dict):
                        if 'metadata' in mode_data:
                            stats['modes'][mode] = mode_data['metadata'].get('total_count', 0)
            
            # Get sensor information
            sensors_ref = self.ref.child('sensors')
            sensors_snapshot = sensors_ref.get()
            
            if sensors_snapshot:
                for sensor_id, sensor_data in sensors_snapshot.items():
                    if sensor_id != 'metadata' and isinstance(sensor_data, dict):
                        if 'metadata' in sensor_data:
                            meta = sensor_data['metadata']
                            stats['sensors'].append({
                                'id': sensor_id,
                                'type': meta.get('sensor_type', 'unknown'),
                                'direct_count': meta.get('direct_data_count', 0),
                                'ai_count': meta.get('ai_optimized_data_count', 0),
                                'last_update': meta.get('last_update_readable', meta.get('last_update', 'never')),
                                'last_value': meta.get('last_data', {}).get('value', 'N/A')
                            })
            
            stats['sensor_count'] = len(stats['sensors'])
            
            # Get optimization count
            opt_meta = self.ref.child('optimizations/metadata').get()
            if opt_meta and isinstance(opt_meta, dict):
                stats['optimizations'] = opt_meta.get('total_count', 0)
                stats['last_optimization'] = opt_meta.get('last_optimization', {})
            
            # Get AI performance
            ai_perf = self.ref.child('ai_performance').get()
            if ai_perf and isinstance(ai_perf, dict):
                stats['ai_performance'] = {
                    'total_optimizations': ai_perf.get('total_optimizations', 0),
                    'average_score': ai_perf.get('average_score', 0),
                    'last_update': ai_perf.get('last_update_readable', ai_perf.get('last_update', 'never'))
                }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get system stats: {e}")
            return {}
    
    async def switch_mode(self, new_mode: str):
        """Switch between direct and AI optimized modes"""
        old_mode = self.mode
        self.set_mode(new_mode)
        
        # Log the mode switch
        if self.connected:
            try:
                now = datetime.now()
                switch_log = {
                    'old_mode': old_mode,
                    'new_mode': new_mode,
                    'timestamp': now.isoformat(),
                    'timestamp_readable': now.strftime('%Y-%m-%d %H:%M:%S'),
                    'timestamp_ms': int(now.timestamp() * 1000),
                    'system_state': 'active'
                }
                self.ref.child('mode_switches').push(switch_log)
                logger.info(f"Mode switched from {old_mode} to {new_mode} at {now.strftime('%Y-%m-%d %H:%M:%S')}")
            except Exception as e:
                logger.error(f"Failed to log mode switch: {e}")
        
        return {'success': True, 'old_mode': old_mode, 'new_mode': new_mode}
    
    async def cleanup_old_data(self, days_old: int = 1):
        """Cleanup old data from Firebase (simplified version)"""
        try:
            logger.info(f"[INFO] Simulating cleanup of data older than {days_old} days")
            # For now, just log the cleanup operation
            # In production, you would add actual cleanup logic here
            return True
        except Exception as e:
            logger.error(f"[ERROR] Cleanup error: {e}")
            return False
    
    async def get_optimization_results(self, limit: int = 10) -> List[Dict]:
        """Get recent optimization results with date/time"""
        if not self.connected:
            return []
        
        try:
            optimizations_ref = self.ref.child('optimizations')
            snapshot = optimizations_ref.get() or {}
            
            results = []
            for sensor_id, sensor_data in snapshot.items():
                if sensor_id == 'metadata' or not isinstance(sensor_data, dict):
                    continue
                
                # Navigate through year/month/day structure
                for year, year_data in sensor_data.items():
                    if not isinstance(year_data, dict):
                        continue
                    for month, month_data in year_data.items():
                        if not isinstance(month_data, dict):
                            continue
                        for day, day_data in month_data.items():
                            if not isinstance(day_data, dict):
                                continue
                            for key, value in day_data.items():
                                if isinstance(value, dict):
                                    results.append(value)
            
            # Sort by timestamp_ms
            results.sort(key=lambda x: x.get('timestamp_ms', 0), reverse=True)
            return results[:limit]
            
        except Exception as e:
            logger.error(f"Failed to get optimization results: {e}")
            return []
    
    async def get_mode_comparison(self, limit: int = 50) -> Dict[str, Any]:
        """Get comparison between direct and AI modes"""
        try:
            comparison = {
                "direct": {"data": [], "stats": {}},
                "ai_optimized": {"data": [], "stats": {}},
                "comparison": {
                    "direct_total": 0,
                    "ai_total": 0,
                    "data_ratio": 0,
                    "last_updated": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            }
            
            if self.connected:
                # Get direct mode data
                direct_data = await self._get_all_mode_data('direct', limit)
                ai_data = await self._get_all_mode_data('ai_optimized', limit)
                
                comparison["direct"]["data"] = direct_data
                comparison["ai_optimized"]["data"] = ai_data
                
                # Calculate totals
                direct_total = len(direct_data)
                ai_total = len(ai_data)
                
                comparison["comparison"]["direct_total"] = direct_total
                comparison["comparison"]["ai_total"] = ai_total
                
                if direct_total > 0:
                    comparison["comparison"]["data_ratio"] = round((ai_total / direct_total) * 100, 2)
                
                # Add stats
                comparison["direct"]["stats"] = {
                    "total": direct_total,
                    "sensors": len(set(d.get('sensor_id') for d in direct_data if d.get('sensor_id')))
                }
                
                comparison["ai_optimized"]["stats"] = {
                    "total": ai_total,
                    "sensors": len(set(d.get('sensor_id') for d in ai_data if d.get('sensor_id'))),
                    "avg_efficiency": sum(d.get('optimization_score', 0) for d in ai_data) / max(ai_total, 1)
                }
            
            return comparison
            
        except Exception as e:
            logger.error(f"Failed to get mode comparison: {e}")
            return {
                "direct": {"data": [], "stats": {}},
                "ai_optimized": {"data": [], "stats": {}},
                "comparison": {
                    "direct_total": 0,
                    "ai_total": 0,
                    "data_ratio": 0,
                    "last_updated": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            }
    
    async def _get_all_mode_data(self, mode: str, limit: int) -> List[Dict]:
        """Helper to get all data for a specific mode"""
        data_list = []
        try:
            mode_ref = self.ref.child(f'modes/{mode}')
            snapshot = mode_ref.get() or {}
            
            for sensor_id, sensor_data in snapshot.items():
                if sensor_id == 'metadata' or not isinstance(sensor_data, dict):
                    continue
                
                # Navigate through date structure
                for year, year_data in sensor_data.items():
                    if not isinstance(year_data, dict):
                        continue
                    for month, month_data in year_data.items():
                        if not isinstance(month_data, dict):
                            continue
                        for day, day_data in month_data.items():
                            if not isinstance(day_data, dict):
                                continue
                            for key, value in day_data.items():
                                if isinstance(value, dict):
                                    data_list.append(value)
            
            # Sort and limit
            data_list.sort(key=lambda x: x.get('timestamp_ms', 0), reverse=True)
            return data_list[:limit]
            
        except Exception as e:
            logger.error(f"Failed to get mode data: {e}")
            return []

# Singleton instance
firebase_manager = FirebaseManager()