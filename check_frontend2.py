import os
# Check frontend learn/domain structure
for root, dirs, files in os.walk('frontend/src/app/learn/[domain]'):
    for f in files:
        print(f'{root}/{f}')
print('---')
# Check courses
for root, dirs, files in os.walk('frontend/src/app/courses'):
    for f in files:
        print(f'{root}/{f}')