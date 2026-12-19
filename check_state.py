import os
import os.path

# Check frontend directory structure
for root, dirs, files in os.walk("frontend/src/app/learn/[domain]/workspace/"):
    for f in files:
        print(f"{root}/{f}")
    if not files and not dirs:
        print(f"[EMPTY DIR] {root}")
    for d in dirs:
        pass  # Will recurse

# Check backend
for root, dirs, files in os.walk("backend/app/tools/domains/"):
    for f in files:
        print(f"{root}/{f}")