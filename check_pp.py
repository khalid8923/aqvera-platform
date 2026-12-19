import os

# Check programming.py first 50 lines
with open('backend/app/tools/domains/programming.py', 'r') as f:
    lines = f.readlines()
    print(f"programming.py: {len(lines)} total lines")
    print("First 20 lines:")
    for i in range(min(20, len(lines))):
        print(f"  {i+1}: {lines[i][:100]}")
    print("...")
    print(f"Last 5 lines:")
    for i in range(max(0, len(lines)-5), len(lines)):
        print(f"{i+1}: {lines[i][:100]}")