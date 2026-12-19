# Read current programming.py (original version)
with open('backend/app/tools/domains/programming.py', 'r') as f:
    programming_content = f.read()

# Read practice_contract.py content
with open('backend/app/tools/domains/programming/practice_contract.py', 'r') as f:
    practice_content = f.read()

# Read academic_registry.py content
with open('backend/app/tools/domains/programming/academic_registry.py', 'r') as f:
    academic_content = f.read()

# Append both to programming.py
with open('backend/app/tools/domains/programming.py', 'a') as f:
    f.write('\n')
    f.write(practice_content)
    f.write('\n')
    f.write(academic_content)

print(f'Total lines now: {len(open("backend/app/tools/domains/programming.py").readlines())}')