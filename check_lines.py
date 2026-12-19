data = open("ai/agents/programming/context_builder.py", "rb").read()
lines = data.split(bytes([10]))
for i in range(116, 122):
    print(i+1, repr(lines[i][:60]))