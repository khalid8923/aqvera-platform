import os
# Check backend/app/tools/domains/programming.py
with open('backend/app/tools/domains/programming.py', 'r') as f:
    content = f.read()
print(f"Length: {len(content)} chars")
print(f"Last 100 chars:\n{content[-100:]}")