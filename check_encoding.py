data = open("ai/agents/programming/context_builder.py", "rb").read()
cr_count = data.count(b"\r")
lf_count = data.count(b"\n")
crlf_count = data.count(b"\r\n")
print("CR count:", cr_count)
print("LF count:", lf_count)
print("CRLF count:", crlf_count)
non_ascii = [b for b in data if b > 127]
if non_ascii:
    print("Non-ASCII bytes found:", len(non_ascii))
    for i, b in enumerate(data):
        if b > 127:
            print("  Position", i, ": byte", b, "(0x{:02x})".format(b))
            print("  Context:", data[max(0,i-5):i+5])
            break
else:
    print("No non-ASCII bytes found")