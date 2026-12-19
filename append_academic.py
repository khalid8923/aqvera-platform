# Read current programming.py content
with open('backend/app/tools/domains/programming.py', 'r') as f:
    programming_content = f.read()

# Read academic_registry.py content
with open('backend/app/tools/domains/programming/academic_registry.py', 'r') as f:
    academic_content = f.read()

# Remove the import from practice_contract.py in academic_registry.py content
# since practice_contract.py content is now in the same file
import re
academic_content = re.sub(
    r'from app\.tools\.domains\.programming\.practice_contract import \(\n(    .*\n)*\)',
    '',
    academic_content
)

# Append to programming.py
with open('backend/app/tools/domains/programming.py', 'a') as f:
    f.write('\n')
    f.write(academic_content)

print(f'Total lines now: {len(open("backend/app/tools/domains/programming.py").readlines())}')