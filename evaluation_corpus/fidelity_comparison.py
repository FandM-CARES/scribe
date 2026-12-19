#!/usr/bin/env python3
"""Generator-fidelity comparison: for each corpus entry, generate a fresh
action script from its `intent` via the real behavior_generator pipeline, and
compare against the corpus's `action_script` (the reconstructed/original
ground truth) using the same Levenshtein sequence-alignment method used in
prior ablations: 1 - editDistance / max(len1, len2), computed both on
action names only and on name+args.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "behavior_generator"))
from behavior_gen import get_gemini_actions, validate_script  # noqa: E402


def seq_edit_distance(a, b):
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[n][m]


def similarity(a, b):
    if not a and not b:
        return 1.0
    d = seq_edit_distance(a, b)
    return 1 - d / max(len(a), len(b))


def names_only(script):
    return [a["name"] for a in script]


def names_and_args(script):
    return [f'{a["name"]}({",".join(str(x) for x in a.get("args", []))})' for a in script]


FALLBACK_TEXT = "I'm sorry, I'm having trouble thinking right now."


def is_fallback(script):
    return (len(script) == 1 and script[0].get("name") == "SayText"
            and script[0].get("args", [None])[0] == FALLBACK_TEXT)


def generate_with_retry(intent, max_attempts=6):
    delay = 8.0  # gemini-3.1-flash-lite free tier: hard 15 requests/minute
    for attempt in range(max_attempts):
        generated = validate_script(get_gemini_actions(intent, robot=None))
        if not is_fallback(generated):
            return generated, attempt
        print(f"    fallback hit (attempt {attempt+1}/{max_attempts}), "
              f"backing off {delay:.0f}s", file=sys.stderr)
        time.sleep(delay)
        delay = min(delay * 2, 30.0)
    return generated, max_attempts  # give up, return the fallback


def main():
    corpus = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus.json")))

    results = []
    for i, entry in enumerate(corpus):
        label = entry["label"]
        intent = entry["intent"]
        gold = entry["action_script"]
        print(f"[{i+1}/{len(corpus)}] {label}", file=sys.stderr)
        generated, n_retries = generate_with_retry(intent)

        sim_names = similarity(names_only(gold), names_only(generated))
        sim_full = similarity(names_and_args(gold), names_and_args(generated))
        results.append({
            "label": label,
            "intent": intent,
            "gold": gold,
            "generated": generated,
            "sim_names_only": sim_names,
            "sim_names_and_args": sim_full,
            "retries_needed": n_retries,
            "still_fallback": is_fallback(generated),
        })
        time.sleep(4.5)  # free tier sustains ~1 req/4s; stay safely under that

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fidelity_results.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    n = len(results)
    n_still_failed = sum(1 for r in results if r["still_fallback"])
    n_retried = sum(1 for r in results if r["retries_needed"] > 0)
    avg_names = sum(r["sim_names_only"] for r in results) / n
    avg_full = sum(r["sim_names_and_args"] for r in results) / n
    print(f"\nN = {n}")
    print(f"Entries that needed at least one retry: {n_retried}")
    print(f"Entries STILL fallback-only after max retries: {n_still_failed}")
    print(f"Mean similarity (action names only):     {avg_names:.3f}")
    print(f"Mean similarity (names + arguments):     {avg_full:.3f}")
    if n_still_failed:
        print("\nSTILL-FAILED entries (excluded from a clean re-read, included above):")
        for r in results:
            if r["still_fallback"]:
                print(" ", r["label"])

    worst = sorted(results, key=lambda r: r["sim_names_and_args"])[:10]
    print("\n10 lowest-similarity entries (names+args):")
    for r in worst:
        print(f"  {r['sim_names_and_args']:.2f}  {r['label']}"
              f"{' [STILL FALLBACK]' if r['still_fallback'] else ''}")


if __name__ == "__main__":
    main()
