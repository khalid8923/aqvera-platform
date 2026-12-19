import os

lines = open('frontend/src/app/courses/[id]/page.tsx', 'r').readlines()
print(f'Total lines: {len(lines)}')
print('First 40 lines:')
for i in range(min(40, len(lines))):
    print(f'{i+1}: {lines[i][:100]}')