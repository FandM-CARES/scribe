import re, json, html, sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))

# The original control panel page; it isn't included in this repo.
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "testcenter.html")
with open(SRC) as f:
    text = f.read()

# Find every element with an onclick attribute, plus its visible label text
# (best-effort: text immediately following the tag, up to the next < ).
elem_re = re.compile(r'<(button|div)\b[^>]*onclick="([^"]*)"[^>]*>([^<]*)', re.IGNORECASE)

RAW_ARM_CALL = re.compile(r'\b(raiseArms|lowerArms|pointAt)\s*\(')
DOACTION = re.compile(r'doAction\(\s*(\[.*?\]|\{.*?\})\s*\)', re.DOTALL)
TEMPLATE_VAR = re.compile(r'\$\{[^}]*\}')

def js_literal_to_jsonish(s):
    """Best-effort normalize a JS array/object literal (single-quoted keys/
    strings) into something json.loads can parse. Returns (json_text, ok,
    had_template)."""
    had_template = bool(TEMPLATE_VAR.search(s))
    # Replace template literals `...${x}...` with a placeholder marker string,
    # preserving which variable was interpolated for reporting.
    def _tpl(m):
        return json.dumps("<TEMPLATE:" + m.group(0)[1:-1].strip() + ">")
    # First handle backtick template strings as a whole (`...`)
    def _backtick(m):
        inner = m.group(1)
        inner = TEMPLATE_VAR.sub(lambda mm: "<" + mm.group(0)[2:-1].strip() + ">", inner)
        return json.dumps(inner)
    s2 = re.sub(r'`([^`]*)`', _backtick, s)
    # Now convert remaining single-quoted strings to double-quoted (naive,
    # but safe here: no escaped quotes or apostrophes inside single-quoted
    # strings in this file other than the ones we handle explicitly).
    # Protect already-double-quoted template placeholders first by using a
    # sentinel swap.
    # Convert 'key' or 'value' -> "key"/"value"
    s3 = re.sub(r"'([^']*)'", lambda m: json.dumps(m.group(1)), s2)
    try:
        obj = json.loads(s3)
        return obj, True, had_template
    except Exception as e:
        return s3, False, had_template

results = []
for m in elem_re.finditer(text):
    tag, onclick, label = m.groups()
    onclick_full = html.unescape(onclick)
    label = label.strip()
    if not label:
        continue
    das = DOACTION.findall(onclick_full)
    raw_calls = RAW_ARM_CALL.findall(onclick_full)
    if not das and not raw_calls:
        continue
    parsed_actions = []
    any_template = False
    any_parse_fail = False
    for d in das:
        obj, ok, had_tpl = js_literal_to_jsonish(d)
        if had_tpl:
            any_template = True
        if not ok:
            any_parse_fail = True
        # normalize to a list of actions
        if isinstance(obj, dict):
            parsed_actions.append([obj])
        elif isinstance(obj, list):
            parsed_actions.append(obj)
        else:
            parsed_actions.append(obj)  # raw fallback text
    results.append({
        "label": label,
        "num_doAction_calls": len(das),
        "action_lists": parsed_actions,
        "raw_arm_calls": raw_calls,
        "has_template_vars": any_template,
        "parse_issue": any_parse_fail,
    })

print(f"TOTAL buttons/elements with doAction or raw arm calls: {len(results)}")
n_pure_single_toggle = sum(1 for r in results if r["num_doAction_calls"]==1 and not r["raw_arm_calls"]
                           and isinstance(r["action_lists"][0], list) and len(r["action_lists"][0])==1
                           and not r["has_template_vars"])
print(f"Of these, simple single-action toggles (Look/SetEyes/TiltHead individual buttons): {n_pure_single_toggle}")
print(f"Compound/multi-action behaviors: {len(results) - n_pure_single_toggle}")
print(f"With raw (non-JSON) arm API calls layered in: {sum(1 for r in results if r['raw_arm_calls'])}")
print(f"With template variables (parameterized, not fixed): {sum(1 for r in results if r['has_template_vars'])}")
print(f"With a JS literal my parser couldn't fully normalize: {sum(1 for r in results if r['parse_issue'])}")

with open(os.path.join(HERE, "testcenter_parsed.json"), "w") as f:
    json.dump(results, f, indent=2)
print("\nWrote full structured dump to testcenter_parsed.json")
