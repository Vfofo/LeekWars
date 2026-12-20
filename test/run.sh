#!/bin/sh
# Local check of the AI with the Leek Wars fight generator (github.com/leek-wars/leek-wars-generator).
# Usage: sh test/run.sh <generator folder> [opponent] [fights] [scenario]
#   <generator folder> holds generator.jar and data/ (the generator reads data/*.json from its
#   working directory), e.g. "C:/Dev/LeekWars/Sources for Claude/leek-wars-generator".
#   [opponent] = a test AI (test/Expert, test/Basic) (default Expert), [fights] = number of seeds (default 5),
#   [scenario] = fight file in test/ (default 1v1.json; mirror.json = same stats and items on both sides).
# Prints the --analyze result ([] = clean), then one line per fight: seed, winner, turns, life left,
# total operations per leek, runtime log count, and the win count. Brain.ESTIMATE_LOG is switched on in the
# scratch copy: the summary compares what our AI predicted for its actions with what happened.
# The AI files have no extension, like in the Leek Wars editor: include("Grid") resolves to the file
# named exactly "Grid". They are copied to a scratch folder inside the generator (removed afterwards).
set -eu
GEN=$(cd "$1" && pwd)
OPP=${2:-Expert}
N=${3:-5}
SCENARIO=${4:-1v1.json}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TMP="$GEN/.ai-test-$$"
mkdir "$TMP"
trap 'rm -rf "$TMP"' EXIT
cp "$ROOT"/ai/* "$TMP"
sed -i 's/static ESTIMATE_LOG = false/static ESTIMATE_LOG = true/' "$TMP/Brain"
for f in "$ROOT"/test/*; do [ -f "$f" ] || continue; case "$f" in *.*) ;; *) cp "$f" "$TMP" ;; esac; done   # test AIs: no extension
D=$(basename "$TMP")
cd "$GEN"
java -jar generator.jar --analyze "$D/Main"
java -jar generator.jar --analyze "$D/$OPP"
for SEED in $(seq 1 "$N"); do
	sed -e "s/\"SEED\"/$((SEED * 7919))/" -e "s#AI_DIR/#$D/#g" -e "s/OPPONENT/$OPP/g" "$ROOT/test/$SCENARIO" > "$TMP/fight.json"
	java -jar generator.jar "$TMP/fight.json" > "$TMP/out$SEED.json"
done
python3 "$ROOT/test/summary.py" "$GEN" "$TMP"/out*.json
cp "$TMP"/out*.json "${KEEP:-$TMP}" 2>/dev/null || true
