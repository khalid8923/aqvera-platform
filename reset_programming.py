import os
import shutil

# Remove programming.py if it exists
programming_py = 'backend/app/tools/domains/programming.py'
if os.path.exists(programming_py):
    os.remove(programming_py)
    print('Removed programming.py')

# Remove programming/ directory if it exists
programming_dir = 'backend/app/tools/domains/programming'
if os.path.isdir(programming_dir):
    shutil.rmtree(programming_dir)
    print('Removed programming/ directory')

print('Done cleaning up')