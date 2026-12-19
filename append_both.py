# Read current programming.py content
with open('backend/app/tools/domains/programming.py', 'r') as f:
    programming_content = f.read()

# Read practice_contract.py content
with open('backend/app/tools/domains/programming/practice_contract.py', 'r') as f:
    practice_content = f.read()

# Read academic_registry.py content
with open('backend/app/tools/domains/programming/academic_registry.py', 'r') as f:
    academic_content = f.read()

# Remove the __future__ import from practice_contract.py and academic_registry.py
# since programming.py already has it at the top
practice_content = practice_content.replace('from __future__ import annotations\n', '')
academic_content = academic_content.replace('from __future__ import annotations\n', '')

# Remove the import from practice_contract.py in academic_registry.py content
# since practice_contract.py content is now in the same file
import re
academic_content = re.sub(
    r'from app\.tools\.domains\.programming\.practice_contract import \(\n(    .*\n)*\)',
    '',
    academic_content
)

# Append both to programming.py
with open('backend/app/tools/domains/programming.py', 'a') as f:
    f.write('\n')
    f.write(practice_content)
    f.write('\n')
    f.write(academic_content)

print(f'Total lines now: {len(open("backend/app/tools/domains/programming.py").readlines())}')