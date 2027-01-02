"""Fennel King fights with the imitated Graal (BossMain.java), and what happened to the crystals.

Usage: python3 test/boss/run.py <generator folder> [fights] [kit] [first fight]
Fight 1 is the real layout of fight 56959772 (4 leeks, 8 Fennels), the others place the Graal and the
crystals at random (fight 0: real layout, crystals already aligned). kit: "real" (default), "grapple" (everyone has the grapple) or "both" (grapple
and boxing glove). Prints per fight: turn of the alignment, crystals destroyed by us, winner.
Needs Java 25 in the PATH; KEEP=<folder> keeps the fights, AI=<folder> plays another copy of ai/,
FARTHEST=<cells> is how far from the Graal the random crystals start at most.
"""
import glob, json, os, random, shutil, subprocess, sys
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(os.path.dirname(here))
gen = os.path.abspath(sys.argv[1])
fights = int(sys.argv[2]) if len(sys.argv) > 2 else 5
kit = sys.argv[3] if len(sys.argv) > 3 else "real"
first = int(sys.argv[4]) if len(sys.argv) > 4 else 1
GRAPPLE, GLOVE = 162, 163
GRAAL = 4
PUZZLE_SKINS = (4, 5, 6, 7, 8)     # Graal and crystals
FARTHEST_CRYSTAL = int(os.environ.get("FARTHEST", 13))   # from the Graal: 13 in the only real fight seen, FARTHEST=99 for any distance
ALIGNED_CELLS = {5: 119, 6: 85, 7: 120, 8: 84}
work = f"{gen}/.boss-{os.getpid()}"
ai = os.path.basename(work)
os.makedirs(work)
for f in glob.glob(os.environ.get("AI", f"{root}/ai") + "/*") + [f"{here}/Graal", f"{here}/Crystal", f"{root}/test/Expert"]:
    shutil.copy(f, work)
brain = open(f"{work}/Brain").read()
open(f"{work}/Brain", "w").write(brain.replace("static ESTIMATE_LOG = false", "static ESTIMATE_LOG = true"))
if not os.path.exists("/tmp/boss-classes/com/leekwars/BossMain.class") or \
        os.path.getmtime("/tmp/boss-classes/com/leekwars/BossMain.class") < os.path.getmtime(f"{here}/com/leekwars/BossMain.java"):
    subprocess.run(["javac", "-cp", f"{gen}/generator.jar", "-d", "/tmp/boss-classes", f"{here}/com/leekwars/BossMain.java"], check=True)


def scenario(number):
    s = json.loads(open(f"{here}/fennel_king.json").read().replace("AI_DIR", ai))
    s["random_seed"] = number * 7919
    rng = random.Random(number)
    if number == 0:
        for e in s["entities"][1]:
            e["cell"] = ALIGNED_CELLS.get(s["mob_skins"][str(e["id"])], e["cell"])
    elif number > 1:
        place_puzzle(s, rng)
    for leek in s["entities"][0]:
        if kit in ("grapple", "both") and GRAPPLE not in leek["chips"]:
            leek["chips"].append(GRAPPLE)
        if kit == "both" and GLOVE not in leek["chips"]:
            leek["chips"].append(GLOVE)
    return s


def distance(cell_a, cell_b):
    def coordinates(cell):
        y = cell // 35 - cell % 35 % 18
        return (cell - 17 * y) // 18, y
    (xa, ya), (xb, yb) = coordinates(cell_a), coordinates(cell_b)
    return abs(xa - xb) + abs(ya - yb)


def place_puzzle(s, rng):
    """Graal on a random cell among "puzzle_cells" (free, with four free neighbours), crystals on others as far as in the real fight at most."""
    graal = rng.choice(s["puzzle_cells"])
    cells = rng.sample([c for c in s["puzzle_cells"] if 0 < distance(c, graal) <= FARTHEST_CRYSTAL], 4)
    for e in s["entities"][1]:
        skin = s["mob_skins"][str(e["id"])]
        if skin in PUZZLE_SKINS:
            e["cell"] = graal if skin == GRAAL else cells.pop()


lines = ""
for number in range(first, first + fights):
    json.dump(scenario(number), open(f"{work}/fight{number}.json", "w"))
    lines += f"{ai}/fight{number}.json {ai}/out{number}.out\n"
env = {k: v for k, v in os.environ.items() if k != "JAVA_TOOL_OPTIONS"}
run = subprocess.run(["java", "--add-exports", "java.base/jdk.internal.vm=ALL-UNNAMED", "-cp", "/tmp/boss-classes:generator.jar", "com.leekwars.BossMain"],
                     cwd=gen, input=lines, text=True, env=env, capture_output=True)
if run.stderr.strip():
    print(run.stderr[-1500:])
wins = 0
for number in range(first, first + fights):
    try:
        d = json.load(open(f"{work}/out{number}.out"))
    except OSError:
        continue
    leeks = {l["id"]: l for l in d["fight"]["leeks"]}
    turn, current, aligned = 1, None, None
    destroyed, dead = [], []
    on_invincible = 0
    for a in d["fight"]["actions"]:
        if a[0] == 6:
            turn = a[1]
        elif a[0] == 7:
            current = a[1]
        elif a[0] == 5:
            name = leeks[a[1]]["name"] if a[1] in leeks else "?"
            if name == "graal":
                aligned = turn
            elif "crystal" in name and aligned is None:
                destroyed.append(f"{name} (turn {turn}, by {leeks[current]['name']})")
            elif name.startswith("Leek"):
                dead.append(f"{name} turn {turn}")
    errors = Counter()
    most_ops = 0
    for per_turn in d["logs"].values():
        for entries in per_turn.values():
            for e in entries:
                if e[1] == 1 and "ESTIMATE" in str(e[2]) and " ops " in e[2]:
                    most_ops = max(most_ops, float(e[2].split(" ops ")[1].split()[0]) / leeks[e[0]]["cores"])
                if e[1] not in (1, 4, 5, 9) and len(e) > 2:
                    errors[str(e[2])[:80]] += 1
    wins += d["winner"] == 0
    print(f"fight {number}: {'aligned on turn %s' % aligned if aligned else 'NOT aligned'}, winner {d['winner']}, {turn} turns,"
          f" crystals destroyed {destroyed}, leeks dead {dead}, most operations in a turn {most_ops / 10000:.0f} % of the limit, runtime logs {dict(errors)}")
print("wins", wins, "/", fights)
if os.environ.get("KEEP"):
    os.makedirs(os.environ["KEEP"], exist_ok=True)
    for f in glob.glob(f"{work}/*.out") + glob.glob(f"{work}/*.json"):
        shutil.copy(f, os.environ["KEEP"])
shutil.rmtree(work)
