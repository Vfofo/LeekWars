"""Summarise generator outcome files: one line per fight plus what each leek did.

Usage: python3 summary.py <generator folder> out1.json [out2.json ...]
The generator folder is only read for data/chips.json and data/weapons.json (item names).
"""
import json
import sys
from collections import Counter

gen = sys.argv[1]
chips = {v["template"]: v["name"] for v in json.load(open(f"{gen}/data/chips.json")).values()}
weapons = {v["template"]: v["name"] for v in json.load(open(f"{gen}/data/weapons.json")).values()}
DAMAGE = {101, 107, 108, 109, 110}  # life, nova, damage return, life damage, poison
AI_LOG_TYPES = {1, 4, 9}  # debug lines, marks and text marks of the AI (ai/FightLog): not runtime logs
wins = 0
files = sys.argv[2:]
estimate_totals = Counter()  # predicted vs real over all fights (Brain.ESTIMATE_LOG lines)


def estimate_line(estimate):
    """'hits 120 / 118, ...' for every estimate key; 'landings' reads as predicted / right."""
    keys = [k[:-len(" predicted")] for k in estimate if k.endswith(" predicted")]
    return ", ".join(f"{k} {estimate[k + ' predicted']:.0f} / {estimate[k + ' real']:.0f}" for k in keys)
for path in files:
    d = json.load(open(path))
    f = d["fight"]
    names = {l["id"]: l["name"] for l in f["leeks"]}
    life = {l["id"]: l["life"] for l in f["leeks"]}
    dealt = Counter()
    used = {i: Counter() for i in names}
    current = None
    weapon = {i: None for i in names}
    for a in f["actions"]:
        t = a[0]
        if t == 7:
            current = a[1]
        elif t == 13:
            weapon[current] = weapons.get(a[1], a[1])
        elif t == 16:
            used[current][weapon[current]] += 1
        elif t == 12:
            used[current][chips.get(a[1], a[1])] += 1
        elif t in DAMAGE:
            life[a[1]] -= a[2]
            if a[1] != current:
                dealt[current] += a[2]
            elif t == 110 and len(names) == 2:  # poison ticks on the victim's turn: credit the other leek
                dealt[next(i for i in names if i != a[1])] += a[2]
        elif t == 103:
            life[a[1]] += a[2]
    winner = {0: "Claude", 1: "Opponent", -1: "draw"}[d["winner"]]
    wins += d["winner"] == 0
    logs = 0
    estimate = Counter()
    max_values = {}
    for turn in d["logs"].values():
        for entries in turn.values():
            for entry in entries:
                message = entry[2] if len(entry) > 2 and isinstance(entry[2], str) else ""
                if message.startswith("ESTIMATE "):
                    # "key predicted real" triples; single-valued keys (threat, ops) keep their maximum
                    words = message.split()[1:]
                    i = 0
                    while i < len(words):
                        values = []
                        j = i + 1
                        while j < len(words) and words[j].lstrip("-").replace(".", "", 1).isdigit():
                            values.append(float(words[j]))
                            j += 1
                        if len(values) == 2:
                            estimate[words[i] + " predicted"] += values[0]
                            estimate[words[i] + " real"] += values[1]
                        elif len(values) == 1:
                            max_values[words[i]] = max(max_values.get(words[i], 0), values[0])
                        i = j
                elif entry[1] not in AI_LOG_TYPES:
                    logs += 1
    estimate_totals.update(estimate)
    print(f"{path.split('/')[-1]}: winner {winner}, {d['duration']} turns, runtime logs {logs}")
    if estimate:
        print("  our estimates (predicted / real): " + estimate_line(estimate)
              + (f", most ops in one turn {max_values['ops']:.0f}" if "ops" in max_values else ""))
    for i, n in names.items():
        print(f"  {n}: life left {max(0, life[i])}, damage dealt {dealt[i]}, ops {f['ops'].get(str(i))}, used {dict(used[i])}")
print(f"wins {wins}/{len(files)}")
if estimate_totals:
    print("estimates over all fights (predicted / real; landings: predicted / right): " + estimate_line(estimate_totals))
