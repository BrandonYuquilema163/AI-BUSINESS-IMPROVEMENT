import ast
import json
import math
import pandas as pd

# Read the app.py file from the sandbox
with open("app.py", "r", encoding="utf-8") as f:
    source = f.read()

# 1. Syntax & AST check
tree = ast.parse(source, filename="app.py")
func_defs = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]

# 2. Check for any unescaped LaTeX backslashes inside f-strings that might cause display issues
latex_issues = []
for i, line in enumerate(source.splitlines(), start=1):
    if "\\frac" in line or "\\le" in line or "\\$" in line:
        # Check if raw string or double-escaped
        if "\\\\frac" not in line and "\\\\le" not in line and "\\\\$" not in line:
            latex_issues.append((i, line.strip()))

# 3. Extract and execute the pure business logic functions directly to verify runtime behavior
namespace = {}
exec_lines = []
skip = False
for line in source.splitlines():
    if line.startswith("st.set_page_config"):
        break
    exec_lines.append(line)

# Extract DEFAULT_STATE, MONTHLY_FIXTURE, compute_metrics, record_simulation_step
code_blocks = source.split("# ==============================================================================")
# Block 2 contains DEFAULT_STATE through record_simulation_step up to init_state()
logic_part = code_blocks[2].split("init_state()")[0]
exec(logic_part, namespace)

DEFAULT_STATE = namespace["DEFAULT_STATE"]
MONTHLY_FIXTURE = namespace["MONTHLY_FIXTURE"]
compute_metrics = namespace["compute_metrics"]
record_simulation_step = namespace["record_simulation_step"]

# Run all 5 acceptance tests + edge cases
results = []

# Test 1: Zero sales
s1 = json.loads(json.dumps(DEFAULT_STATE))
m1 = compute_metrics(s1, requested_override=0)
results.append(("Test 1: Zero Sales", m1["gross_revenue"] == 0 and m1["variable_expense"] == 0 and m1["operating_profit"] == -900.0, m1))

# Test 2: Baseline Demand > Capacity
s2 = json.loads(json.dumps(DEFAULT_STATE))
m2 = compute_metrics(s2)
results.append(("Test 2: Baseline Demand > Capacity", m2["sold"] == 10 and m2["unserved_demand"] == 2 and m2["operating_profit"] == 800.0, m2))

# Test 3: Revision Shock (+2 hrs)
s3 = json.loads(json.dumps(DEFAULT_STATE))
s3["inputs"]["revision_hours_per_package"] = 2.0
m3 = compute_metrics(s3)
results.append(("Test 3: Revision Shock (+2 hrs/pkg)", m3["capacity"] == 8 and m3["variable_per_unit"] == 90.0 and m3["operating_profit"] == 380.0, m3))

# Test 4: 3-Month Fixture
s4 = json.loads(json.dumps(DEFAULT_STATE))
cash_trail = []
for _, row in MONTHLY_FIXTURE.iterrows():
    mf = compute_metrics(s4, requested_override=int(row["requested"]), capacity_override=int(row["capacity_override"]), ad_override=float(row["ad_cost"]))
    ok, _ = record_simulation_step(s4, f"FIX-{row['month']}", f"{row['month']}-28", mf, mode="Fixture", campaign_id="CAMP-FIX" if row["ad_cost"] > 0 else None)
    cash_trail.append((ok, mf["operating_profit"], s4["cash"]))
results.append(("Test 4: 3-Month Fixture Replay", [c[2] for c in cash_trail] == [4800.0, 5500.0, 5790.0], cash_trail))

# Test 5: Duplicate Run Protection
dup_ok, dup_msg = record_simulation_step(s4, "FIX-2027-01", "2027-01-28", m2)
results.append(("Test 5: Duplicate Run Guard", dup_ok is False, dup_msg))

# Test 6: Edge Case - Zero Staff Hours (Division by zero check)
s6 = json.loads(json.dumps(DEFAULT_STATE))
s6["inputs"]["staff_hours"] = 0.0
m6 = compute_metrics(s6)
results.append(("Test 6: Zero Staff Hours Edge Case", m6["capacity"] == 0 and m6["sold"] == 0 and m6["operating_profit"] == -900.0, m6))

print("AST Syntax Check: PASSED")
print("Functions found:", func_defs)
print("LaTeX escape issues:", latex_issues)
for name, passed, detail in results:
    print(f"{name}: {'PASS' if passed else 'FAIL'} -> {detail}")
import ast
import json
import math
import pandas as pd

with open("app.py", "r", encoding="utf-8") as f:
    source = f.read()

# 1. Full AST Syntax Parse
tree = ast.parse(source, filename="app.py")
func_defs = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]

# 2. Check for LaTeX backslash issues or deprecated Streamlit args
latex_issues = []
for i, line in enumerate(source.splitlines(), start=1):
    if "\\frac" in line or "\\le" in line or "\\$" in line:
        if "\\\\frac" not in line and "\\\\le" not in line and "\\\\$" not in line:
            latex_issues.append((i, line.strip()))

# 3. Execute everything up to 'init_state()' cleanly
logic_part = source.split("\ninit_state()")[0]
# Remove streamlit import & st.set_page_config for headless unit test
clean_logic = "\n".join(
    line for line in logic_part.splitlines()
    if not line.startswith("import streamlit") and not line.startswith("st.set_page_config") and not line.strip().startswith(("page_title=", "layout=", "initial_sidebar_state=", ")"))
)

namespace = {}
exec(clean_logic, namespace)

DEFAULT_STATE = namespace["DEFAULT_STATE"]
MONTHLY_FIXTURE = namespace["MONTHLY_FIXTURE"]
compute_metrics = namespace["compute_metrics"]
record_simulation_step = namespace["record_simulation_step"]

results = []

# Test 1: Zero sales
s1 = json.loads(json.dumps(DEFAULT_STATE))
m1 = compute_metrics(s1, requested_override=0)
results.append(("1. Zero Sales Check", m1["gross_revenue"] == 0 and m1["variable_expense"] == 0 and m1["operating_profit"] == -900.0, f"Rev=${m1['gross_revenue']:.0f}, Var=${m1['variable_expense']:.0f}, Profit=${m1['operating_profit']:.0f}"))

# Test 2: Baseline Demand > Capacity
s2 = json.loads(json.dumps(DEFAULT_STATE))
m2 = compute_metrics(s2)
results.append(("2. Demand > Capacity (Baseline)", m2["sold"] == 10 and m2["unserved_demand"] == 2 and m2["operating_profit"] == 800.0, f"Sold={m2['sold']}, Unserved={m2['unserved_demand']}, Profit=${m2['operating_profit']:.0f}"))

# Test 3: Revision Shock (+2 hrs)
s3 = json.loads(json.dumps(DEFAULT_STATE))
s3["inputs"]["revision_hours_per_package"] = 2.0
m3 = compute_metrics(s3)
results.append(("3. Revision Shock (+2 hrs/pkg)", m3["capacity"] == 8 and m3["variable_per_unit"] == 90.0 and m3["operating_profit"] == 380.0, f"Cap={m3['capacity']}, UnitCost=${m3['variable_per_unit']:.0f}, Profit=${m3['operating_profit']:.0f}"))

# Test 4: 3-Month Fixture
s4 = json.loads(json.dumps(DEFAULT_STATE))
cash_trail = []
for _, row in MONTHLY_FIXTURE.iterrows():
    mf = compute_metrics(s4, requested_override=int(row["requested"]), capacity_override=int(row["capacity_override"]), ad_override=float(row["ad_cost"]))
    ok, _ = record_simulation_step(s4, f"FIX-{row['month']}", f"{row['month']}-28", mf, mode="Fixture", campaign_id="CAMP-FIX" if row["ad_cost"] > 0 else None)
    cash_trail.append(s4["cash"])
results.append(("4. 3-Month Fixture Replay", cash_trail == [4800.0, 5500.0, 5790.0], f"Cash Trail: {cash_trail}"))

# Test 5: Duplicate Run Protection
dup_ok, dup_msg = record_simulation_step(s4, "FIX-2027-01", "2027-01-28", m2)
results.append(("5. Duplicate Run Guard", dup_ok is False, dup_msg))

# Test 6: Edge Case - Zero Staff Hours & Zero Base Hours
s6 = json.loads(json.dumps(DEFAULT_STATE))
s6["inputs"]["staff_hours"] = 0.0
m6 = compute_metrics(s6)
results.append(("6. Zero Staff Hours Edge Case", m6["capacity"] == 0 and m6["sold"] == 0 and m6["operating_profit"] == -900.0, f"Cap={m6['capacity']}, Sold={m6['sold']}, Profit=${m6['operating_profit']:.0f}"))

# Test 7: AP Calculus Corner & Unconstrained Critical Point Verification
a, b, v = 24.0, 0.048, 80.0
p_corner = (a - 10) / b
p_opt = (a + b * v) / (2 * b)
results.append(("7. AP Calculus Corner & Critical Point", round(p_corner, 2) == 291.67 and round(p_opt, 2) == 290.00, f"Corner=${p_corner:.2f}, Unconstrained Opt=${p_opt:.2f}"))

print(f"Total Lines: {len(source.splitlines())}")
print("AST Syntax Parse: PASSED (0 syntax errors)")
print("Functions Verified:", func_defs)
print("LaTeX Escape Warnings:", latex_issues)
for name, passed, detail in results:
    print(f"[{'PASS' if passed else 'FAIL'}] {name} -> {detail}")
