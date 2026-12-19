import os

# Check backend/app/tools/domains/programming.py
prog_path = 'backend/app/tools/domains/programming.py'
if os.path.exists(prog_path):
    with open(prog_path, 'r') as f:
        content = f.read()
    lines = content.splitlines()
    print(f"programming.py: {len(lines)} lines")
    print(f"First line: {lines[0][:80]}")
    print(f'Has academic content architecture: {"Academic Content Architecture" in content}')
else:
    print("programming.py does not exist")

# Check frontend
frontend_dir = 'frontend/src/app/learn/[domain]/workspace/'
if os.path.exists(frontend_dir):
    print(f"frontend workspace dir exists: {frontend_dir}")
    for root, dirs, files in os.walk(frontend_dir):
        for f in files:
            print(f"  {root}/{f}")
else:
    print(f"{frontend_dir} does not exist")