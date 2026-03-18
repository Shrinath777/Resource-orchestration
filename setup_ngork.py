# setup_ngrok.py - Automatic ngrok setup
import subprocess
import time
import requests
import threading
import os
import sys

def start_ngrok():
    """Start ngrok and get public URL"""
    print("🚀 Starting ngrok...")
    
    try:
        # Start ngrok for port 8000
        ngrok_process = subprocess.Popen(
            ["ngrok", "http", "8000"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # Give ngrok time to start
        time.sleep(3)
        
        # Get ngrok status
        try:
            response = requests.get("http://localhost:4040/api/tunnels", timeout=5)
            if response.status_code == 200:
                tunnels = response.json()['tunnels']
                if tunnels:
                    ngrok_url = tunnels[0]['public_url']
                    print(f"\n✅ NGROK URL: {ngrok_url}")
                    print(f"   Forwarding to: http://localhost:8000")
                    
                    # Write URL to file for ESP32 code
                    with open("ngrok_url.txt", "w") as f:
                        f.write(ngrok_url)
                    
                    print(f"📝 Saved to: ngrok_url.txt")
                    print("\n📋 Copy this URL to ESP32 code:")
                    print(f"   const char* BACKEND_HOST = \"{ngrok_url.replace('https://', '')}\";")
                    print(f"   const int BACKEND_PORT = 80;")
                    
                    return ngrok_url
        except:
            print("⚠️  Could not get ngrok URL automatically")
            print("   Please get ngrok URL manually from: http://localhost:4040")
        
        # Keep ngrok running
        print("\n📡 ngrok is running...")
        return None
        
    except Exception as e:
        print(f"❌ Failed to start ngrok: {e}")
        return None

def monitor_ngrok():
    """Monitor ngrok connection"""
    try:
        while True:
            try:
                response = requests.get("http://localhost:4040/api/tunnels", timeout=3)
                if response.status_code == 200:
                    tunnels = response.json()['tunnels']
                    if tunnels:
                        print(f"\r🟢 ngrok active: {tunnels[0]['public_url'][:50]}...", end="")
                    else:
                        print(f"\r🔴 ngrok: No tunnels", end="")
                else:
                    print(f"\r🔴 ngrok: HTTP {response.status_code}", end="")
            except:
                print(f"\r🔴 ngrok: Not responding", end="")
            
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("\n🛑 Stopping ngrok monitor...")

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 NGROK SETUP FOR WOKWI IOT AI SYSTEM")
    print("=" * 60)
    
    # Check if ngrok is installed
    try:
        subprocess.run(["ngrok", "--version"], capture_output=True, check=True)
        print("✅ ngrok is installed")
    except:
        print("❌ ngrok is not installed!")
        print("📦 Install ngrok: https://ngrok.com/download")
        print("💡 Alternative: Use your public IP address")
        sys.exit(1)
    
    # Start ngrok
    ngrok_url = start_ngrok()
    
    # Start monitoring in background
    monitor_thread = threading.Thread(target=monitor_ngrok, daemon=True)
    monitor_thread.start()
    
    # Keep running
    try:
        print("\n" + "=" * 60)
        print("📡 ngrok is running. Keep this terminal open!")
        print("=" * 60)
        print("\n📋 ESP32 CODE UPDATES NEEDED:")
        print("1. In each ESP32 Wokwi project:")
        print("2. Change BACKEND_HOST to your ngrok URL (without https://)")
        print("3. Change BACKEND_PORT to 80")
        print("\nExample:")
        if ngrok_url:
            host_part = ngrok_url.replace('https://', '')
            print(f"   const char* BACKEND_HOST = \"{host_part}\";")
            print(f"   const int BACKEND_PORT = 80;")
        else:
            print("   const char* BACKEND_HOST = \"your-ngrok-url.ngrok.io\";")
            print(f"   const int BACKEND_PORT = 80;")
        
        print("\n🔄 System will automatically use this URL")
        print("   Press Ctrl+C to stop ngrok")
        print("=" * 60)
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping ngrok...")