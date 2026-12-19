data = open("ai/agents/programming/context_builder.py", "rb").read()
lines = data.split(bytes([10]))
for i, line in enumerate(lines[:125]):
    if b"\r" in line:
        print("Line", i+1, "has CR:", repr(line[:50]))
        break
else:
    print("No CR found in first 125 lines")
print("Total lines:", len(lines))