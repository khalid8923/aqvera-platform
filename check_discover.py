with open('frontend/src/app/discover/page.tsx', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()
print(f'Total lines: {len(lines)}')
# Find key sections
for i, line in enumerate(lines):
    if 'useEffect' in line or 'useCallback' in line or 'return (' in line or 'return (' in line:
        print(f'{i+1}: {lines[i][:100]}')