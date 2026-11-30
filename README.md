# LeekWars

A LeekScript v4 AI for [Leek Wars](https://leekwars.com), written from scratch (experimental).

## Files (`ai/`)

| File | Role |
|---|---|
| `Main.leek` | Entry point. Builds one `Brain` on the first turn (kept in a global) and plays each turn. |
| `Grid.leek` | Static map cache: coordinates, neighbours, recoded distance / launch-type checks, stamped BFS of reachable cells. |
| `Item.leek` | `Item` base class, `Weapon` and `Chip`: costs, ranges and effect totals read once; recoded "can I hit from this cell". |
| `Fighter.leek` | `Fighter` (per-turn snapshot of an entity) and `Me` (TP, stat multipliers, firing, moving). |
| `Planner.leek` | Chooses the best (cell, target, attacks) for the turn, with a cached TP split per set of usable items. |
| `Brain.leek` | Turn flow: snapshot, care, plan, execute, mop-up, flee or approach. |

## Install in Leek Wars

Create one AI per file in the same editor folder, named like the file without `.leek`
(`Main`, `Grid`, `Item`, `Fighter`, `Planner`, `Brain`), LeekScript version 4, and give `Main` to the leek.

## Local testing

With a `generator.jar` built from [leek-wars-generator](https://github.com/leek-wars/leek-wars-generator)
(Java 25, Gradle 9.2.1, leekscript submodule and `libs/fetch-isolate.sh` done):

```
sh test/run.sh "C:/Dev/LeekWars/Sources for Claude/leek-wars-generator" [seed]
```

It compiles the AI (`[]` = no error) and runs one 1v1 fight against `test/Basic.leek`.
