# run_firebase_system.py
import subprocess
import time
import sys
import os
import requests
import webbrowser

print("=" * 60)
print("🔥 FIREBASE-ENABLED SYSTEM STARTUP")
print("=" * 60)

# First, test Firebase connection
print("\n🔍 Testing Firebase connection first...")
result = os.system(f"{sys.executable} test_firebase_direct.py")

if result != 0:
    print("\n⚠️ Firebase test failed. Do you want to continue anyway?")
    response = input("Continue? (y/n): ").lower()
    if response != 'y':
        print("Exiting...")
        sys.exit(1)

# Terminal 1: Start backend with Firebase
print("\n🚀 Starting Backend with Firebase...")
backend_process = subprocess.Popen(
    [sys.executable, "main_with_firebase.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# Wait for backend to start
print("⏳ Waiting for backend to initialize...")
time.sleep(5)

# Test backend
try:
    r = requests.get("http://localhost:8000/health")
    print(f"✅ Backend running - Health: {r.status_code}")
    
    # Check Firebase status
    r = requests.get("http://localhost:8000/firebase/status")
    if r.status_code == 200:
        data = r.json()
        if data.get('connected'):
            print("✅✅✅ Firebase CONNECTED!")
            print(f"   Project: {data.get('project_id')}")
        else:
            print("⚠️ Firebase NOT connected - check credentials")
            print(f"   Reason: {data.get('reason', 'unknown')}")
except Exception as e:
    print(f"❌ Backend not responding: {e}")
    print("   Check if main_with_firebase.py is running correctly")

# Terminal 2: Start dashboard
print("\n📊 Starting Dashboard...")
dashboard_process = subprocess.Popen(
    ["streamlit", "run", "dashboard_wokwi.py", "--server.port=8501"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

print("\n" + "=" * 60)
print("🌐 SYSTEM READY - ACCESS URLS:")
print("=" * 60)
print("   📊 Dashboard: http://localhost:8501")
print("   🔗 Backend:   http://localhost:8000")
print("   🔥 Firebase Status: http://localhost:8000/firebase/status")
print("   🩺 Health:    http://localhost:8000/health")
print("   🔍 Debug:     http://localhost:8000/debug/info")
print("=" * 60)
print("\n📡 WOKWI SIMULATIONS (use these URLs in ESP32 code):")
print("   const char* BACKEND_HOST = \"iot-system.loca.lt\";")
print("   const int BACKEND_PORT = 80;")
print("\n💡 Press Ctrl+C to stop all services")
print("=" * 60)

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\n\n🛑 Shutting down...")
    backend_process.terminate()
    dashboard_process.terminate()
    print("✅ All services stopped")