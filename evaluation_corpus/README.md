# Evaluation corpus

`corpus.json` — 100 entries reconstructed from a prior hand-authored Misty
teleop/authoring interface (a .NET Misty skill's browser control panel,
predating the SADL/`social_robot_interfaces` formalization). Built for
comparing LLM-generated behaviors against a real, previously-deployed corpus,
and for exercising all three robot backends against real (not invented)
behaviors.

Each entry has: `label`, `intent` (a natural-language prompt inferred from
the button's label/content/category — **not original data**, written to
support generating a comparable script from scratch), `action_script` (the
SADL action list), and provenance flags (`reconstructed`,
`has_template_vars`, `fixes_applied`, `random_bank_resolved_to_first_option`,
`instantiation`/`template_parent`).

## Pipeline (run in order; each stage's output feeds the next)

Steps 1–4 record how `corpus.json` was built. They start from the original
control-panel page (`testcenter.html`), which isn't included in this repo,
so they can only be rerun by someone who has it: put it in this folder (or
pass its path to `parse_testcenter.py`) and run the scripts from anywhere.
The intermediate files (`testcenter_parsed.json`, `corpus_canonical.json`)
are written next to the scripts, and step 4 writes `corpus_rebuilt.json`
rather than overwriting the published `corpus.json`.

1. `parse_testcenter.py` — parses every `onclick` handler out of the source
   HTML, extracting JSON action scripts and flagging raw (non-SADL) arm API
   calls and template variables.
2. `build_corpus.py` — assembles the canonical per-behavior corpus: fixes
   the one typo found in the original (`SetEyes(["confu"])` → `["confused"]`
   in "Mistake"), and replaces the 14 behaviors that used raw
   `raiseArms`/`lowerArms`/`pointAt` HTTP calls (arm control predates
   `PointAt` as a SADL action) with a hand-reconstructed `PointAt`-based
   equivalent, preserving the original sequencing/timing as closely as
   possible.
3. `intents.json` + merge step — a natural-language intent per behavior,
   written by inference from the label/speech/category, not recovered from
   the original system (which was manually button-triggered by a
   puppeteer, not natural-language-prompted).
4. `instantiate.py` — resolves the 26 templated behaviors: 7 random-phrase
   banks (resolved to their first listed option — the others are equally
   valid, just not what's in this file) and 19 object/location-parameterized
   ones, each instantiated twice (`set_A_yellow_square`,
   `set_B_red_triangle`), producing the final 100-entry corpus.
5. `run_corpus.py` — drives every entry's action script through a live
   controller node's `/social_robot/*` services and reports pass/fail.
   Confirmed 100/100 against `misty_social`'s new `print` (dry-run)
   backend.

## Reconstruction calls worth double-checking against memory of the original
- **"Rotate x [dir]"**: the original used a partial numeric arm position
  (30°) with no equivalent in the qualitative `PointAt` vocabulary —
  approximated as `"down"`. Also, the original's `raiseArms`/`lowerArms`
  functions each apply a left/right translation internally, and this
  specific button passes an *already-translated* value into the second
  call, so for `direct="left"` the reconstructed script moves the **right**
  arm down and the **left** arm up (traced and verified against actual
  Misty joint output, not assumed). The pause between the tilt finishing
  and the arms starting to move was originally 700ms (derived from the
  source's independent `setTimeout` timings) — **confirmed too long on
  real Misty hardware** and trimmed to 300ms. The trailing 1800ms pause
  at the very end (also a duration-preservation leftover, with nothing
  following it) was **removed entirely** for the same reason.
- **"Wave"**: reconstructed as a single raise-hold-lower on the left arm,
  matching what this file actually implemented — simpler than the
  alternating gesture in the current `example_action_scripts/wave.json`.
- Several reconstructed entries (Encourage, Almost done, Finished) never
  lower the raised arm afterward in the original — preserved as-is rather
  than "fixed," since that may have been intentional (holding a pose) or an
  oversight in the original; flagged here either way.

## Nonverbal entries
7 of the corpus entries have no `SayText` in Misty's original/reconstructed
`action_script` (`Arms up`, `Arms down`, `Arms point`, `Wave`,
`Looking Around`, `DefaultCenter`, `DefaultDown`). The first pass of Quori/NAO
generation added speech to 5 of these 7 anyway, since nothing in the intent
text told Gemini otherwise. Fixed by appending "Do this nonverbally -- no
speech, no SayText at all." to these 7 entries' `intent` field (in
`intents.json`, `corpus.json`, and `../teleop_panel/teleop_library.json`) and regenerating
just their Quori/NAO scripts. At the time of this fix the corpus was 93
entries (jokes excluded, see below) -- the other 86 of those were untouched.
`generate_teleop_library.py` itself wasn't changed; the fix lives in the
intent text it's given, consistent with how every other per-entry
instruction in this corpus is expressed.

## Joke behaviors
`intents.json` includes 7 joke entries (`Joke`, `Music`, `Heavy metal`,
`Coffee`, `Wired`, `ShoeStore`, `Rebooted`) that were originally excluded
from `corpus.json` via `build_corpus.py`'s `NOT_PART_OF_EXPERIMENT` set --
per the study author, they were added to the original interface afterward
just to play with, not part of the original experiment. Re-included
2026-10-01; `corpus.json` is now 100 entries (93 + 7 jokes). If you want the
original 93-entry experimental corpus only, re-add the exclusion set in
`build_corpus.py` and rerun `build_corpus.py` then `instantiate.py`.

## Status
- `run_corpus.py corpus.json` against `misty_social`'s `print` backend:
  **100/100 entries executed with all actions succeeding** (reconfirmed
  2026-10-01 against the current 100-entry corpus, including jokes).
- Quori and NAO now both have `print` (dry-run) backends too
  (`quori_social/quori_social/print_quori.py`,
  `nao_social/nao_control/print_nao.py`), so the same validation can be
  run against either with no hardware/simulator.
- `fidelity_comparison.py` (no robot descriptor -- generic Gemini generation
  vs. Misty's gold `action_script`, same edit-distance approach as prior
  ablations) has been run; results are in `fidelity_results.json`. N=93
  (predates the jokes being re-added, and -- since it passes `robot=None`
  -- unaffected by today's nao.txt/quori.txt descriptor changes either way):
  mean similarity (action names only) = 0.380, mean similarity (names +
  arguments) = 0.164, 0 entries still fallback-only after retries. Rerun
  against the current 100-entry `corpus.json` if you want the 7 jokes
  included in this metric too.
- Both `fidelity_results.json` and `../teleop_panel/teleop_library.json`
  were generated before the system prompt in
  `behavior_generator/behavior_gen.py` changed from "You are a social robot
  named Misty" to "You are a social robot". Rerunning either script with
  the current prompt may give somewhat different scripts and scores.
