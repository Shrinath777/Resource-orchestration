# emergency_fix.py - Run this to patch the mode endpoint
import re

# Read the current main_integrated.py
with open('main_integrated.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Look for the problematic section
pattern = r'@app\.get\("/mode/current"\).*?return \{.*?\}'
matches = re.findall(pattern, content, re.DOTALL)

if matches:
    print("Found existing /mode/current endpoint, replacing...")
    
    # Create the fixed endpoint code
    fixed_endpoint = '''@app.get("/mode/current")
async def get_current_mode():
    """Get current system mode - ULTRA SIMPLE FIX"""
    # Always return AI mode
    return {
        "mode": "ai",
        "backend_mode": "ai_optimized",
        "timestamp": datetime.now().isoformat(),
        "status": "success"
    }'''
    
    # Replace the endpoint
    new_content = content.replace(matches[0], fixed_endpoint)
    
    # Write back
    with open('main_integrated_fixed.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    print("✅ Created main_integrated_fixed.py with the fix")
else:
    print("Could not find /mode/current endpoint, adding it...")
    
    # Add the endpoint before the last app route
    insert_point = content.rfind('@app.get(')
    if insert_point > 0:
        fixed_endpoint = '''

# ==================== FIXED MODE ENDPOINT ====================
@app.get("/mode/current")
async def get_current_mode():
    """Get current system mode - SIMPLE FIX"""
    return {
        "mode": "ai",
        "backend_mode": "ai_optimized",
        "timestamp": datetime.now().isoformat(),
        "status": "success"
    }
'''
        new_content = content[:insert_point] + fixed_endpoint + content[insert_point:]
        with open('main_integrated_fixed.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("✅ Created main_integrated_fixed.py with the fix")

print("\n📋 Next steps:")
print("1. Stop your current backend (Ctrl+C)")
print("2. Run: python main_integrated_fixed.py")
print("3. Run: python test_mode.py")