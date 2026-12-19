import os
# Check helpers.py content around line 222
with open('backend/app/tools/helpers.py', 'r') as f:
    lines = f.readlines()
print(f'Total lines: {len(lines)}')
for i in range(215, min(245, len(lines))):
    print(f'{i+1}: {lines[i][:100]}')