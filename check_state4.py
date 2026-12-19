import os
# Check backend/app/tools/domains/programming.py
prog_path = 'backend/app/tools/domains/programming.py'
if os.path.exists(prog_path):
    with open(prog_path, 'r') as f:
        content = f.read()
    print(f"programming.py: {len(lines)} lines")
    lines = content.splitlines()
    print(f"  Lines: {len(lines)}")
    # Check for key classes/functions
    for i, line in enumerate(lines):
        if 'class ' in line or 'def ' in line:
            print(f"  Line {i+1}: {lines[i][:100]}")
else:
    print("programming.py does not exist")

# Check ai/agents/programming/
ai_dir = 'ai/agents/programming/'
if os.path.exists(ai_dir):
    print(f"\n{ai_dir} contents:")
    for f in sorted(os.listdir(ai_dir)):
        print(f"  {f}")
else:
    print(f"{ai_dir} does not exist")