#!/bin/sh
# Local check of the AI with the Leek Wars fight generator (github.com/leek-wars/leek-wars-generator).
# Usage: sh test/run.sh <generator folder> [seed]
#   The generator folder holds generator.jar and data/ (the generator reads data/*.json from its
#   working directory), e.g. "C:/Dev/LeekWars/Sources for Claude/leek-wars-generator".
# Prints:
#   1. --analyze: compile errors and warnings ([] = clean)
#   2. one 1v1 fight against test/Basic.leek: winner (0 = our AI, 1 = Basic, -1 = draw),
#      turns, total operations per leek over the fight, and the runtime logs.
# The generator resolves include("Grid") to a file named exactly "Grid", so the AI is copied to a
# scratch folder (removed afterwards) with extensionless copies of every file.
set -eu
GEN=$(cd "$1" && pwd)
SEED=${2:-1}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TMP="$GEN/.ai-test-$$"
mkdir "$TMP"
trap 'rm -rf "$TMP"' EXIT
cp "$ROOT"/ai/*.leek "$ROOT/test/Basic.leek" "$TMP"
for f in "$TMP"/*.leek; do cp "$f" "${f%.leek}"; done
D=$(basename "$TMP")
sed -e "s/\"SEED\"/$SEED/" -e "s#\"AI_DIR/#\"$D/#g" "$ROOT/test/1v1.json" > "$TMP/fight.json"
cd "$GEN"
java -jar generator.jar --analyze "$D/Main.leek"
java -jar generator.jar "$D/fight.json" > "$TMP/out.json"
python3 -c "
import json, sys; d = json.load(open(sys.argv[1])); f = d['fight']
names = {l['id']: l['name'] for l in f['leeks']}
print('winner', d['winner'], 'turns', d['duration'], 'ops', {names[int(k)]: v for k, v in f['ops'].items()}, 'logs', d['logs'])" "$TMP/out.json"
