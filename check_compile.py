import py_compile
import sys

try:
    py_compile.compile("ai/agents/programming/context_builder.py", doraise=True)
    print("Compilation successful!")
except py_compile.PyCompileError as e:
    print("Compile error:", e)
    # Get the source line
    lines = open("ai/agents/programming/context_builder.py").readlines()
    if e.lineno:
        print("Error line:", e.lineno, repr(lines[e.lineno-1]))
        # Print surrounding lines
        for i in range(max(0, e.lineno-3), min(len(lines), e.lineno+2)):
            print(f"  {i+1}: {repr(lines[i])}")