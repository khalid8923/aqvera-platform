import os
# Check components
components_dir = 'frontend/src/components'
if os.path.exists(frontend_dir):
    for f in sorted(os.listdir(frontend_dir)):
        print(f"  {f}")