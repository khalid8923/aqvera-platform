import sys
sys.path.insert(0, 'backend')
from app.tools.domains.programming import *
print('Import successful!')
print([name for name in dir() if not name.startswith('_')][:20])