import os
with open('backend/app/tools/helpers.py', 'r') as f:
    lines = f.readlines()
print(f'Total lines: {len(lines)}')
for i, line in enumerate(lines[:100]):
    print(f'{i+1}: {lines[i][:100]}')