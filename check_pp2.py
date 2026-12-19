with open('backend/app/tools/domains/programming.py', 'r') as f:
    content = f.read()
print(f'Total length: {len(content)} characters')
print(f'Has DOMAIN constant: {\"DOMAIN\" in content}')
print(f'Has Programming content: {\"programming\" in content.lower()}')
print(f'Has sections: {\"# ---' in content}")
# Count class definitions
import re
classes = re.findall(r'class (\w+)', content)
print(f'Classes defined: {classes[:20]}')
print(f'Total classes: {len(classes)}')