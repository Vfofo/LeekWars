#!/bin/sh
# Local check of the AI with the Leek Wars fight generator (github.com/leek-wars/leek-wars-generator).
# Usage: sh test/run.sh <generator folder> [opponent] [fights]
#   <generator folder> holds generator.jar and data/ (the generator reads data/*.json from its
#   working directory), e.g. "C:/Dev/LeekWars/Sources for Claude/leek-wars-generator".
#   [opponent] = a test/*.leek AI without extension (default Expert), [fights] = number of seeds (default 5).
# Prints the --analyze result ([] = clean), then one line per fight: seed, winner, turns, life left,
# total operations per leek, runtime log count, and the win count.
# The generator resolves include("Grid") to a file named exactly "Grid", so the AI is copied to a
# scratch folder (removed afterwards) with extensionless copies of every file.
set -eu
GEN=$(cd "$1" && pwd)
OPP=${2:-Expert}
N=${3:-5}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TMP="$GEN/.ai-test-$$"
mkdir "$TMP"
trap 'rm -rf "$TMP"' EXIT
cp "$ROOT"/ai/*.leek "$ROOT"/test/*.leek "$TMP"
for f in "$TMP"/*.leek; do cp "$f" "${f%.leek}"; done
D=$(basename "$TMP")
cd "$GEN"
java -jar generator.jar --analyze "$D/Main.leek"
java -jar generator.jar --analyze "$D/$OPP.leek"
for SEED in $(seq 1 "$N"); do
	sed -e "s/\"SEED\"/$((SEED * 7919))/" -e "s#AI_DIR/#$D/#g" -e "s/OPPONENT/$OPP/g" "$ROOT/test/1v1.json" > "$TMP/fight.json"
	java -jar generator.jar "$TMP/fight.json" > "$TMP/out$SEED.json"
done
python3 "$ROOT/test/summary.py" "$GEN" "$TMP"/out*.json
cp "$TMP"/out*.json "${KEEP:-$TMP}" 2>/dev/null || true
