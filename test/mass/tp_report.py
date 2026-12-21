"""TP and MP use per turn in a mass test folder (needs per-turn data: mass.py from wave 2 on).

Usage: python3 test/mass/tp_report.py <generator folder> <out folder>
Prints markdown tables: TP used / available per leek turn, share of turns with no item used, MP used / available,
overall and split by fight result, turn number, profile, number of attack items and longest attack range of the kit.
"""
import json, sys
from collections import Counter, defaultdict

GEN, OUT = sys.argv[1], sys.argv[2]
CHIPS = json.load(open(f"{GEN}/data/chips.json"))
WEAPON_BY_ITEM = {v["item"]: v for v in json.load(open(f"{GEN}/data/weapons.json")).values()}
FIGHTS = [json.loads(line) for line in open(f"{OUT}/fights.jsonl")]
SESSIONS = {s["session"]: s for s in map(json.loads, open(f"{OUT}/sessions.jsonl"))}
HEADER = "| {} | TP used / turn | TP available | share used | turns with no item | MP used / available |\n|---|---|---|---|---|---|"


def new_total():
	return [0, 0, 0, 0, 0, 0]  # turns, TP used, TP available, MP used, MP available, turns with no item


def add(total, turn):
	used_tp, total_tp, used_mp, total_mp, items = turn
	for k, v in enumerate((1, used_tp, total_tp, used_mp, total_mp, items == 0)):
		total[k] += v


def row(name, t):
	return f"| {name} | {t[1] / t[0]:.1f} | {t[2] / t[0]:.1f} | {t[1] / t[2]:.0%} | {t[5] / t[0]:.0%} | {t[3] / t[0]:.1f} / {t[4] / t[0]:.1f} |"


def is_attack(effects):
	return any(e["id"] in (1, 13) for e in effects)  # damage or poison


def turn_bucket(k):
	for limit, name in ((3, "1-3"), (6, "4-6"), (10, "7-10"), (20, "11-20"), (40, "21-40")):
		if k < limit:
			return name
	return "41-64"


def range_bucket(r):
	return "<=4" if r <= 4 else "5-7" if r <= 7 else "8-10" if r <= 10 else "11+"


tables = {name: defaultdict(new_total) for name in ("all", "result", "turn", "profile", "attack items", "longest range")}
results = defaultdict(Counter)
for f in FIGHTS:
	if "turn_tp" not in f:
		continue
	session = SESSIONS[f["session"]]
	for side in range(2):
		kit = session["sides"][side]
		attack_chips = [CHIPS[str(c)] for c in kit["chips"] if is_attack(CHIPS[str(c)]["effects"])]
		attack_weapons = [WEAPON_BY_ITEM[w] for w in kit["weapons"] if is_attack(WEAPON_BY_ITEM[w]["effects"])]
		longest = max([i["max_range"] for i in attack_chips + attack_weapons], default=0)
		result = "won" if f["winner"] == side else "draw" if f["winner"] == -1 else "lost"
		results[kit["profile"]][result] += 1
		keys = {"all": "all leek turns", "result": result, "profile": kit["profile"],
			"attack items": len(attack_chips) + len(attack_weapons), "longest range": range_bucket(longest)}
		for k, turn in enumerate(f["turn_tp"][side]):
			for table, key in keys.items():
				add(tables[table][key], turn)
			add(tables["turn"][turn_bucket(k)], turn)

for name, table in tables.items():
	print(f"\n### By {name}\n" + HEADER.format(name))
	if name == "profile":
		order = sorted(table, key=lambda p: -results[p]["won"] / sum(results[p].values()))
		for p in order:
			r = results[p]
			print(row(f"{p} ({r['won']}/{r['lost']}/{r['draw']})", table[p]))
		continue
	order = {"result": ["won", "lost", "draw"], "turn": ["1-3", "4-6", "7-10", "11-20", "21-40", "41-64"],
		"longest range": ["<=4", "5-7", "8-10", "11+"]}.get(name, sorted(table))
	for key in order:
		if key in table:
			print(row(key, table[key]))
