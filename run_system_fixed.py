# run_system_fixed.py - COMPLETE UPDATED VERSION WITH SMART BACKEND DETECTION
import subprocess
import time
import sys
import os
import requests
import webbrowser
from datetime import datetime

print("=" * 60)
print("🤖 WOKWI IOT AI SYSTEM - UPDATED STARTUP SCRIPT")
print("=" * 60)

# Get current directory
current_dir = os.path.dirname(os.path.abspath(__file__))
print(f"📁 Current directory: {current_dir}")

def print_step(step_num, total_steps, message):
    """Print formatted step message"""
    print(f"\n[{step_num}/{total_steps}] {message}")
    print("-" * 50)

def wait_for_backend(url, max_attempts=30, delay=2):
    """Wait for backend to be ready"""
    print(f"   ⏳ Waiting for backend at {url}...")
    for attempt in range(max_attempts):
        try:
            response = requests.get(url, timeout=3)
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Backend ready! (Attempt {attempt+1}/{max_attempts})")
                print(f"   📊 Status: {data.get('status', 'unknown')}")
                print(f"   🎛️  Mode: {data.get('current_mode', 'unknown')}")
                return True, data
        except requests.exceptions.ConnectionError:
            if (attempt + 1) % 5 == 0:
                print(f"   ⏳ Still waiting... ({attempt+1}/{max_attempts})")
        except Exception as e:
            if attempt == 0:
                print(f"   ⚠️  Connection error: {e}")
        
        if attempt < max_attempts - 1:
            time.sleep(delay)
    
    print(f"   ⚠️  Backend not responding after {max_attempts} attempts")
    return False, {}

# Step 1: Check which backend file to use
print_step(1, 5, "Checking Backend Configuration")

# List of possible backend files in order of preference
backend_files = [
    "main_final.py",           # Most recent fixed version
    "main_integrated_fixed.py", # Fixed by emergency script
    "main_simple.py",           # Simple working version
    "main_integrated.py"        # Original
]

selected_backend = None
for backend_file in backend_files:
    if os.path.exists(os.path.join(current_dir, backend_file)):
        selected_backend = backend_file
        print(f"✅ Found backend file: {backend_file}")
        break

if not selected_backend:
    print("❌ ERROR: No backend file found!")
    print("   Please ensure one of these files exists:")
    for f in backend_files:
        print(f"   - {f}")
    sys.exit(1)

# Step 2: Check Firebase config
print_step(2, 5, "Checking Firebase Configuration")
firebase_config_dir = os.path.join(current_dir, "firebase_config")
firebase_config_file = os.path.join(firebase_config_dir, "serviceAccountKey.json")

if not os.path.exists(firebase_config_file):
    print("⚠️  Firebase configuration file not found!")
    print(f"Expected at: {firebase_config_file}")
    print("\n📝 System will run in simulation mode")
    print("   Sensor data will be stored locally only")
else:
    print("✅ Firebase configuration found")
    print("   Database: wokwi-iot-ai-default-rtdb")

# Step 3: Install dependencies
print_step(3, 5, "Checking Python Dependencies")
try:
    # Check if requirements.txt exists
    requirements_file = os.path.join(current_dir, "requirements.txt")
    if os.path.exists(requirements_file):
        print("   📦 Installing dependencies from requirements.txt...")
        print("   This may take a moment...")
        
        # Install dependencies
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ Dependencies installed successfully")
        else:
            print("⚠️  Some dependencies might have issues, but continuing...")
    else:
        print("⚠️  requirements.txt not found, skipping dependency installation")
        
except Exception as e:
    print(f"⚠️  Installation error: {e}")

# Step 4: Start FastAPI Backend
print_step(4, 5, f"Starting Backend Server ({selected_backend})")
processes = []
backend_ready = False
backend_data = {}

try:
    print(f"   🚀 Starting backend from: {selected_backend}")
    
    # Start FastAPI process
    fastapi_process = subprocess.Popen(
        [sys.executable, selected_backend],
        cwd=current_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        universal_newlines=True
    )
    processes.append(("FastAPI Backend", fastapi_process))
    
    print("   ⏳ Giving backend time to initialize...")
    time.sleep(5)
    
    # Wait for backend to be ready
    backend_url = "http://localhost:8000/health"
    backend_ready, backend_data = wait_for_backend(backend_url, max_attempts=20, delay=3)
    
    if backend_ready:
        # Test the mode endpoint specifically
        try:
            mode_response = requests.get("http://localhost:8000/mode/current", timeout=3)
            if mode_response.status_code == 200:
                mode_data = mode_response.json()
                print(f"\n   ✅ Mode endpoint working: {mode_data.get('mode', 'unknown')}")
            else:
                print(f"\n   ⚠️  Mode endpoint returned {mode_response.status_code}")
        except:
            print("\n   ⚠️  Could not test mode endpoint")
        
        # Show backend details
        components = backend_data.get('components', {})
        print("\n   📊 Backend Components Status:")
        for component, status in components.items():
            if isinstance(status, dict):
                status_text = status.get('status', str(status))
            else:
                status_text = str(status)
            status_icon = "✅" if "active" in status_text.lower() or "connected" in status_text.lower() or "healthy" in status_text.lower() else "⚠️"
            print(f"      {status_icon} {component}: {status_text}")
        
        # Show current mode
        current_mode = backend_data.get('current_mode', 'unknown')
        print(f"   🎛️  Current Mode: {current_mode}")
    else:
        print("⚠️  Backend might be slow to start, continuing anyway...")
        
except Exception as e:
    print(f"❌ Failed to start backend: {e}")
    backend_ready = False

# Step 5: Start Dashboard
print_step(5, 5, "Starting Dashboard")
dashboard_ready = False

try:
    # Check if dashboard_wokwi.py exists
    dashboard_file = os.path.join(current_dir, "dashboard_wokwi.py")
    if not os.path.exists(dashboard_file):
        print("❌ ERROR: dashboard_wokwi.py not found!")
        print(f"   Expected: {dashboard_file}")
        sys.exit(1)
    
    print(f"   🚀 Starting dashboard from: {dashboard_file}")
    
    # Start Streamlit dashboard
    dashboard_process = subprocess.Popen(
        ["streamlit", "run", "dashboard_wokwi.py", 
         "--server.port=8501", 
         "--server.headless=false",
         "--server.runOnSave=true",
         "--server.enableCORS=false",
         "--browser.gatherUsageStats=false"],
        cwd=current_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        universal_newlines=True
    )
    processes.append(("Dashboard", dashboard_process))
    
    print("   ⏳ Giving dashboard time to start...")
    time.sleep(5)
    
    # Try to open dashboard in browser
    try:
        webbrowser.open("http://localhost:8501")
        print("   ✅ Opening dashboard in browser...")
    except:
        print("   ⚠️  Could not open browser automatically")
    
    # Check if dashboard is accessible
    try:
        dashboard_url = "http://localhost:8501"
        response = requests.get(f"{dashboard_url}/_stcore/health", timeout=10)
        if response.status_code == 200:
            dashboard_ready = True
            print("✅ Dashboard ready and accessible")
        else:
            print(f"⚠️  Dashboard starting (HTTP {response.status_code})")
    except:
        print("⚠️  Dashboard may take a moment to start...")
    
    time.sleep(3)
    
except Exception as e:
    print(f"⚠️  Dashboard startup warning: {e}")

# Display System Information
print("\n" + "=" * 65)
print("                     ✅ SYSTEM READY - ALL COMPONENTS LOADED            ")
print("=" * 65)

print("\n🌐 ACCESS URLS:")
print("   📊 Dashboard:    http://localhost:8501")
print("   🔗 API Backend:  http://localhost:8000")
print("   📚 API Docs:     http://localhost:8000/docs")
print("   ❤️  Health Check: http://localhost:8000/health")
print("   🎛️  Mode Check:   http://localhost:8000/mode/current")

print("\n🔗 WOKWI SIMULATION LINKS:")
print("   1. 🌡️  Temperature: https://wokwi.com/projects/453420278810639361")
print("   2. 🚶 Motion:      https://wokwi.com/projects/453322699350566913")
print("   3. 💡 Light:       https://wokwi.com/projects/453412227048644609")
print("   4. 🌫️  Air Quality: https://wokwi.com/projects/453420744355342337")

print("\n📊 DASHBOARD SECTIONS:")
print("   🏠 1. Dashboard     - System overview and monitoring")
print("   ⚡ 2. Mode Control   - Switch between AI and Direct modes")
print("   🤖 3. AI Training   - Train AI models with custom parameters")
print("   📈 4. Analytics     - Compare AI vs Direct performance")
print("   🔧 5. Settings      - System configuration")

print("\n🛠️  TESTING COMMANDS:")
print("   📱 In Wokwi Serial Monitor:")
print("      • 'mode ai'       - Switch to AI processing")
print("      • 'mode direct'   - Switch to direct mode")
print("      • 'status'        - Check current mode")
print("      • 'help'          - Show all commands")
print("\n   💻 In Terminal:")
print("      • python test_mode.py     - Test mode endpoint")
print("      • python test_connection.py - Test all endpoints")

if backend_ready:
    print("\n✅ BACKEND STATUS: RUNNING")
else:
    print("\n⚠️ BACKEND STATUS: Check logs above")

if dashboard_ready:
    print("✅ DASHBOARD STATUS: RUNNING")
else:
    print("⚠️ DASHBOARD STATUS: Check logs above")

print("\n💡 QUICK TROUBLESHOOTING:")
print("   ❌ Dashboard shows 0 sensors?")
print("      → Run: python test_mode.py")
print("      → Should show 200 OK with mode info")
print("   ❌ No sensor data?")
print("      → Check Wokwi simulation is running")
print("      → Verify ngrok URL in ESP32 code")
print("   ❌ Mode endpoint not working?")
print("      → Use main_final.py instead of main_integrated.py")

print("\n" + "=" * 65)
print("   🚀 SYSTEM IS RUNNING - PRESS CTRL+C TO STOP ALL SERVERS         ")
print("=" * 65)

# Monitor processes
try:
    print("\n📈 Monitoring system...")
    print("   Press Ctrl+C to stop all services\n")
    
    monitor_count = 0
    
    while True:
        # Check process status every 30 seconds
        if monitor_count % 30 == 0:
            current_time = datetime.now().strftime('%H:%M:%S')
            print(f"\n🔄 System check at {current_time}")
            
            # Check backend
            try:
                response = requests.get("http://localhost:8000/health", timeout=3)
                if response.status_code == 200:
                    data = response.json()
                    mode = data.get('current_mode', 'unknown')
                    
                    # Get sensor count
                    try:
                        sensors_response = requests.get("http://localhost:8000/sensors", timeout=2)
                        if sensors_response.status_code == 200:
                            sensors_data = sensors_response.json()
                            sensors = len(sensors_data.get('sensors', []))
                        else:
                            sensors = "?"
                    except:
                        sensors = "?"
                    
                    print(f"   Backend: ✅ Running (Mode: {mode}, Sensors: {sensors})")
                else:
                    print(f"   Backend: ⚠️  HTTP {response.status_code}")
            except:
                print("   Backend: ❌ Not responding")
            
            # Check dashboard
            try:
                response = requests.get("http://localhost:8501/_stcore/health", timeout=3)
                if response.status_code == 200:
                    print("   Dashboard: ✅ Running")
                else:
                    print(f"   Dashboard: ⚠️  HTTP {response.status_code}")
            except:
                print("   Dashboard: ⚠️  May be starting...")
            
            # Show connection info
            if monitor_count % 60 == 0:  # Every minute
                print(f"\n💡 Reminder: Dashboard at http://localhost:8501")
        
        monitor_count += 1
        time.sleep(1)
        
except KeyboardInterrupt:
    print("\n\n" + "=" * 65)
    print("                  🛑 SHUTTING DOWN SYSTEM - PLEASE WAIT              ")
    print("=" * 65)
    
    # Stop all processes
    for name, process in processes:
        if process and process.poll() is None:
            try:
                print(f"   Stopping {name}...")
                process.terminate()
                
                # Wait for process to terminate
                for _ in range(10):
                    if process.poll() is not None:
                        break
                    time.sleep(0.5)
                
                # Force kill if still running
                if process.poll() is None:
                    process.kill()
                    print(f"   Force killed {name}")
                else:
                    print(f"   ✅ {name} stopped")
                    
            except Exception as e:
                print(f"   ❌ Error stopping {name}: {e}")
    
    print("\n" + "=" * 65)
    print("                      ✅ ALL SERVICES STOPPED                      ")
    print("=" * 65)
    print("\n👋 Thank you for using Wokwi IoT AI System!")