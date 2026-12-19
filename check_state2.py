import os

# Check backend/domain files
prog_py = 'backend/app/tools/domains/programming.py'
if os.path.exists('backend/app/tools/domains/programming.py'):
    with open('backend/app/tools/domains/programming.py', 'r') as f:
        content = f.read()
    print(f"programming.py: {len(lines)} lines")
    lines = content.split('\n')
    print(f"  Line 26: {lines[25][:80] if len(lines) > 25 else 'N/A'}")
    # Check if it has our content
    has_content = 'Academic Content Architecture' in content
    print(f"Has academic content architecture: {has_content}")
else:
    print("programming.py does not exist")

# Check frontend
frontend_dir = 'frontend/src/app/learn/[domain]/workspace/'
if os.path.exists(frontend_dir):
    for root, dirs, files in os.walk(frontend_dir):
        for f in files:
            print(f"  {root}/{f}")
else:
    print(f"{frontend_dir} does not exist")