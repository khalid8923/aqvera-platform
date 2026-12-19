with open('frontend/src/lib/api.ts', 'r') as f:
    lines = f.readlines()
print(f'api.ts total lines: {len(lines)}')
print(f'First 50 lines:')
for i in range(min(50, len(lines))):
    print(f'{i+1}: {lines[i][:100]}')