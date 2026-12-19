import os

# Check what exists in ai/agents/programming/
base_dir = 'ai/agents/programming/'
if os.path.exists(frontend_dir):
    for f in sorted(os.listdir(frontend_dir)):
        print(f"  {f}")
else:
    print("Directory does not exist")