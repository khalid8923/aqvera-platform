with open('docs/engineering/AUTONOMOUS_WORK_LOG.md', 'r') as f:
    lines = f.readlines()
print(f'Total lines: {len(lines)}')
# Find lines with P0 | TASK
for i, line in enumerate(lines):
    if 'P0 |' in line or 'P1 |' in line or 'P2 |' in line:
        print(f'{i+1}: {lines[i][:120]}')