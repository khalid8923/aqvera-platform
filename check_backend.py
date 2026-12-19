import os
# Check backend/app/tools/ structure
for root, dirs, files in os.walk('backend/app/tools'):
    for f in files:
        print(f'{root}/{f}')
print('---')
# Check backend/app/tools/domains/
for root, dirs, files in os.walk('backend/app/tools/domains/'):
    for f in files:
        print(f'{root}/{f}')