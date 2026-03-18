# test_mode.py - Test the mode endpoint
import requests

print("🔍 Testing /mode/current endpoint")
print("=" * 40)

try:
    response = requests.get("http://localhost:8000/mode/current", timeout=5)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 200:
        print("\n✅ FIXED! Dashboard should now work!")
    else:
        print("\n❌ Still broken - check your main_integrated.py")
        
except Exception as e:
    print(f"❌ Error: {e}")