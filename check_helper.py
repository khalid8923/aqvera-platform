lines = open('backend/app/tools/helpers.py', 'r').readlines()
print(f'Total lines: {len(lines)}')
# Find text_split definition
for i, line in enumerate(lines):
    if 'def text_split' in line:
        print(f'Line {i+1}: {lines[i].strip()}')
    if 'def tool_input' in line:
        print(f'Line {i+1}: {lines[i][:100]}')