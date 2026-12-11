#!/usr/bin/env python3
"""Debug script to check database schema."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.deps import get_db_session
from sqlalchemy import inspect

db = next(get_db_session())
inspector = inspect(db.bind)
print('Tables:', inspector.get_table_names())
cols = inspector.get_columns('courses')
print('Courses columns:')
for c in cols:
    print(f'  {c["name"]}: {c["type"]}')

db.close()