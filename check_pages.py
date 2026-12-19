import os

# Check track page
track_path = 'frontend/src/app/learn/[domain]/tracks/[track]/page.tsx'
if os.path.exists(track_path):
    with open(track_path, 'r') as f:
        content = f.read()
    print(f'track/page.tsx: {len(content.splitlines())} lines')
    for i, line in enumerate(lines[:50]):
        print(f'{i+1}: {line[:100]}')
else:
    print('track page does not exist')

# Check course page
course_path = 'frontend/src/app/courses/[id]/page.tsx'
if os.path.exists(course_path):
    with open(course_path, 'r') as f:
        content = f.read()
    print(f'\ncourses/[id]/page.tsx: {len(content.splitlines())} lines')
    for i, line in enumerate(lines[:60]):
        print(f'{i+1}: {line[:100]}')
else:
    print('courses/[id]/page.tsx does not exist')