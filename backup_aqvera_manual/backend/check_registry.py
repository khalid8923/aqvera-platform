import re
with open('app/tools/domains/programming.py', 'r') as f:
    content = f.read()

register_calls = re.findall(r'@register\(\s*"([^"]+)"', content)
print(f'@register calls: {len(register_calls)}')
for r in sorted(register_calls):
    print(f'  {r}')