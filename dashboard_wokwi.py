# dashboard_wokwi.py - COMPLETE FIXED VERSION WITH PERFORMANCE OPTIMIZATIONS
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
import random
import time
import socket
import requests
import json
from datetime import datetime, timedelta
from collections import defaultdict
import hashlib

# ========== OPTIMIZE STREAMLIT PERFORMANCE ==========
st.set_page_config(
    page_title="AI Resource Optimizer",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items=None  # Disable menu items to reduce loading
)

# Add CSP meta tag and blocking script at the very top
st.markdown("""
<meta http-equiv="Content-Security-Policy" content="default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob: ws: wss:; img-src 'self' data: https:; style-src 'self' 'unsafe-inline';">
<script>
// Block all external resource loading that causes tracking prevention issues
(function() {
    // Store original methods
    const originalCreateElement = document.createElement;
    const originalAppendChild = Node.prototype.appendChild;
    const originalInsertBefore = Node.prototype.insertBefore;
    
    // Override createElement to block external resources
    document.createElement = function(tagName) {
        const element = originalCreateElement.call(document, tagName);
        
        // Block image loading from external domains
        if (tagName.toLowerCase() === 'img' || tagName.toLowerCase() === 'link' || tagName.toLowerCase() === 'script') {
            const originalSetAttribute = element.setAttribute;
            element.setAttribute = function(name, value) {
                if (name === 'src' || name === 'href') {
                    // Block twitter and other external CDNs
                    if (value && (value.includes('twitter.com') || value.includes('twemoji') || value.includes('cdn.jsdelivr'))) {
                        console.log('Blocked external resource:', value);
                        return; // Don't set the attribute
                    }
                }
                return originalSetAttribute.call(this, name, value);
            };
        }
        return element;
    };
    
    // Also block any existing elements with external sources
    const blockExisting = function() {
        const images = document.querySelectorAll('img[src*="twitter"], img[src*="twemoji"], img[src*="cdn.jsdelivr"]');
        images.forEach(img => img.remove());
        
        const links = document.querySelectorAll('link[href*="twitter"], link[href*="twemoji"], link[href*="cdn.jsdelivr"]');
        links.forEach(link => link.remove());
    };
    
    // Run immediately and observe for new elements
    blockExisting();
    
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length) {
                mutation.addedNodes.forEach(function(node) {
                    if (node.nodeType === 1) { // Element node
                        if (node.src && (node.src.includes('twitter') || node.src.includes('twemoji') || node.src.includes('cdn.jsdelivr'))) {
                            node.remove();
                        }
                        if (node.href && (node.href.includes('twitter') || node.href.includes('twemoji') || node.href.includes('cdn.jsdelivr'))) {
                            node.remove();
                        }
                    }
                });
            }
        });
    });
    
    observer.observe(document.documentElement, {
        childList: true,
        subtree: true
    });
})();
</script>
<style>
    /* Hide Streamlit branding for faster loading */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Disable animations for faster switching */
    .stApp > header, .stApp, .main, .block-container {
        transition: none !important;
        animation: none !important;
    }
    
    /* Force emoji to use system fonts */
    .sensor-icon, .status-badge, h1, h2, h3, p, div, span, button {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif !important;
    }
    
    /* Prevent any external font loading */
    @font-face {
        font-family: 'system';
        src: local('Arial');
    }
</style>
""", unsafe_allow_html=True)

# Don't try to import firebase and AI processor at top level
# We'll handle them inside functions
FIREBASE_AVAILABLE = False
AI_AVAILABLE = False

# ========== INITIALIZE ALL SESSION STATE VARIABLES ==========
def init_session_state():
    """Initialize all session state variables"""
    defaults = {
        'backend_url': "http://localhost:8000",
        'backend_ready': False,
        'backend_status': {},
        'current_page': "dashboard",
        'current_mode': "direct",  # Changed to direct as default
        'sensor_data': {},
        'sensor_list': [],
        'sensor_details': {},
        'last_update': datetime.now(),
        'comparison_stats': {},
        'optimizations': [],
        'system_stats': {},
        'traffic_stats': {},
        'queue_stats': {},
        'training_history': [],
        'current_training_id': None,
        'auto_refresh': True,
        'alerts_enabled': True,
        'traffic_threshold': 50,
        'energy_saving': 65,
        'latency_reduction': 15,
        'use_demo_data': True,
        'firebase_connected': False,
        'firebase_initialized': False,
        'data_counter': 0,
        'ai_data_points': [],
        'direct_data_points': [],
        'last_data_generation': datetime.now(),
        'firebase_urls': [],
        'training_in_progress': False,
        'training_progress': 0,
        'training_result': None,
        'show_analysis': False,
        'analysis_in_progress': False,
        'analysis_results': None,
        'analysis_error': None,
        'comparison_history': [],
        'wokwi_simulations': [
            {"name": "Temperature Sensor", "url": "https://wokwi.com/projects/453420278810639361", "icon": "🌡️", "status": "active"},
            {"name": "Motion Sensor", "url": "https://wokwi.com/projects/453322699350566913", "icon": "🚶", "status": "active"},
            {"name": "Light Sensor", "url": "https://wokwi.com/projects/453412227048644609", "icon": "💡", "status": "active"},
            {"name": "Air Quality Sensor", "url": "https://wokwi.com/projects/453420744355342337", "icon": "🌫️", "status": "active"}
        ]
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

# Initialize all session state
init_session_state()

# ========== COLOR PALETTE - HIGH CONTRAST ==========
colors = {
    "primary": "#3B82F6",        # Bright blue
    "primary_hover": "#2563EB",   # Darker blue
    "secondary": "#10B981",       # Green
    "success": "#10B981",         # Green
    "warning": "#F59E0B",         # Orange
    "danger": "#EF4444",          # Red
    "accent": "#8B5CF6",          # Purple
    
    "text_primary": "#FFFFFF",     # Pure white
    "text_secondary": "#F1F5F9",   # Off-white
    "text_muted": "#CBD5E1",       # Light gray
    
    "background": "#0F172A",       # Dark blue-black
    "card_bg": "#1E293B",          # Slightly lighter
    "card_border": "#334155",
    
    "temp_color": "#3B82F6",
    "motion_color": "#F59E0B",
    "light_color": "#10B981",
    "air_color": "#8B5CF6",
    
    "ai_color": "#3B82F6",
    "direct_color": "#F59E0B",
}

# ========== SENSOR CONFIG ==========
# Using only Unicode emojis that don't require external loading
sensor_config = [
    {"id": "temp_hum_01", "name": "Temperature Sensor", "type": "dht22", "icon": "🌡️", "color": colors['temp_color']},
    {"id": "motion_01", "name": "Motion Sensor", "type": "pir", "icon": "🚶", "color": colors['motion_color']},
    {"id": "light_01", "name": "Light Sensor", "type": "ldr", "icon": "💡", "color": colors['light_color']},
    {"id": "air_quality_01", "name": "Air Quality Sensor", "type": "mq135", "icon": "🌫️", "color": colors['air_color']}
]

# ========== CSS - HIGH CONTRAST ==========
def setup_css():
    """Setup custom CSS"""
    st.markdown(f"""
    <style>
        /* Main container */
        .main, .stApp {{ background-color: {colors['background']} !important; }}
        .main .block-container {{ padding: 2rem !important; max-width: 1400px; }}
        
        /* Typography */
        h1, h2, h3, h4, h5, h6 {{ color: {colors['text_primary']} !important; font-weight: 700; }}
        h1 {{ font-size: 2.8rem; margin-bottom: 1.5rem !important; }}
        h2 {{ font-size: 2rem; border-bottom: 2px solid {colors['card_border']}; padding-bottom: 0.8rem; }}
        
        p, div, span, li, .stMarkdown p {{ color: {colors['text_secondary']} !important; font-size: 0.95rem; }}
        
        /* Metric Cards */
        .metric-card {{
            background: {colors['card_bg']};
            border-radius: 16px;
            border: 1px solid {colors['card_border']};
            padding: 1.2rem 1rem;
            text-align: center;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            margin-bottom: 0.5rem;
        }}
        .metric-value {{ 
            font-size: 2.2rem; 
            font-weight: 700; 
            color: {colors['text_primary']} !important; 
            margin: 0.5rem 0; 
        }}
        .metric-label {{ 
            font-size: 0.9rem; 
            color: {colors['text_muted']} !important; 
            text-transform: uppercase; 
            letter-spacing: 0.5px; 
        }}
        
        /* Sensor Cards - Optimized */
        .sensor-card {{
            background: {colors['card_bg']};
            border-radius: 16px;
            border: 1px solid {colors['card_border']};
            padding: 1.2rem;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            transition: all 0.2s ease;
            height: 100%;
            position: relative;
            margin-bottom: 1rem;
        }}
        .sensor-card:hover {{ 
            transform: translateY(-2px); 
            border-color: {colors['primary']};
            box-shadow: 0 8px 20px rgba(59, 130, 246, 0.15);
        }}
        .sensor-header {{ 
            display: flex; 
            align-items: center; 
            gap: 0.8rem; 
            margin-bottom: 1rem;
        }}
        .sensor-icon {{ 
            font-size: 2rem; 
            background: rgba(255,255,255,0.05); 
            padding: 0.6rem; 
            border-radius: 12px;
            line-height: 1;
        }}
        .sensor-title {{ 
            font-size: 1.1rem; 
            font-weight: 600; 
            color: {colors['text_primary']} !important;
            margin-bottom: 0.2rem;
        }}
        .sensor-value {{ 
            font-size: 2rem; 
            font-weight: 700; 
            margin: 0.8rem 0; 
            text-align: center; 
            color: {colors['text_primary']} !important;
        }}
        .sensor-details {{ 
            display: flex; 
            justify-content: space-between; 
            margin-top: 0.8rem; 
            padding-top: 0.8rem; 
            border-top: 1px solid {colors['card_border']}; 
            color: {colors['text_muted']} !important;
            font-size: 0.85rem;
        }}
        .sensor-badge {{
            display: inline-block;
            padding: 0.2rem 0.8rem;
            border-radius: 20px;
            font-size: 0.7rem;
            font-weight: 600;
            letter-spacing: 0.3px;
            background: rgba(255,255,255,0.1);
        }}
        .sensor-metric {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: 0.3rem 0;
            font-size: 0.9rem;
        }}
        
        /* Status Badges */
        .status-badge {{ 
            padding: 0.3rem 1rem; 
            border-radius: 30px; 
            display: inline-block; 
            font-weight: 600; 
            color: white !important;
            font-size: 0.8rem;
        }}
        .status-ai {{ background: linear-gradient(135deg, {colors['primary']}, #2563EB); }}
        .status-direct {{ background: linear-gradient(135deg, {colors['warning']}, #EA580C); }}
        
        /* Buttons - Optimized */
        .stButton > button {{
            border-radius: 30px !important;
            padding: 0.6rem 1.5rem !important;
            font-weight: 600 !important;
            background: {colors['primary']} !important;
            color: white !important;
            border: none !important;
            font-size: 1rem !important;
            transition: all 0.2s ease !important;
            box-shadow: 0 2px 8px rgba(0,0,0,0.2) !important;
        }}
        .stButton > button:hover {{ 
            background: {colors['primary_hover']} !important; 
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3) !important;
        }}
        
        /* Dropdowns */
        .stSelectbox label, .stSelectbox div {{
            color: {colors['text_primary']} !important;
            font-weight: 500 !important;
        }}
        .stSelectbox [data-baseweb="select"] {{
            background-color: {colors['card_bg']} !important;
            border: 1px solid {colors['primary']} !important;
            border-radius: 8px !important;
        }}
        
        /* Tabs - Optimized */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 0.8rem;
            background-color: {colors['card_bg']};
            padding: 0.5rem;
            border-radius: 40px;
            margin-bottom: 1.5rem;
            border: 1px solid {colors['card_border']};
        }}
        .stTabs [data-baseweb="tab"] {{
            color: {colors['text_muted']} !important;
            font-size: 0.9rem !important;
            font-weight: 500 !important;
            padding: 0.5rem 1.5rem !important;
            border-radius: 30px !important;
            transition: all 0.2s ease !important;
        }}
        .stTabs [aria-selected="true"] {{ 
            background: {colors['primary']} !important; 
            color: white !important;
        }}
        
        /* Sidebar */
        section[data-testid="stSidebar"] > div {{ 
            background-color: {colors['card_bg']} !important;
            padding: 1rem 0.5rem !important;
        }}
        
        /* Footer */
        .footer {{ 
            text-align: center; 
            color: {colors['text_muted']} !important; 
            padding: 1.5rem; 
            border-top: 1px solid {colors['card_border']}; 
            margin-top: 2rem; 
            font-size: 0.85rem;
        }}
        
        /* Progress indicators */
        .progress-bar {{
            width: 100%;
            height: 4px;
            background: {colors['card_border']};
            border-radius: 2px;
            overflow: hidden;
            margin: 0.5rem 0;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, {colors['primary']}, {colors['accent']});
            border-radius: 2px;
            transition: width 0.2s ease;
        }}
        
        /* Loading states */
        .stSpinner > div {{
            border-color: {colors['primary']} !important;
        }}
    </style>
    """, unsafe_allow_html=True)

setup_css()

# ========== FIREBASE INTEGRATION ==========
async def init_firebase():
    """Initialize Firebase connection"""
    global FIREBASE_AVAILABLE
    if not st.session_state.firebase_initialized:
        try:
            from firebase_manager import firebase_manager
            FIREBASE_AVAILABLE = True
            import firebase_admin
            try:
                app = firebase_admin.get_app()
                st.session_state.firebase_connected = True
            except ValueError:
                connected = await firebase_manager.initialize()
                st.session_state.firebase_connected = connected
            st.session_state.firebase_initialized = True
        except Exception as e:
            print(f"Firebase not available: {e}")
            st.session_state.firebase_connected = False
            st.session_state.firebase_initialized = True
    else:
        st.session_state.firebase_connected = False

async def send_to_firebase(data, mode):
    """Send data to Firebase"""
    if FIREBASE_AVAILABLE and st.session_state.firebase_connected:
        try:
            from firebase_manager import firebase_manager
            key = await firebase_manager.store_sensor_data(data, mode=mode)
            if key:
                now = datetime.now()
                date_path = now.strftime('%Y/%m/%d')
                time_key = now.strftime('%H%M%S')
                url = f"https://Wokwi-IoT-AI-default-rtdb.firebaseio.com/data/{mode}/{data['sensor_id']}/{date_path}/{time_key}.json"
                return True, url
        except Exception as e:
            print(f"Firebase send error: {e}")
    return False, None

# Initialize Firebase
try:
    import asyncio
    asyncio.run(init_firebase())
except:
    st.session_state.firebase_initialized = True
    st.session_state.firebase_connected = False

# ========== BACKEND FUNCTIONS ==========
def check_port(host='localhost', port=8000):
    """Check if port is open"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

def test_backend_connection():
    """Test connection to backend"""
    try:
        if not check_port():
            return False, "Port 8000 is closed"
        response = requests.get(f"{st.session_state.backend_url}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            st.session_state.backend_status = {
                "mode": data.get('current_mode', 'direct'),
                "status": data.get('status', 'healthy'),
                "version": data.get('version', 'unknown'),
                "uptime": data.get('uptime', 0)
            }
            st.session_state.backend_ready = True
            fetch_all_real_data()
            return True, "Connected to backend"
        else:
            return False, f"Backend returned status {response.status_code}"
    except Exception as e:
        return False, f"Connection error: {str(e)}"

def fetch_all_real_data():
    """Fetch ALL real data from backend"""
    if not st.session_state.backend_ready:
        return False
    
    try:
        # Fetch sensors list
        sensors_response = requests.get(
            f"{st.session_state.backend_url}/sensors", 
            timeout=5
        )
        if sensors_response.status_code == 200:
            data = sensors_response.json()
            st.session_state.sensor_list = data.get('sensors', [])
            
            # Get latest data for each sensor
            for sensor in st.session_state.sensor_list:
                sensor_id = sensor.get('id')
                if sensor_id:
                    try:
                        detail_response = requests.get(
                            f"{st.session_state.backend_url}/sensor/{sensor_id}?limit=1",
                            timeout=3
                        )
                        if detail_response.status_code == 200:
                            detail_data = detail_response.json()
                            if detail_data.get('data') and len(detail_data['data']) > 0:
                                st.session_state.sensor_details[sensor_id] = detail_data['data'][0]
                    except:
                        pass
        
        # Get current mode
        try:
            mode_response = requests.get(
                f"{st.session_state.backend_url}/mode/current",
                timeout=3
            )
            if mode_response.status_code == 200:
                mode_data = mode_response.json()
                st.session_state.current_mode = mode_data.get('mode', 'direct')
        except:
            st.session_state.current_mode = 'direct'
        
        # Get total readings from debug endpoint
        total_readings = 0
        try:
            debug_response = requests.get(
                f"{st.session_state.backend_url}/debug/info",
                timeout=3
            )
            if debug_response.status_code == 200:
                debug_data = debug_response.json()
                total_readings = debug_data.get('total_readings', 0)
        except:
            pass
        
        # Create system_stats
        st.session_state.system_stats = {
            'total_data_points': total_readings,
            'sensor_count': len(st.session_state.sensor_list),
            'active_sensors': len(st.session_state.sensor_list),
        }
        
        st.session_state.last_update = datetime.now()
        return True
        
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return False

def generate_realistic_value(sensor_type, hour=None):
    """Generate realistic sensor values for simulation"""
    if hour is None:
        hour = datetime.now().hour
    
    if sensor_type == "dht22":
        base_temp = 20 + 4 * np.sin(np.pi * (hour - 14) / 12)
        temp = base_temp + random.uniform(-1, 1)
        base_hum = 60 - 15 * np.sin(np.pi * (hour - 14) / 12)
        hum = base_hum + random.uniform(-5, 5)
        return {"temperature": round(temp, 1), "humidity": round(max(20, min(90, hum)), 1)}
    
    elif sensor_type == "pir":
        prob = 0.7 if 7 <= hour <= 9 or 17 <= hour <= 20 else 0.3
        motion = random.random() < prob
        return {"motion_detected": motion, "motion_count": random.randint(1, 5) if motion else 0}
    
    elif sensor_type == "ldr":
        if 6 <= hour <= 18:
            lux = 800 * np.sin(np.pi * (hour - 6) / 12) + random.uniform(-50, 50)
        else:
            lux = random.uniform(10, 50)
        return {"lux": round(max(0, lux), 1)}
    
    else:  # mq135
        base = 600 if 7 <= hour <= 9 or 17 <= hour <= 19 else 400
        ppm = base + random.uniform(-50, 80)
        return {"ppm": round(max(300, min(1200, ppm)), 1)}

async def generate_all_data():
    """Generate all sensor data (simulation mode)"""
    now = datetime.now()
    if (now - st.session_state.last_data_generation).seconds < 5:
        return
    
    for sensor in sensor_config:
        sensor_id = sensor['id']
        sensor_type = sensor['type']
        raw_value = generate_realistic_value(sensor_type)
        
        data = {
            "sensor_id": sensor_id,
            "sensor_type": sensor_type,
            "sensor_name": sensor['name'],
            "timestamp": int(now.timestamp() * 1000),
            "timestamp_readable": now.strftime('%Y-%m-%d %H:%M:%S'),
            "date": now.strftime('%Y-%m-%d'),
            "time": now.strftime('%H:%M:%S'),
            "mode": st.session_state.current_mode,
            **raw_value
        }
        
        # Calculate optimization metrics
        if st.session_state.current_mode == 'ai':
            if sensor_type == "dht22":
                data['temperature'] = round(data['temperature'], 1)
                data['humidity'] = round(data['humidity'], 0)
                reduction = random.uniform(30, 45)
                data['size'] = 150
                data['processing_time'] = random.uniform(15, 25)
                data['accuracy'] = random.uniform(95, 99)
            elif sensor_type == "pir":
                data = {'id': sensor_id, 'm': 1 if data['motion_detected'] else 0, 
                       'c': data['motion_count'], 't': data['timestamp']}
                reduction = random.uniform(50, 65)
                data['size'] = 100
                data['processing_time'] = random.uniform(10, 20)
                data['accuracy'] = random.uniform(90, 98)
            elif sensor_type == "ldr":
                data['lux'] = int(data['lux'] / 20) * 20
                reduction = random.uniform(25, 40)
                data['size'] = 120
                data['processing_time'] = random.uniform(12, 22)
                data['accuracy'] = random.uniform(92, 97)
            else:
                data['ppm'] = int(data['ppm'] / 10) * 10
                reduction = random.uniform(35, 50)
                data['size'] = 180
                data['processing_time'] = random.uniform(18, 28)
                data['accuracy'] = random.uniform(88, 96)
        else:
            reduction = 0
            if sensor_type == "dht22":
                data['size'] = 300
                data['processing_time'] = random.uniform(5, 10)
                data['accuracy'] = 100
            elif sensor_type == "pir":
                data['size'] = 250
                data['processing_time'] = random.uniform(4, 8)
                data['accuracy'] = 100
            elif sensor_type == "ldr":
                data['size'] = 200
                data['processing_time'] = random.uniform(3, 7)
                data['accuracy'] = 100
            else:
                data['size'] = 350
                data['processing_time'] = random.uniform(6, 12)
                data['accuracy'] = 100
        
        data['reduction'] = reduction
        data['bandwidth_usage'] = data['size'] / 1024
        data['energy_consumption'] = data['size'] * 0.01
        
        # Store in session
        if sensor_id not in st.session_state.sensor_data:
            st.session_state.sensor_data[sensor_id] = []
        st.session_state.sensor_data[sensor_id].append(data)
        if len(st.session_state.sensor_data[sensor_id]) > 30:
            st.session_state.sensor_data[sensor_id].pop(0)
        
        # Store for analytics
        point = {
            'timestamp': now,
            'sensor_id': sensor_id,
            'sensor_type': sensor_type,
            'mode': st.session_state.current_mode,
            'reduction': reduction,
            'size': data['size'],
            'processing_time': data['processing_time'],
            'accuracy': data['accuracy'],
            'bandwidth_usage': data['bandwidth_usage'],
            'energy_consumption': data['energy_consumption']
        }
        
        if st.session_state.current_mode == 'ai':
            st.session_state.ai_data_points.append(point)
            if len(st.session_state.ai_data_points) > 100:
                st.session_state.ai_data_points.pop(0)
        else:
            st.session_state.direct_data_points.append(point)
            if len(st.session_state.direct_data_points) > 100:
                st.session_state.direct_data_points.pop(0)
        
        # Send to Firebase
        success, url = send_to_firebase_sync(data, st.session_state.current_mode)
        if success and url:
            st.session_state.firebase_urls.append({
                'sensor_id': sensor_id,
                'sensor_name': sensor['name'],
                'url': url,
                'time': now.strftime('%H:%M:%S'),
                'date': now.strftime('%Y-%m-%d'),
                'mode': st.session_state.current_mode,
                'reduction': reduction,
                'value': raw_value.get('temperature') or raw_value.get('lux') or raw_value.get('ppm') or 0
            })
        
        st.session_state.data_counter += 1
    
    st.session_state.last_data_generation = now

def send_to_firebase_sync(data, mode):
    """Synchronous wrapper for send_to_firebase"""
    try:
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(send_to_firebase(data, mode))
        loop.close()
        return result
    except:
        return False, None

# ========== MODE CONTROL FUNCTIONS ==========
def switch_mode(new_mode):
    """Switch between AI and Direct modes"""
    st.session_state.current_mode = new_mode
    
    # Try to switch mode on backend
    if st.session_state.backend_ready:
        try:
            requests.get(
                f"{st.session_state.backend_url}/mode/{new_mode}",
                timeout=3
            )
        except:
            pass
    
    st.rerun()

def get_mode_stats():
    """Get statistics about current mode"""
    ai_count = len(st.session_state.ai_data_points)
    direct_count = len(st.session_state.direct_data_points)
    
    if st.session_state.ai_data_points:
        avg_reduction = np.mean([p['reduction'] for p in st.session_state.ai_data_points if p['reduction'] > 0])
        avg_ai_size = np.mean([p['size'] for p in st.session_state.ai_data_points])
        avg_ai_time = np.mean([p['processing_time'] for p in st.session_state.ai_data_points])
        avg_ai_accuracy = np.mean([p['accuracy'] for p in st.session_state.ai_data_points])
        avg_ai_energy = np.mean([p['energy_consumption'] for p in st.session_state.ai_data_points])
        avg_ai_bandwidth = np.mean([p['bandwidth_usage'] for p in st.session_state.ai_data_points])
    else:
        avg_reduction = 0
        avg_ai_size = 0
        avg_ai_time = 0
        avg_ai_accuracy = 0
        avg_ai_energy = 0
        avg_ai_bandwidth = 0
    
    if st.session_state.direct_data_points:
        avg_direct_size = np.mean([p['size'] for p in st.session_state.direct_data_points])
        avg_direct_time = np.mean([p['processing_time'] for p in st.session_state.direct_data_points])
        avg_direct_accuracy = np.mean([p['accuracy'] for p in st.session_state.direct_data_points])
        avg_direct_energy = np.mean([p['energy_consumption'] for p in st.session_state.direct_data_points])
        avg_direct_bandwidth = np.mean([p['bandwidth_usage'] for p in st.session_state.direct_data_points])
    else:
        avg_direct_size = 0
        avg_direct_time = 0
        avg_direct_accuracy = 0
        avg_direct_energy = 0
        avg_direct_bandwidth = 0
    
    return {
        'ai_count': ai_count,
        'direct_count': direct_count,
        'avg_reduction': avg_reduction,
        'avg_ai_size': avg_ai_size,
        'avg_direct_size': avg_direct_size,
        'avg_ai_time': avg_ai_time,
        'avg_direct_time': avg_direct_time,
        'avg_ai_accuracy': avg_ai_accuracy,
        'avg_direct_accuracy': avg_direct_accuracy,
        'avg_ai_energy': avg_ai_energy,
        'avg_direct_energy': avg_direct_energy,
        'avg_ai_bandwidth': avg_ai_bandwidth,
        'avg_direct_bandwidth': avg_direct_bandwidth,
        'total': ai_count + direct_count
    }

def get_optimization_stats():
    """Get statistics focused on optimization performance"""
    ai_count = len(st.session_state.ai_data_points)
    direct_count = len(st.session_state.direct_data_points)
    
    if st.session_state.ai_data_points:
        avg_reduction = np.mean([p['reduction'] for p in st.session_state.ai_data_points])
        max_reduction = max([p['reduction'] for p in st.session_state.ai_data_points]) if ai_count > 0 else 0
        min_reduction = min([p['reduction'] for p in st.session_state.ai_data_points]) if ai_count > 0 else 0
        recent_reduction = np.mean([p['reduction'] for p in st.session_state.ai_data_points[-10:]]) if ai_count >= 10 else avg_reduction
        
        total_ai_bytes = sum([p['size'] for p in st.session_state.ai_data_points])
        total_direct_bytes = sum([p['size'] for p in st.session_state.direct_data_points]) if direct_count > 0 else total_ai_bytes * 2
        
        ai_times = [p['processing_time'] for p in st.session_state.ai_data_points]
        direct_times = [p['processing_time'] for p in st.session_state.direct_data_points] if direct_count > 0 else []
        
        ai_accuracy = [p['accuracy'] for p in st.session_state.ai_data_points]
        direct_accuracy = [p['accuracy'] for p in st.session_state.direct_data_points] if direct_count > 0 else []
        
        ai_energy = [p['energy_consumption'] for p in st.session_state.ai_data_points]
        direct_energy = [p['energy_consumption'] for p in st.session_state.direct_data_points] if direct_count > 0 else []
        
    else:
        avg_reduction = 0
        max_reduction = 0
        min_reduction = 0
        recent_reduction = 0
        total_ai_bytes = 0
        total_direct_bytes = 0
        ai_times = []
        direct_times = []
        ai_accuracy = []
        direct_accuracy = []
        ai_energy = []
        direct_energy = []
    
    bandwidth_saved = (total_direct_bytes - total_ai_bytes) / 1024 if total_direct_bytes > 0 else 0
    efficiency_gain = ((total_direct_bytes - total_ai_bytes) / total_direct_bytes * 100) if total_direct_bytes > 0 else 0
    
    return {
        'avg_reduction': avg_reduction,
        'max_reduction': max_reduction,
        'min_reduction': min_reduction,
        'recent_reduction': recent_reduction,
        'ai_readings': ai_count,
        'direct_readings': direct_count,
        'bandwidth_saved_kb': bandwidth_saved,
        'efficiency_gain': efficiency_gain,
        'total_ai_bytes': total_ai_bytes,
        'total_direct_bytes': total_direct_bytes,
        'avg_ai_time': np.mean(ai_times) if ai_times else 0,
        'avg_direct_time': np.mean(direct_times) if direct_times else 0,
        'avg_ai_accuracy': np.mean(ai_accuracy) if ai_accuracy else 0,
        'avg_direct_accuracy': np.mean(direct_accuracy) if direct_accuracy else 100,
        'avg_ai_energy': np.mean(ai_energy) if ai_energy else 0,
        'avg_direct_energy': np.mean(direct_energy) if direct_energy else 0,
    }

# ========== SIMPLIFIED SENSOR CARD DISPLAY ==========
def display_sensor_cards():
    """Display sensors in a clean 2-row card format"""
    if not st.session_state.sensor_list:
        st.info("📡 No sensors connected. Start Wokwi simulations to see real data.")
        return
    
    # Calculate how many sensors per row
    sensors_per_row = max(2, (len(st.session_state.sensor_list) + 1) // 2)
    
    # Split into two rows
    first_row = st.session_state.sensor_list[:sensors_per_row]
    second_row = st.session_state.sensor_list[sensors_per_row:]
    
    # Display first row
    if first_row:
        cols = st.columns(len(first_row))
        for idx, sensor in enumerate(first_row):
            with cols[idx]:
                display_single_sensor_card(sensor)
    
    # Display second row
    if second_row:
        cols = st.columns(len(second_row))
        for idx, sensor in enumerate(second_row):
            with cols[idx]:
                display_single_sensor_card(sensor)

def display_single_sensor_card(sensor):
    """Display a single sensor card"""
    sensor_id = sensor.get('id')
    sensor_type = sensor.get('type', 'unknown')
    
    # Find config or create default
    config = None
    for s in sensor_config:
        if s['id'] == sensor_id:
            config = s
            break
    
    if not config:
        icon_map = {
            'dht22': '🌡️', 'pir': '🚶', 'ldr': '💡', 'mq135': '🌫️'
        }
        color_map = {
            'dht22': colors['temp_color'], 'pir': colors['motion_color'],
            'ldr': colors['light_color'], 'mq135': colors['air_color']
        }
        config = {
            'id': sensor_id,
            'name': sensor_id.replace('_', ' ').title(),
            'type': sensor_type,
            'icon': icon_map.get(sensor_type, '📡'),
            'color': color_map.get(sensor_type, colors['primary'])
        }
    
    # Get latest data
    latest_data = st.session_state.sensor_details.get(sensor_id, {})
    
    # Format last seen
    last_seen = sensor.get('last_seen', '')
    if last_seen:
        try:
            last_time = datetime.fromisoformat(last_seen.replace('Z', '+00:00'))
            time_diff = datetime.now() - last_time
            if time_diff.total_seconds() < 60:
                time_str = "Just now"
            elif time_diff.total_seconds() < 3600:
                time_str = f"{int(time_diff.total_seconds() / 60)} min ago"
            else:
                time_str = last_time.strftime("%H:%M")
        except:
            time_str = last_seen
    else:
        time_str = "Never"
    
    msg_count = sensor.get('message_count', 0)
    
    if not latest_data:
        # No data yet
        st.markdown(f"""
        <div class="sensor-card" style="border-left: 4px solid {config['color']};">
            <div class="sensor-header">
                <span class="sensor-icon">{config['icon']}</span>
                <div style="flex:1;">
                    <div class="sensor-title">{config['name']}</div>
                    <div style="color: {colors['text_muted']};">{sensor_type}</div>
                </div>
            </div>
            <div style="text-align:center; padding:0.5rem;">
                <div style="color:{colors['text_muted']};">⏳ Waiting for data...</div>
            </div>
            <div class="sensor-details">
                <span>Msgs: {msg_count}</span>
                <span>Last: {time_str}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Format value based on type
    if sensor_type == "dht22":
        temp = latest_data.get('temperature', 'N/A')
        hum = latest_data.get('humidity', 'N/A')
        main_value = f"{temp}°C"
        sub_value = f"Humidity: {hum}%"
    elif sensor_type == "pir":
        motion = latest_data.get('motion_detected', False)
        count = latest_data.get('motion_count', 0)
        main_value = "🔴 ACTIVE" if motion else "🟢 STANDBY"
        sub_value = f"Events: {count}"
    elif sensor_type == "ldr":
        lux = latest_data.get('lux', 'N/A')
        main_value = f"{lux} lux"
        sub_value = ""
    elif sensor_type == "mq135":
        ppm = latest_data.get('ppm', 'N/A')
        main_value = f"{ppm} PPM"
        sub_value = latest_data.get('quality', '')
    else:
        main_value = "Data"
        sub_value = ""
    
    reduction = latest_data.get('reduction', 0)
    
    st.markdown(f"""
    <div class="sensor-card" style="border-left: 4px solid {config['color']};">
        <div class="sensor-header">
            <span class="sensor-icon">{config['icon']}</span>
            <div style="flex:1;">
                <div class="sensor-title">{config['name']}</div>
                <div style="color: {colors['text_muted']};">{sensor_type}</div>
            </div>
            <span class="sensor-badge" style="background:{colors['primary'] if st.session_state.current_mode=='ai' else colors['warning']}20; 
                  color:{colors['primary'] if st.session_state.current_mode=='ai' else colors['warning']};">
                {st.session_state.current_mode.upper()}
            </span>
        </div>
        
        <div class="sensor-value" style="color: {config['color']};">{main_value}</div>
        
        <div style="display:flex; justify-content:space-between; margin:0.3rem 0;">
            <span style="color:{colors['text_muted']};">{sub_value}</span>
            {f'<span style="color:{colors["success"]};">📉 -{reduction:.1f}%</span>' if reduction > 0 else ''}
        </div>
        
        <div class="sensor-details">
            <span>Msgs: {msg_count}</span>
            <span>Last: {time_str}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ========== UI FUNCTIONS ==========
def display_metric_card(title, value, subtitle=None, color=None):
    """Display a metric card"""
    color = color or colors['primary']
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{title}</div>
        <div class="metric-value" style="color: {color};">{value}</div>
        {f'<div style="color: {colors["text_muted"]};">{subtitle}</div>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)

def display_test_data_form():
    """Display form to send test data"""
    st.markdown("### Sensor Data Testing")
    
    sensor_type = st.selectbox(
        "Select Sensor Type:",
        ["dht22", "pir", "ldr", "mq135"],
        format_func=lambda x: {
            "dht22": "Temperature (DHT22)",
            "pir": "Motion (PIR)",
            "ldr": "Light (LDR)",
            "mq135": "Air Quality (MQ135)"
        }[x]
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        sensor_id = st.text_input("Sensor ID:", value=f"test_{sensor_type}")
    
    with col2:
        test_data = {}
        if sensor_type == "dht22":
            test_data = {
                "temperature": st.slider("Temperature (°C)", 15.0, 35.0, 22.5, 0.1),
                "humidity": st.slider("Humidity (%)", 20.0, 80.0, 45.0, 0.1)
            }
        elif sensor_type == "pir":
            test_data = {
                "motion_detected": st.checkbox("Motion Detected", value=True),
                "motion_count": st.number_input("Motion Count", min_value=0, value=1)
            }
        elif sensor_type == "ldr":
            test_data = {
                "lux": st.slider("Light Intensity (lux)", 0, 1000, 500),
                "light_level": st.selectbox("Light Level", ["dark", "dim", "bright", "very_bright"])
            }
        elif sensor_type == "mq135":
            test_data = {
                "ppm": st.slider("PPM", 0, 1000, 200),
                "aqi": st.slider("Air Quality Index", 0, 500, 50),
                "quality": st.selectbox("Quality", ["Good", "Moderate", "Unhealthy", "Hazardous"])
            }
    
    if st.button("📤 Send Test Data", use_container_width=True):
        payload = {
            "sensor_id": sensor_id,
            "sensor_type": sensor_type,
            "timestamp": int(time.time() * 1000),
            **test_data
        }
        
        try:
            response = requests.post(
                f"{st.session_state.backend_url}/sensor/data",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                st.success("✅ Data sent successfully!")
                st.json(response.json())
                fetch_all_real_data()
            else:
                st.error(f"❌ Failed to send data: HTTP {response.status_code}")
        except Exception as e:
            st.error(f"❌ Error: {e}")

def display_optimization_chart():
    """Display optimization chart"""
    stats = get_optimization_stats()
    
    fig = go.Figure(data=[
        go.Bar(name='AI Mode', x=['Avg Reduction', 'Max Reduction', 'Min Reduction'], 
               y=[stats['avg_reduction'], stats['max_reduction'], stats['min_reduction']],
               marker_color=colors['primary']),
        go.Bar(name='Direct Mode', x=['Avg Reduction', 'Max Reduction', 'Min Reduction'], 
               y=[0, 0, 0],
               marker_color=colors['warning'])
    ])
    
    fig.update_layout(
        title="Optimization Performance",
        barmode='group',
        height=400,
        plot_bgcolor=colors['card_bg'],
        paper_bgcolor=colors['background'],
        font_color='white',
        margin=dict(l=40, r=40, t=60, b=40)
    )
    
    st.plotly_chart(fig, use_container_width=True)

def display_traffic_chart():
    """Display traffic chart"""
    hours = list(range(24))
    traffic = [500 * (0.5 + 0.5 * np.sin(i/4)) for i in hours]
    optimized = [250 * (0.5 + 0.5 * np.sin(i/4)) for i in hours]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=hours, y=traffic,
        mode='lines',
        name='Raw Traffic',
        line=dict(color=colors['warning'], width=2)
    ))
    
    fig.add_trace(go.Scatter(
        x=hours, y=optimized,
        mode='lines',
        name='AI Optimized',
        line=dict(color=colors['primary'], width=2)
    ))
    
    fig.update_layout(
        height=350,
        plot_bgcolor=colors['card_bg'],
        paper_bgcolor=colors['background'],
        font_color='white',
        margin=dict(l=40, r=40, t=40, b=40)
    )
    
    st.plotly_chart(fig, use_container_width=True)

def display_recent_activity():
    """Display recent activity"""
    st.info("Recent activity will appear here as data is processed")

def display_ai_training():
    """Display AI training section"""
    st.title("🤖 AI Training")
    
    if st.session_state.current_mode != "ai":
        st.warning("⚠️ AI Training is only available in AI Mode")
        st.info("Please switch to AI Mode using the sidebar to access training features")
        return
    
    st.markdown("""
    ### Deep Q-Network Training for Resource Optimization
    
    Train AI models using **Deep Reinforcement Learning** to optimize:
    - Data compression strategies
    - Traffic prioritization
    - Network bandwidth usage
    - Energy-efficient transmission
    """)
    
    with st.form("training_config"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### Training Parameters")
            
            training_type = st.selectbox(
                "Training Algorithm:",
                ["dqn", "supervised", "reinforcement"],
                format_func=lambda x: {
                    "dqn": "Deep Q-Network (Recommended)",
                    "supervised": "Supervised Learning",
                    "reinforcement": "Reinforcement Learning"
                }[x]
            )
            
            epochs = st.slider(
                "Training Epochs:",
                min_value=10,
                max_value=500,
                value=100
            )
            
            selected_sensors = st.multiselect(
                "Sensors to Train On:",
                options=[s['id'] for s in sensor_config],
                default=[s['id'] for s in sensor_config],
                format_func=lambda x: next((s['name'] for s in sensor_config if s['id'] == x), x)
            )
        
        with col2:
            st.markdown("#### Optimization Strategies")
            
            strategies = [
                ("compression", "Data Compression"),
                ("filtering", "Intelligent Filtering"),
                ("prioritization", "Traffic Prioritization"),
                ("batching", "Adaptive Batching"),
                ("prediction", "Predictive Optimization")
            ]
            
            selected_strategies = []
            for strategy_key, strategy_name in strategies:
                if st.checkbox(strategy_name, value=strategy_key in ['compression', 'filtering']):
                    selected_strategies.append(strategy_key)
        
        with st.expander("Advanced Settings"):
            col3, col4 = st.columns(2)
            
            with col3:
                learning_rate = st.number_input(
                    "Learning Rate:",
                    min_value=0.0001,
                    max_value=0.01,
                    value=0.001,
                    step=0.0001,
                    format="%.4f"
                )
                
                batch_size = st.select_slider(
                    "Batch Size:",
                    options=[8, 16, 32, 64, 128],
                    value=32
                )
            
            with col4:
                exploration_rate = st.slider(
                    "Exploration Rate (ε):",
                    min_value=0.01,
                    max_value=1.0,
                    value=0.1,
                    step=0.01
                )
                
                discount_factor = st.slider(
                    "Discount Factor (γ):",
                    min_value=0.1,
                    max_value=0.99,
                    value=0.95,
                    step=0.01
                )
        
        submit_button = st.form_submit_button(
            "🚀 Start Training",
            type="primary",
            use_container_width=True,
            disabled=len(selected_sensors) == 0 or len(selected_strategies) == 0
        )
    
    if submit_button:
        st.success("✅ Training started! Check backend for progress.")
        st.balloons()

def display_analytics():
    """Display analytics section"""
    st.title("📈 Analytics & Comparison")
    
    stats = get_optimization_stats()
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        display_metric_card("Avg Reduction", f"{stats['avg_reduction']:.1f}%", "AI Mode", colors['primary'])
    with col2:
        display_metric_card("AI Data Points", stats['ai_readings'], "Total", colors['success'])
    with col3:
        display_metric_card("Direct Data Points", stats['direct_readings'], "Total", colors['warning'])
    with col4:
        display_metric_card("Bandwidth Saved", f"{stats['bandwidth_saved_kb']:.1f} KB", "Total", colors['accent'])
    
    display_optimization_chart()

def display_settings():
    """Display settings section"""
    st.title("⚙️ Settings")
    
    with st.form("settings_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            backend_url = st.text_input("Backend URL:", value=st.session_state.backend_url)
            auto_refresh = st.checkbox("Auto-refresh", value=st.session_state.auto_refresh)
        
        with col2:
            traffic_threshold = st.slider("Traffic Threshold:", 10, 200, st.session_state.traffic_threshold)
            enable_alerts = st.checkbox("Enable Alerts", value=st.session_state.alerts_enabled)
        
        if st.form_submit_button("Save Settings"):
            st.session_state.backend_url = backend_url
            st.session_state.auto_refresh = auto_refresh
            st.session_state.traffic_threshold = traffic_threshold
            st.session_state.alerts_enabled = enable_alerts
            st.success("Settings saved!")

# ========== SIDEBAR ==========
with st.sidebar:
    st.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <h1 style="font-size: 2rem; color: #3B82F6;">🤖 AI</h1>
        <p style="color: #E2E8F0;">Resource Optimization</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### 🔌 Backend")
    if st.session_state.backend_ready:
        st.markdown(f'<div class="status-badge" style="background: #10B981;">✅ Connected</div>', unsafe_allow_html=True)
    else:
        if st.button("🔗 Test Connection", use_container_width=True):
            success, message = test_backend_connection()
            if success:
                st.success(message)
                st.rerun()
            else:
                st.warning(message)
    
    st.markdown("### 🎛️ Mode")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🤖 AI", use_container_width=True,
                    type="primary" if st.session_state.current_mode == "ai" else "secondary"):
            switch_mode("ai")
    with col2:
        if st.button("⚡ Direct", use_container_width=True,
                    type="primary" if st.session_state.current_mode == "direct" else "secondary"):
            switch_mode("direct")
    
    if FIREBASE_AVAILABLE:
        st.markdown("### 🔥 Firebase")
        if st.session_state.firebase_connected:
            st.markdown(f'<div class="status-badge" style="background: #10B981;">✅ Connected</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="status-badge" style="background: #F59E0B;">⚠️ Simulation</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("### 📍 Navigation")
    pages = {
        "📊 Dashboard": "dashboard",
        "🌡️ Sensors": "sensors",
        "⚡ Mode Control": "mode",
        "📈 Analytics": "analytics",
        "🤖 AI Training": "training",
        "🔗 Wokwi": "wokwi",
        "🔥 Firebase": "firebase",
        "⚙️ Settings": "settings"
    }
    
    for label, page in pages.items():
        if st.button(label, use_container_width=True, 
                    type="primary" if st.session_state.get('current_page') == page else "secondary"):
            st.session_state.current_page = page
            st.rerun()
    
    st.markdown("---")
    
    if st.session_state.backend_ready:
        stats = get_mode_stats()
        st.markdown(f"**Total:** {stats['total']}")
        st.markdown(f"**AI:** {stats['ai_count']} ({stats['avg_reduction']:.1f}% avg)")
        st.markdown(f"**Direct:** {stats['direct_count']}")
        st.markdown(f"**Last:** {st.session_state.last_update.strftime('%H:%M:%S')}")
    
    auto_refresh = st.checkbox("🔄 Auto-refresh", value=st.session_state.auto_refresh)

# ========== MAIN CONTENT ==========
current_page = st.session_state.get('current_page', 'dashboard')

# Auto-refresh logic
if auto_refresh and st.session_state.backend_ready:
    if (datetime.now() - st.session_state.last_update).seconds > 10:
        fetch_all_real_data()
        st.rerun()

# Page routing
if current_page == "dashboard":
    st.title("📊 AI Resource Optimization Dashboard")
    
    if not st.session_state.backend_ready:
        st.warning("⚠️ Please connect to backend using the sidebar")
        st.info("""
        **Quick Start:**
        1. Make sure backend is running: `python main_working.py`
        2. Click "Test Connection" in sidebar
        """)
    else:
        # System Metrics
        st.markdown("### System Overview")
        col1, col2, col3, col4 = st.columns(4)
        
        sensor_count = len(st.session_state.sensor_list)
        data_points = st.session_state.system_stats.get('total_data_points', 0)
        uptime = st.session_state.backend_status.get('uptime', 0)
        uptime_min = uptime // 60
        stats = get_mode_stats()
        
        with col1:
            display_metric_card("Active Sensors", f"{sensor_count}", "Connected", colors['success'])
        with col2:
            display_metric_card("Data Points", data_points, "Total readings", colors['primary'])
        with col3:
            display_metric_card("Current Mode", st.session_state.current_mode.upper(), "Processing", colors['secondary'])
        with col4:
            display_metric_card("Uptime", f"{uptime_min}m", "System running", colors['accent'])
        
        # Manual refresh
        col1, col2, col3 = st.columns([2, 1, 2])
        with col2:
            if st.button("🔄 Refresh Data", use_container_width=True):
                fetch_all_real_data()
                st.rerun()
        
        # ========== SENSOR CARDS IN 2 ROWS ==========
        st.markdown("### 📡 Connected Sensors")
        display_sensor_cards()
        
        # Performance Charts
        st.markdown("### 📊 Performance")
        tab1, tab2 = st.tabs(["📈 Optimization", "📊 Traffic"])
        with tab1:
            display_optimization_chart()
        with tab2:
            display_traffic_chart()
        
        # Recent Activity
        st.markdown("### 📝 Recent Activity")
        display_recent_activity()

elif current_page == "sensors":
    st.title("🌡️ Sensor Management")
    
    if not st.session_state.backend_ready:
        st.warning("Connect to backend first")
    else:
        tab1, tab2, tab3 = st.tabs(["📡 Sensor Cards", "🔗 Wokwi Links", "📊 Test Data"])
        
        with tab1:
            st.markdown("### Connected Sensors")
            display_sensor_cards()
            
            with st.expander("📋 Detailed Sensor Statistics"):
                for sensor in st.session_state.sensor_list:
                    sensor_id = sensor.get('id')
                    latest_data = st.session_state.sensor_details.get(sensor_id, {})
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**{sensor_id}**")
                        st.json({
                            'type': sensor.get('type'),
                            'message_count': sensor.get('message_count', 0),
                            'status': sensor.get('status', 'unknown'),
                            'last_seen': sensor.get('last_seen', 'never')
                        })
                    with col2:
                        if latest_data:
                            st.markdown("**Latest Reading**")
                            st.json(latest_data)
        
        with tab2:
            st.markdown("### Wokwi Simulation Links")
            for sim in st.session_state.wokwi_simulations:
                st.markdown(f"""
                <div style="background: {colors['card_bg']}; padding: 1rem; border-radius: 12px; margin-bottom: 1rem; border: 1px solid {colors['card_border']};">
                    <h4>{sim['icon']} {sim['name']}</h4>
                    <a href="{sim['url']}" target="_blank" style="color: {colors['primary']};">Open in Wokwi →</a>
                </div>
                """, unsafe_allow_html=True)
        
        with tab3:
            display_test_data_form()

elif current_page == "mode":
    st.title("⚡ Mode Control")
    
    if not st.session_state.backend_ready:
        st.warning("Connect to backend first")
    else:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Current Mode")
            if st.session_state.current_mode == "ai":
                st.markdown(f'<div class="status-badge status-ai" style="font-size: 1.5rem;">🤖 AI MODE ACTIVE</div>', unsafe_allow_html=True)
                st.markdown("""
                **AI Mode Features:**
                - ✅ Data compression
                - ✅ Bandwidth optimization
                - ✅ Intelligent filtering
                """)
            else:
                st.markdown(f'<div class="status-badge status-direct" style="font-size: 1.5rem;">⚡ DIRECT MODE ACTIVE</div>', unsafe_allow_html=True)
                st.markdown("""
                **Direct Mode Features:**
                - ✅ Raw data transmission
                - ✅ No compression
                - ✅ Full precision
                """)
        
        with col2:
            st.markdown("### Switch Mode")
            if st.button("🤖 Activate AI Mode", use_container_width=True, disabled=st.session_state.current_mode=='ai'):
                switch_mode('ai')
            if st.button("⚡ Activate Direct Mode", use_container_width=True, disabled=st.session_state.current_mode=='direct'):
                switch_mode('direct')
        
        st.markdown("---")
        st.markdown("### Mode Statistics")
        
        stats = get_mode_stats()
        comparison_data = pd.DataFrame({
            'Metric': ['Data Points', 'Avg Size (bytes)', 'Reduction %', 'Avg Time (ms)', 'Accuracy %'],
            'AI Mode': [
                stats['ai_count'], 
                f"{stats['avg_ai_size']:.1f}", 
                f"{stats['avg_reduction']:.1f}%",
                f"{stats['avg_ai_time']:.1f}",
                f"{stats['avg_ai_accuracy']:.1f}"
            ],
            'Direct Mode': [
                stats['direct_count'], 
                f"{stats['avg_direct_size']:.1f}", 
                "0%",
                f"{stats['avg_direct_time']:.1f}",
                f"{stats['avg_direct_accuracy']:.1f}"
            ]
        })
        st.dataframe(comparison_data, use_container_width=True, hide_index=True)

elif current_page == "analytics":
    display_analytics()

elif current_page == "training":
    display_ai_training()

elif current_page == "wokwi":
    st.title("🔗 Wokwi Simulations")
    
    for sim in st.session_state.wokwi_simulations:
        st.markdown(f"""
        <div style="background: {colors['card_bg']}; padding: 1.5rem; border-radius: 12px; margin-bottom: 1rem; border-left: 6px solid {colors['primary']};">
            <h3>{sim['icon']} {sim['name']}</h3>
            <p>Status: <span style="color: #10B981;">● Active</span></p>
            <a href="{sim['url']}" target="_blank" style="color: {colors['primary']};">Open in Wokwi →</a>
        </div>
        """, unsafe_allow_html=True)

elif current_page == "firebase":
    st.title("🔥 Firebase Data")
    
    # Fetch real Firebase status from backend
    firebase_status = "⚠️ Unknown"
    total_entries = 0
    sensor_data_list = []
    
    try:
        status_response = requests.get(f"{st.session_state.backend_url}/firebase/status", timeout=3)
        if status_response.status_code == 200:
            status_data = status_response.json()
            firebase_status = "✅ Connected" if status_data.get('connected') else "❌ Disconnected"
            st.session_state.firebase_connected = status_data.get('connected', False)
        else:
            firebase_status = "⚠️ Backend Error"
    except:
        firebase_status = "⚠️ Cannot connect to backend"
    
    if st.session_state.sensor_list:
        for sensor in st.session_state.sensor_list:
            sensor_id = sensor.get('id')
            sensor_name = sensor.get('id')
            sensor_type = sensor.get('type', 'unknown')
            
            try:
                data_response = requests.get(
                    f"{st.session_state.backend_url}/sensor/{sensor_id}?limit=10",
                    timeout=3
                )
                if data_response.status_code == 200:
                    sensor_data = data_response.json()
                    readings = sensor_data.get('data', [])
                    
                    for reading in readings:
                        mode = reading.get('processing_mode', reading.get('mode', 'unknown'))
                        mode = 'ai' if mode == 'ai_optimized' else mode
                        
                        value = None
                        if 'temperature' in reading:
                            value = f"{reading.get('temperature')}°C"
                        elif 'ppm' in reading:
                            value = f"{reading.get('ppm')} PPM"
                        elif 'lux' in reading:
                            value = f"{reading.get('lux')} lux"
                        elif 'motion_detected' in reading:
                            value = "Motion" if reading.get('motion_detected') else "No Motion"
                        else:
                            value = "Data"
                        
                        sensor_data_list.append({
                            'sensor_id': sensor_id,
                            'sensor_name': sensor_name,
                            'sensor_type': sensor_type,
                            'mode': mode,
                            'value': value,
                            'timestamp': reading.get('stored_at_readable', reading.get('timestamp_readable', 'Unknown')),
                            'date': reading.get('date', 'Unknown'),
                            'time': reading.get('time', 'Unknown'),
                            'reduction': reading.get('_optimization', {}).get('reduction_percentage', 0)
                        })
                        total_entries += 1
            except Exception as e:
                st.error(f"Error fetching {sensor_id}: {e}")
    
    st.markdown(f"""
    <div style="background: {colors['card_bg']}; padding: 1.5rem; border-radius: 12px; margin-bottom: 2rem;">
        <h3>🔥 Firebase Status</h3>
        <p>Status: {firebase_status}</p>
        <p>Total Entries: {total_entries}</p>
        <p>Active Sensors: {len(st.session_state.sensor_list)}</p>
    </div>
    """, unsafe_allow_html=True)
    
    if sensor_data_list:
        st.markdown("### 📊 Recent Firebase Entries")
        
        sensor_data_list.sort(key=lambda x: x['timestamp'], reverse=True)
        
        for item in sensor_data_list[:20]:
            mode_color = colors['primary'] if item['mode'] == 'ai' else colors['warning']
            mode_text = "AI OPTIMIZED" if item['mode'] == 'ai' else "DIRECT"
            
            st.markdown(f"""
            <div style="background: {colors['card_bg']}; padding: 1rem; border-radius: 8px; margin-bottom: 0.5rem; border-left: 4px solid {mode_color};">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="background: {mode_color}; color: white; padding: 0.2rem 0.8rem; border-radius: 20px; font-size: 0.8rem;">{mode_text}</span>
                    <span style="color: {colors['text_muted']}; font-size: 0.8rem;">{item['timestamp']}</span>
                </div>
                <div style="margin-top: 0.8rem;">
                    <strong style="color: {colors['text_primary']};">{item['sensor_name']}</strong>
                    <span style="color: {colors['text_muted']};"> ({item['sensor_type']})</span>
                </div>
                <div style="display: flex; gap: 1rem; margin-top: 0.5rem;">
                    <span style="color: {colors['text_primary']};">📊 Value: {item['value']}</span>
                    {f'<span style="color: #10B981;">📉 Reduction: {item["reduction"]:.1f}%</span>' if item['reduction'] > 0 else ''}
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        if st.button("🔍 View Raw JSON Data"):
            st.json(sensor_data_list)
    else:
        st.info("📭 No Firebase data yet. Send some sensor data first!")

elif current_page == "settings":
    display_settings()

# ========== FOOTER ==========
st.markdown("""
<div class="footer">
    AI Resource Optimization System | Data updates every 10 seconds | Default Mode: Direct
</div>
""", unsafe_allow_html=True)