import os

# Read current programming.py
with open('backend/app/tools/domains/programming.py', 'r') as f:
    lines = f.readlines()

# Remove duplicate __future__ import (line 421, index 420)
new_lines = [l for i, l in enumerate(lines) if i != 420]

with open('backend/app/tools/domains/programming.py', 'w') as f:
    f.writelines(new_lines)

print(f'Fixed. Removed duplicate import. New total: {len(new_lines)} lines')