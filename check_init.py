import os
# Check __init__.py content
with open('ai/agents/programming/__init__.py', 'r') as f:
    content = f.read()
print(f"Length: {len(content)} chars")
print(f"Content:\n{content}")