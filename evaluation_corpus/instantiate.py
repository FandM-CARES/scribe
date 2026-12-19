import json, copy, re
import os

HERE = os.path.dirname(os.path.abspath(__file__))

corpus = json.load(open(os.path.join(HERE, "corpus_canonical.json")))
intents = json.load(open(os.path.join(HERE, "intents.json")))
for e in corpus:
    e["intent"] = intents[e["label"]]

translate_direct = {"right": "left", "left": "right", "upside down": "up", "both": "both"}
translate_loc = {
    "lowerLeft": "bottom left", "lowerRight": "bottom right", "upperRight": "top right",
    "upperLeft": "top left", "center": "middle", "up": "up", "right": "right",
    "left": "left", "down": "down",
}

random_bank = {
    "agree": ["Yes", "Yep", "Thats right"],
    "disagree": ["I dont think so", "Not quite"],
    "good": ["Good job", "That looks good", "Nice job"],
    "empty": ["I see !", "Ok"],
    "pos_empty": ["Cooooool", "Wow", "Good"],
    "positivee": ["I believe in you", "You are doing great", "You got this !!"],
    "confirmation": ["How is it going sew far?", "What are we building here again?"],
}

INSTANTIATION_SETS = [
    {
        "name": "set_A_yellow_square",
        "Xcolor": "yellow", "Xshape": "square",
        "Ycolor": "blue", "Yshape": "small triangle",
        "direct": "left",
        "loc_input": "upperLeft",
    },
    {
        "name": "set_B_red_triangle",
        "Xcolor": "red", "Xshape": "medium triangle",
        "Ycolor": "purple", "Yshape": "piece",
        "direct": "right",
        "loc_input": "lowerRight",
    },
]

def resolve_random_banks(s):
    for name, options in random_bank.items():
        s = re.sub(r"<" + re.escape(name) + r"\[[^>]*\]>", options[0], s)
    return s

def fill_text(v, iset):
    direct = iset["direct"]
    direct_arm = translate_direct[direct]              # arm that goes DOWN (partial)
    mirror_arm = translate_direct[direct_arm]           # arm that goes UP
    loc_input = iset["loc_input"]
    moveloc = loc_input
    loc = translate_loc[loc_input]

    v = v.replace("<Xcolor>", iset["Xcolor"]).replace("<Xshape>", iset["Xshape"])
    v = v.replace("<Ycolor>", iset["Ycolor"]).replace("<Yshape>", iset["Yshape"])
    v = v.replace("<direct_arm>", direct_arm).replace("<mirror_arm>", mirror_arm)
    v = v.replace("<direct>", direct)
    v = v.replace("<moveloc>", moveloc).replace("<loc>", loc)
    v = resolve_random_banks(v)
    return v

def fill(entry_script, iset):
    out = []
    for a in entry_script:
        a = copy.deepcopy(a)
        new_args = []
        for arg in a["args"]:
            if not isinstance(arg, str):
                new_args.append(arg)
                continue
            new_args.append(fill_text(arg, iset))
        a["args"] = new_args
        out.append(a)
    return out

final_corpus = []
for entry in corpus:
    script = entry["action_script"]
    script_str = json.dumps(script)
    # resolve random-phrase-bank placeholders even for non-templated-labeled entries
    if re.search(r"<[a-zA-Z_]+\[[^>]*\]>", script_str):
        resolved = json.loads(resolve_random_banks(script_str))
        e2 = dict(entry)
        e2["action_script"] = resolved
        e2["random_bank_resolved_to_first_option"] = True
        entry = e2
        script = resolved
        script_str = json.dumps(script)

    if entry["has_template_vars"] and ("<Xcolor>" in script_str or "<direct" in script_str
                                        or "<loc>" in script_str or "<moveloc>" in script_str
                                        or "<Ycolor>" in script_str):
        for iset in INSTANTIATION_SETS:
            e2 = dict(entry)
            e2["label"] = f'{entry["label"]} [{iset["name"]}]'
            e2["action_script"] = fill(script, iset)
            e2["intent"] = fill_text(entry["intent"], iset)
            e2["instantiation"] = iset["name"]
            e2["template_parent"] = entry["label"]
            final_corpus.append(e2)
    else:
        final_corpus.append(entry)

print(f"Final corpus size (after 2x instantiation of param-templates): {len(final_corpus)}")
with open(os.path.join(HERE, "corpus_rebuilt.json"), "w") as f:
    json.dump(final_corpus, f, indent=2)

# sanity spot-check
for e in final_corpus:
    if e["label"].startswith("Rotate x [dir] ["):
        print(json.dumps(e, indent=2))
