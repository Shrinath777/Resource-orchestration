# test_firebase_direct.py
import asyncio
import os
from firebase_manager import firebase_manager
from datetime import datetime

async def test_firebase():
    print("=" * 60)
    print("🔍 TESTING FIREBASE DIRECT CONNECTION")
    print("=" * 60)
    
    # Check if firebase_manager.py exists
    if os.path.exists("firebase_manager.py"):
        print("✅ firebase_manager.py found")
    else:
        print("❌ firebase_manager.py NOT found")
        return False
    
    # Check if credentials exist
    cred_path = "firebase_config/serviceAccountKey.json"
    if os.path.exists(cred_path):
        print(f"✅ Credentials found at: {cred_path}")
    else:
        print(f"❌ Credentials NOT found at: {cred_path}")
        print("   Please place your serviceAccountKey.json in firebase_config folder")
        return False
    
    # Initialize Firebase
    print("\n🔄 Initializing Firebase...")
    connected = await firebase_manager.initialize()
    
    if connected:
        print("✅✅✅ Firebase CONNECTED successfully!")
        print(f"   Project ID: {firebase_manager.project_id}")
        
        # Test data
        test_data = {
            "sensor_id": "test_sensor",
            "sensor_type": "test",
            "value": 123,
            "message": "Direct connection test",
            "timestamp": int(datetime.now().timestamp() * 1000)
        }
        
        print("\n📤 Sending test data to Firebase...")
        
        # Method 1: Standard storage
        key1 = await firebase_manager.store_sensor_data(test_data, mode="test")
        if key1:
            print(f"✅ Method 1 success - Key: {key1}")
        else:
            print("❌ Method 1 failed")
        
        # Method 2: Table format
        key2 = await firebase_manager.store_sensor_data_table_format(test_data, mode="test")
        if key2:
            print(f"✅ Method 2 success - Key: {key2}")
        else:
            print("❌ Method 2 failed")
        
        # Verify by reading back
        print("\n📥 Reading back test data...")
        data = await firebase_manager.get_sensor_data("test_sensor", limit=5)
        print(f"   Retrieved {len(data)} records")
        
        if data:
            print("✅ Firebase is WORKING!")
            print("\n🌐 Check your Firebase Console:")
            print("   https://console.firebase.google.com/")
            print("   Look for data in your Realtime Database")
            return True
        else:
            print("❌ No data retrieved - check Firebase rules")
            return False
    else:
        print("❌❌❌ Firebase NOT connected")
        print("\nTROUBLESHOOTING:")
        print("1. Check your serviceAccountKey.json is valid")
        print("2. Make sure the project ID matches")
        print("3. Check Firebase console for correct project")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_firebase())
    print("\n" + "=" * 60)
    print(f"Test {'PASSED ✅' if result else 'FAILED ❌'}")
    print("=" * 60)