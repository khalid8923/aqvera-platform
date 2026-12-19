import os
dirs = [
    'frontend/src/components',
    'frontend/src/app/learn/[domain]/workspace',
    'frontend/src/app/courses/[id]',
]
for d in dirs:
    print(f'=== {d} ===')
    if os.path.exists(d):
        for f in sorted(os.listdir(d)):
            print(f'  {f}')
    else:
        print('  (not found)')
    print()