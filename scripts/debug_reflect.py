#!/usr/bin/env python3
"""Debug script to check database schema with MetaData reflection."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.deps import get_db_session
from sqlalchemy import MetaData

db = next(get_db_session())
metadata = MetaData()
metadata.reflect(db.bind)
print('Courses columns:')
for col in metadata.tables['courses'].columns:
    print(f'  {col.name}: {col.type}')

db.close()