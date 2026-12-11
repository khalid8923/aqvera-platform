#!/usr/bin/env python3
"""Check course count."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.deps import get_db_session
from sqlalchemy import text

db = next(get_db_session())
count = db.execute(text("SELECT count(*) FROM courses")).scalar()
print(f"Course count: {count}")

db.close()