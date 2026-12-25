"""Mass local tests: our AI against itself, level 301, random kits and stat profiles.

Usage: python3 test/mass/mass.py <generator folder> <out folder> <sessions> [fights per session] [workers] [first session] [mode]
Modes: "mixed" (default: half exact mirrors, half a different profile and kit per side) or
"profiles" (always two different profiles, one kit shared by both sides, both drawn anew each session).
Needs Java 25 (javac too): BatchMain.java is compiled against generator.jar on the first run and runs
many fights in one JVM per worker (about 0.6 s per fight with 4 workers).
Each session draws one configuration (a profile and a kit per side; half the sessions are exact mirrors)
and runs it on N seeds. One JSON line per fight goes to <out>/fights.jsonl, one per session to sessions.jsonl.
"""
import json, os, random, shutil, subprocess, sys, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from queue import Queue

FREE = Queue()

GEN, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
SESSIONS = int(sys.argv[3])
N = int(sys.argv[4]) if len(sys.argv) > 4 else 10
WORKERS = int(sys.argv[5]) if len(sys.argv) > 5 else 4
FIRST = int(sys.argv[6]) if len(sys.argv) > 6 else 0
MODE = sys.argv[7] if len(sys.argv) > 7 else "mixed"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOSS_CHIPS = {415, 417, 418, 419, 425}
WEAPONS = json.load(open(f"{GEN}/data/weapons.json"))
CHIPS = {int(k): v for k, v in json.load(open(f"{GEN}/data/chips.json")).items() if int(k) not in BOSS_CHIPS}
WEAPON_NAME = {v["template"]: v["name"] for v in WEAPONS.values()}
CHIP_NAME = {v["template"]: v["name"] for v in CHIPS.values()}
WEAPON_COST = {v["template"]: v["cost"] for v in WEAPONS.values()}
CHIP_COST = {v["template"]: v["cost"] for v in json.load(open(f"{GEN}/data/chips.json")).values()}
ATTACK_CHIPS = sorted(k for k, v in CHIPS.items() if any(e["id"] in (1, 13) for e in v["effects"]))
OTHER_CHIPS = sorted(k for k in CHIPS if k not in ATTACK_CHIPS)
BASE = dict(level=301, frequency=100, cores=10, ram=10)
PROFILES = {  # same rough power budget, different shapes
	"balanced": dict(life=3000, strength=400, wisdom=200, resistance=100, agility=100, science=200, magic=0, tp=16, mp=5),
	"strength": dict(life=3000, strength=650, wisdom=100, resistance=100, agility=100, science=100, magic=0, tp=16, mp=5),
	"magic": dict(life=3000, strength=150, wisdom=150, resistance=100, agility=100, science=100, magic=600, tp=16, mp=5),
	"science": dict(life=2800, strength=250, wisdom=150, resistance=100, agility=100, science=550, magic=100, tp=16, mp=5),
	"tank": dict(life=4200, strength=300, wisdom=200, resistance=250, agility=50, science=100, magic=0, tp=15, mp=4),
	"wisdom": dict(life=2800, strength=300, wisdom=550, resistance=100, agility=100, science=100, magic=0, tp=16, mp=5),
	"agility": dict(life=2800, strength=400, wisdom=100, resistance=50, agility=450, science=100, magic=0, tp=16, mp=5),
	"mobile": dict(life=2700, strength=400, wisdom=150, resistance=100, agility=100, science=150, magic=0, tp=14, mp=8),
	"heavy_tp": dict(life=2700, strength=400, wisdom=150, resistance=100, agility=100, science=150, magic=0, tp=20, mp=3),
	"resistance": dict(life=3000, strength=350, wisdom=150, resistance=350, agility=50, science=100, magic=0, tp=15, mp=5),
	"tp_mid": dict(life=2700, strength=400, wisdom=150, resistance=100, agility=100, science=100, magic=0, tp=18, mp=4),
	"healer": dict(life=2900, strength=250, wisdom=400, resistance=100, agility=50, science=300, magic=0, tp=16, mp=5),
}
OLD_PROFILES = ["agility", "balanced", "heavy_tp", "magic", "mobile", "science", "strength", "tank", "wisdom"]


def kit(rng):
	weapons = rng.sample(sorted(v["item"] for v in WEAPONS.values()), rng.choice((2, 3, 4)))
	chips = rng.sample(ATTACK_CHIPS, rng.choice((2, 3, 4)))
	chips += rng.sample(OTHER_CHIPS, 10 - len(chips))
	return dict(weapons=weapons, chips=chips)


def side(rng):
	name = rng.choice(OLD_PROFILES)  # the "mixed" mode keeps the first wave's draws (replayable)
	return dict(profile=name, **kit(rng))


def config(session):
	rng = random.Random(session * 104729 + 1)
	if MODE == "profiles":
		shared = kit(rng)
		a_profile, b_profile = rng.sample(sorted(PROFILES), 2)
		return dict(session=session, mirror=False, sides=[dict(profile=a_profile, **shared), dict(profile=b_profile, **shared)])
	a = side(rng)
	b = dict(a) if session % 2 == 0 else side(rng)
	return dict(session=session, mirror=session % 2 == 0, sides=[a, b])


def scenario(cfg, seed, ai):
	entities = []
	for i, s in enumerate(cfg["sides"]):
		e = dict(id=i + 1, ai=ai, name="AB"[i], type=1, farmer=i + 1, team=i + 1, **BASE, **PROFILES[s["profile"]])
		e.update(weapons=s["weapons"], chips=s["chips"])
		entities.append([e])
	return dict(farmers=[dict(id=1, name="A", country="fr"), dict(id=2, name="B", country="fr")],
		teams=[dict(id=1, name="A"), dict(id=2, name="B")], entities=entities,
		random_seed=seed, max_turns=64, max_operations_per_entity=20000000)


def analyse(d):
	f = d["fight"]
	ids = sorted(l["id"] for l in f["leeks"])  # generator ids: 0 = side A, 1 = side B, then summons (the list follows turn order)
	life = {l["id"]: l["life"] for l in f["leeks"]}
	dealt, healed, used = Counter(), Counter(), {i: Counter() for i in ids}
	first_damage_turn, turn, current, weapon = None, 0, None, {i: None for i in ids}
	# per leek, one [TP spent, TP available, MP spent, MP available, items used] entry per turn it played
	turns = {i: [] for i in ids}
	tp_spent = mp_spent = items = 0
	for a in f["actions"]:
		t = a[0]
		if t == 6:
			turn = a[1]
		elif t == 7:
			current = a[1]
			tp_spent = mp_spent = items = 0
		elif t == 8:
			if a[1] in turns:
				turns[a[1]].append([tp_spent, a[2], mp_spent, a[3], items])  # END_TURN carries the leek's total TP/MP (used ones are already reset)
		elif t == 10:
			mp_spent += len(a[3])
		elif t == 13:
			weapon[current] = a[1]
			tp_spent += 1
		elif t == 16:
			used[current][WEAPON_NAME.get(weapon[current], weapon[current])] += 1
			tp_spent += WEAPON_COST.get(weapon[current], 0)
			items += 1
		elif t == 12:
			used[current][CHIP_NAME.get(a[1], a[1])] += 1
			tp_spent += CHIP_COST.get(a[1], 0)
			items += 1
		elif t in (101, 107, 108, 109, 110):
			life[a[1]] -= a[2]
			if first_damage_turn is None:
				first_damage_turn = turn
			src = current if a[1] != current else next(i for i in ids if i != a[1])
			if src != a[1]:
				dealt[src] += a[2]
		elif t == 103:
			healed[current] += a[2]
	logs, estimate = 0, Counter()
	for per_leek in d["logs"].values():
		for entries in per_leek.values():
			for e in entries:
				msg = e[2] if len(e) > 2 and isinstance(e[2], str) else ""
				if msg.startswith("ESTIMATE "):
					w = msg.split()
					if "hits" in w:
						j = w.index("hits")
						estimate["pred"] += float(w[j + 1]); estimate["real"] += float(w[j + 2])
				else:
					logs += 1
	ops = f.get("ops", {})
	return dict(winner=d["winner"], turns=d["duration"], first_damage_turn=first_damage_turn,
		dealt=[dealt[i] for i in ids], healed=[healed[i] for i in ids],
		used=[dict(used[i]) for i in ids], turn_tp=[turns[i] for i in ids], logs=logs, ops=[ops.get(str(i), 0) for i in ids], est=dict(estimate))


def run_fight(job):
	cfg, seed = job
	work, proc = FREE.get()  # one AI copy and one generator JVM per worker
	try:
		return fight(cfg, seed, f"{os.path.basename(work)}/Main", work, proc)
	finally:
		FREE.put((work, proc))


def fight(cfg, seed, ai, work, proc):
	path = os.path.join(work, f"s{cfg['session']}_{seed}.json")
	out_path = path + ".out"
	json.dump(scenario(cfg, seed, ai), open(path, "w"))
	proc.stdin.write(f"{path} {out_path}\n")
	proc.stdin.flush()
	proc.stdout.readline()
	stdout = open(out_path).read()
	os.remove(path)
	os.remove(out_path)
	try:
		d = json.JSONDecoder().raw_decode(stdout[stdout.index("{"):])[0]
	except ValueError:
		return dict(session=cfg["session"], seed=seed, crash=stdout[-500:])
	res = dict(session=cfg["session"], seed=seed, **analyse(d))
	if res["logs"]:  # keep the first error messages
		res["log_samples"] = [str(e)[:300] for t in d["logs"].values() for es in t.values() for e in es
			if not (len(e) > 2 and isinstance(e[2], str) and e[2].startswith("ESTIMATE "))][:3]
	return res


def main():
	os.makedirs(OUT, exist_ok=True)
	here = os.path.dirname(os.path.abspath(__file__))
	if not os.path.exists(f"{here}/com/leekwars/BatchMain.class"):
		subprocess.run(["javac", "-cp", f"{GEN}/generator.jar", f"{here}/com/leekwars/BatchMain.java"], check=True)
	works, procs = [], []
	for _ in range(WORKERS):
		work = f"{GEN}/.mass-{os.getpid()}-{len(works)}"
		os.makedirs(work)
		works.append(work)
		for f in os.listdir(f"{ROOT}/ai"):
			shutil.copy(f"{ROOT}/ai/{f}", work)
		p = f"{work}/FightLog"       # no log nor mark over thousands of fights
		text = open(p).read().replace("static ENABLED = true", "static ENABLED = false")
		open(p, "w").write(text)
		if os.environ.get("ESTIMATE", "1") == "1":
			p = f"{work}/Brain"
			text = open(p).read().replace("static ESTIMATE_LOG = false", "static ESTIMATE_LOG = true")
			open(p, "w").write(text)
		# BatchMain (test/mass/BatchMain.java, compiled next to this script) runs many fights in one JVM
		proc = subprocess.Popen(["java", "-cp", f"{GEN}/generator.jar:{os.path.dirname(os.path.abspath(__file__))}",
			"com.leekwars.BatchMain"], cwd=GEN, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
		procs.append(proc)
		FREE.put((work, proc))
	fights, sessions = open(f"{OUT}/fights.jsonl", "a"), open(f"{OUT}/sessions.jsonl", "a")
	try:
		with ThreadPoolExecutor(WORKERS) as pool:
			for s in range(FIRST, FIRST + SESSIONS):
				cfg = config(s)
				jobs = [(cfg, (s * 1000 + k) * 7919 % 1000003 + 1) for k in range(N)]
				results = list(pool.map(run_fight, jobs))
				for r in results:
					fights.write(json.dumps(r) + "\n")
				win = Counter(r.get("winner", "crash") for r in results)
				cfg["result"] = {"A": win[0], "B": win[1], "draw": win[-1], "crash": win["crash"]}
				sessions.write(json.dumps(cfg) + "\n")
				fights.flush(); sessions.flush()
				print(s, cfg["sides"][0]["profile"], cfg["sides"][1]["profile"], cfg["result"], flush=True)
	finally:
		for proc in procs:
			proc.stdin.close()
			proc.wait()
		for work in works:
			shutil.rmtree(work)


main()
