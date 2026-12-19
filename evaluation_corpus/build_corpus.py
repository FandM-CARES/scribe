import json, copy
import os

HERE = os.path.dirname(os.path.abspath(__file__))

data = json.load(open(os.path.join(HERE, "testcenter_parsed.json")))

# Manual reconstructions for the 14 arm-affected behaviors (derived by hand
# from the exact onclick source + timing, not a mechanical transform).
RECONSTRUCTED = {
    "Arms up": [{"name": "PointAt", "args": ["up", "both"]}],
    "Arms down": [{"name": "PointAt", "args": ["down", "both"]}],
    "Arms point": [{"name": "PointAt", "args": ["default", "both"]}],
    "Wave": [
        {"name": "PointAt", "args": ["up", "left"]},
        {"name": "Pause", "args": [2000]},
        {"name": "PointAt", "args": ["down", "left"]},
    ],
    "Welcome (intro greeting)": [
        {"name": "PointAt", "args": ["up", "left"]},
        {"name": "Pause", "args": [700]},
        {"name": "TiltHead", "args": ["left", "small"]},
        {"name": "SetEyes", "args": ["happy"]},
        {"name": "Pause", "args": [500]},
        {"name": "TiltHead", "args": ["right", "small"]},
        {"name": "SayText", "args": ["Hello.  Welcome."]},
        {"name": "Pause", "args": [1000]},
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "Pause", "args": [800]},
        {"name": "SetEyes", "args": ["default"]},
        {"name": "PointAt", "args": ["down", "left"]},
    ],
    "Picture": [
        {"name": "LookInDirection", "args": ["lowerRight"]},
        {"name": "SetEyes", "args": ["looking"]},
        {"name": "Pause", "args": [800]},
        {"name": "SayText", "args": ["Does that match the picture?"]},
        {"name": "Pause", "args": [700]},
        {"name": "PointAt", "args": ["default", "right"]},
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "Pause", "args": [1000]},
        {"name": "LookInDirection", "args": ["lowerRight"]},
    ],
    "Encourage": [
        {"name": "PointAt", "args": ["up", "both"]},
        {"name": "SetEyes", "args": ["love"]},
        {"name": "SayText", "args": ["<positivee[random]>"]},
        {"name": "LookInDirection", "args": ["up"]},
    ],
    "Almost done": [
        {"name": "PointAt", "args": ["up", "both"]},
        {"name": "SetEyes", "args": ["happy"]},
        {"name": "SayText", "args": ["Nice. You are almost done"]},
    ],
    "Finished": [
        {"name": "PointAt", "args": ["up", "both"]},
        {"name": "SetEyes", "args": ["love"]},
        {"name": "SayText", "args": ["YAY. You got it all! Hooray. I am so proud of you."]},
    ],
    "DefaultCenter": [
        {"name": "PointAt", "args": ["down", "both"]},
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "SetEyes", "args": ["default"]},
    ],
    "DefaultDown": [
        {"name": "PointAt", "args": ["down", "both"]},
        {"name": "LookInDirection", "args": ["down"]},
        {"name": "SetEyes", "args": ["default"]},
    ],
    # LOSSY: original used a partial numeric arm position (30) with no
    # qualitative equivalent; approximated as "down". <direct>/<mirror_arm>
    # are resolved per concrete instantiation below.
    "Rotate x [dir]": [
        {"name": "PointAt", "args": ["default", "both"]},
        {"name": "SetEyes", "args": ["thinking"]},
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "Pause", "args": [500]},
        {"name": "SayText", "args": ["Spin the <Xcolor> <Xshape> <direct> "]},
        {"name": "Pause", "args": [1000]},
        {"name": "TiltHead", "args": ["<direct>", "large"]},
        # Originally 700ms (derived from tracing the raw source's independent
        # setTimeout timings) -- trimmed to 300ms after real-hardware testing
        # on Misty showed the gap between the tilt finishing and the arms
        # starting to move read as too long.
        {"name": "Pause", "args": [300]},
        {"name": "PointAt", "args": ["down", "<direct_arm>"]},
        {"name": "PointAt", "args": ["up", "<mirror_arm>"]},
        # No trailing Pause(1800) here on purpose: an earlier version had one
        # (duration-preservation leftover from the original's Pause(2500)),
        # but nothing follows it in this behavior, and real-hardware testing
        # confirmed it just read as unnecessary dead time at the end.
    ],
    "Remove x": [
        {"name": "PointAt", "args": ["default", "left"]},
        {"name": "SetEyes", "args": ["confused"]},
        {"name": "SayText", "args": ["Remove the <Xcolor> <Xshape> "]},
        {"name": "TiltHead", "args": ["right", "small"]},
    ],
    "Find x": [
        {"name": "PointAt", "args": ["default", "left"]},
        {"name": "SetEyes", "args": ["looking"]},
        {"name": "LookInDirection", "args": ["center"]},
        {"name": "Pause", "args": [500]},
        {"name": "SayText", "args": ["Can you find the <Xcolor> <Xshape>"]},
        {"name": "LookInDirection", "args": ["lowerLeft"]},
    ],
}

# ---- assemble canonical corpus: one entry per distinct behavior ----
SINGLE_TOGGLE_LABELS = {
    "Look Upper Left","Look Up","Look Upper Right","Look Left","Look Center",
    "Look Right","Look Lower Left","Look Down","Look Lower Right",
    "Happy Eyes","Thinking Eyes","Confused Eyes","Scared Eyes","Love Eyes",
    "Looking Eyes","Default Eyes","Tilt Head Left","Tilt Head Right",
}

# The joke buttons were originally excluded because the study author said
# they weren't part of the original experiment -- added afterward just to
# play with. Re-included 2026-10-01 at the user's request.
NOT_PART_OF_EXPERIMENT = set()

seen_labels = {}
corpus = []
for r in data:
    label = r["label"]
    if label in SINGLE_TOGGLE_LABELS or label in NOT_PART_OF_EXPERIMENT:
        continue
    # disambiguate the two distinct "Welcome" buttons
    if label == "Welcome":
        if r["raw_arm_calls"]:
            label = "Welcome (intro greeting)"
        else:
            label = "Welcome (you're welcome response)"

    entry = {
        "label": label,
        "has_template_vars": r["has_template_vars"],
        "had_raw_arm_calls": bool(r["raw_arm_calls"]),
    }

    if label in RECONSTRUCTED:
        entry["action_script"] = RECONSTRUCTED[label]
        entry["reconstructed"] = True
    else:
        # flatten action_lists (list of lists) into one script; fix the typo
        flat = []
        for al in r["action_lists"]:
            if isinstance(al, list):
                flat.extend(al)
        for a in flat:
            if isinstance(a, dict) and a.get("args") == ["confu"]:
                a["args"] = ["confused"]
                entry.setdefault("fixes_applied", []).append("typo: confu -> confused")
        entry["action_script"] = flat
        entry["reconstructed"] = False

    # avoid duplicate labels colliding (e.g. accidental repeats)
    key = label
    i = 2
    while key in seen_labels:
        key = f"{label} ({i})"
        i += 1
    seen_labels[key] = True
    entry["label"] = key
    corpus.append(entry)

print(f"Canonical corpus entries (excluding {len(SINGLE_TOGGLE_LABELS)} single-action toggles): {len(corpus)}")
n_template = sum(1 for e in corpus if e["has_template_vars"])
n_reconstructed = sum(1 for e in corpus if e.get("reconstructed"))
n_fixed = sum(1 for e in corpus if e.get("fixes_applied"))
print(f"  templated (need instantiation): {n_template}")
print(f"  reconstructed from raw arm calls: {n_reconstructed}")
print(f"  typo fixes applied: {n_fixed}")

with open(os.path.join(HERE, "corpus_canonical.json"), "w") as f:
    json.dump(corpus, f, indent=2)
print("wrote corpus_canonical.json")
