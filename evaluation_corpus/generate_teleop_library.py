#!/usr/bin/env python3
"""Build the per-platform teleop library: for each corpus entry, keep
Misty's original/reconstructed action_script as the authentic baseline
(no descriptor -- matches how Misty is treated everywhere else in this
line of work), and freshly generate Quori and NAO variants through their
respective Robot Descriptors. This is authoring-time generation, run once
and reviewed/locked, not wired live -- distinct from the integrated
generate-and-execute pipeline in behavior_generator/behavior_gen.py.

Also flags known coordination violations so they can be checked without
re-reading every script by hand:
  - Quori: LookInDirection and PointAt co-occurring in the same script
    (the descriptor says not to combine these), and any TiltHead use.
  - NAO: any TiltHead use (ordering conflicts between SetEyes and
    LookInDirection/PointAt are a softer, order-dependent issue, not a
    hard violation, and are left for manual spot-checking instead).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "behavior_generator"))
from behavior_gen import get_gemini_actions, validate_script  # noqa: E402

FALLBACK_TEXT = "I'm sorry, I'm having trouble thinking right now."


def is_fallback(script):
    return (len(script) == 1 and script[0].get("name") == "SayText"
            and script[0].get("args", [None])[0] == FALLBACK_TEXT)


def generate_with_retry(intent, robot, max_attempts=6):
    delay = 8.0
    generated = []
    for attempt in range(max_attempts):
        generated = validate_script(get_gemini_actions(intent, robot=robot))
        if not is_fallback(generated):
            return generated, attempt
        print(f"    fallback hit ({robot}, attempt {attempt+1}/{max_attempts}), "
              f"backing off {delay:.0f}s", file=sys.stderr)
        time.sleep(delay)
        delay = min(delay * 2, 30.0)
    return generated, max_attempts


def quori_violation(script):
    names = [a["name"] for a in script]
    combined = "LookInDirection" in names and "PointAt" in names
    tilt = "TiltHead" in names
    return combined, tilt


def nao_tilt_violation(script):
    return any(a["name"] == "TiltHead" for a in script)


def main():
    corpus = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus.json")))

    library = []
    for i, entry in enumerate(corpus):
        label = entry["label"]
        intent = entry["intent"]
        print(f"[{i+1}/{len(corpus)}] {label}", file=sys.stderr)

        quori_script, quori_retries = generate_with_retry(intent, "quori")
        time.sleep(5.0)
        nao_script, nao_retries = generate_with_retry(intent, "nao")
        time.sleep(5.0)

        combined_viol, quori_tilt = quori_violation(quori_script)
        library.append({
            "label": label,
            "intent": intent,
            "misty": entry["action_script"],
            "quori": quori_script,
            "nao": nao_script,
            "quori_look_point_violation": combined_viol,
            "quori_tilt_violation": quori_tilt,
            "nao_tilt_violation": nao_tilt_violation(nao_script),
            "quori_retries": quori_retries,
            "nao_retries": nao_retries,
        })

        # checkpoint after every entry so a crash/timeout doesn't lose progress
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "teleop_panel", "teleop_library.json"), "w") as f:
            json.dump(library, f, indent=2)

    n = len(library)
    n_lp = sum(1 for e in library if e["quori_look_point_violation"])
    n_qt = sum(1 for e in library if e["quori_tilt_violation"])
    n_nt = sum(1 for e in library if e["nao_tilt_violation"])
    print(f"\nN = {n}")
    print(f"Quori LookInDirection+PointAt co-occurrence violations: {n_lp}/{n}")
    print(f"Quori TiltHead violations: {n_qt}/{n}")
    print(f"NAO TiltHead violations: {n_nt}/{n}")
    if n_lp:
        print("Quori look+point violations in:", [e["label"] for e in library if e["quori_look_point_violation"]])
    if n_qt:
        print("Quori TiltHead violations in:", [e["label"] for e in library if e["quori_tilt_violation"]])
    if n_nt:
        print("NAO TiltHead violations in:", [e["label"] for e in library if e["nao_tilt_violation"]])


if __name__ == "__main__":
    main()
