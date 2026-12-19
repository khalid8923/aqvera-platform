data = open("ai/agents/programming/context_builder.py", "rb").read()
lines = data.split(bytes([10]))
line119 = lines[118]
print("Line 119 bytes:", line119[:30].hex())
print("Line 119 repr:", repr(line119[:80]))
line118 = lines[117]
print("Line 118 repr:", repr(line118[:80]))
line126 = lines[125]
print("Line 126 repr:", repr(line126[:80]))