import os
with open('docs/engineering/AUTONOMOUS_WORK_LOG.md', 'r') as f:
    content = f.read()
print(f'Total lines: {len(content.splitlines())}')
print(f'Last 30 lines:')
for i, line in enumerate(lines[-30:], start=len(lines)-29):
    print(f'{i+1}: {line.rstrip()}')