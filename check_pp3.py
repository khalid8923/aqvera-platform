with open('backend/app/tools/domains/programming.py', 'r') as f:
    lines = f.readlines()
print(f'Total lines: {len(lines)}')
print(f'First line: {lines[0][:80]}')
# Check for key class/function definitions
for i, line in enumerate(lines):
    if line.strip().startswith('class ') or 'def ' in line:
        print(f'{i+1}: {lines[i][:100]}')