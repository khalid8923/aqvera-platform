from collections import Counter
from app.tools.registry import list_tools, execute_tool

tools = list_tools()
print("Total tools:", len(tools))
print("Unique IDs:", len({t.id for t in tools}))

c = Counter(t.domain for t in tools)
for dom, count in sorted(c.items()):
    levels = Counter(t.level for t in tools if t.domain == dom)
    print(f"  {dom}: {count} total, levels={dict(levels)}")

prefixes = {"engineering": "eng-", "economics": "econ-", "earth_sciences": "earth-", "linguistics": "ling-"}
for dom, prefix in prefixes.items():
    dom_tools = [t for t in tools if t.domain == dom]
    bad = [t.id for t in dom_tools if not t.id.startswith(prefix)]
    print(f"  {dom} prefix check ({prefix}): {'OK' if not bad else 'BAD: ' + str(bad)}")

expected = {
    "programming": (20, 10, 10), "statistics": (20, 10, 10), "mathematics": (20, 10, 10),
    "physics": (20, 10, 10), "chemistry": (20, 10, 10), "biology": (20, 10, 10),
    "engineering": (10, 6, 4), "economics": (10, 6, 4), "earth_sciences": (10, 6, 4), "linguistics": (10, 6, 4),
}
ok = True
for dom, (core, adv, exp) in expected.items():
    levels = Counter(t.level for t in tools if t.domain == dom)
    if levels.get("core", 0) != core or levels.get("advanced", 0) != adv or levels.get("expert", 0) != exp:
        print(f"  MISMATCH {dom}: {dict(levels)} expected ({core},{adv},{exp})")
        ok = False
print("Level distribution OK:", ok)

# Execute a few tools from each new domain
tests = [
    ("eng-ohms-law", {"mode": "voltage", "current": 2, "resistance": 6}),
    ("econ-breakeven", {"price": 50, "fixed_cost": 10000, "variable_cost": 20}),
    ("earth-slope-gradient", {"rise": 10, "run": 100}),
    ("ling-syllable-analyzer", {"word": "syllable"}),
]
for tid, inputs in tests:
    r = execute_tool(tid, inputs)
    status = r["status"]
    summary = r["output"]["summary"][:80] if status == "success" else r.get("error_message")
    # Encode safely for console output
    print(f"  {tid}: {status} - {summary.encode('ascii', errors='replace').decode()}")
