# LeekWars

A LeekScript v4 AI for [Leek Wars](https://leekwars.com), written from scratch (experimental).

## Files (`ai/`, no extension, like in the Leek Wars editor)

| File | Role |
|---|---|
| `Main` | Entry point. Builds one `Brain` on the first turn (kept in a global) and plays each turn. |
| `Grid` | Static map cache: coordinates, walkable neighbours, recoded distance / launch-type checks, reachable cells, free cells within a jump range. |
| `Item` | `Item` base class, `Weapon` and `Chip`: costs, ranges and effects read once by one generic reader (one method per effect type), one generic `evaluateUse()` for what a use does; recoded "can I hit from this cell". |
| `Fighter` | `Fighter` (per-turn snapshot of any entity: stats, items) and `Me` (using items, moving, jumping). |
| `Tactics` | Best TP split over a set of items on one target (`Combo`), for me and for the enemies. |
| `Threat` | What one enemy can deal me next turn depending on the cell I end on. |
| `Route` | Fewest MP to fire a set of actions in any order, walking and jumping (subset dynamic programming over fire-cell groups). |
| `Brain` | Turn flow: list action sets, route them, simulate the exchange and the race, execute the best turn. |

## Install in Leek Wars

Create one AI per file in the same editor folder, named exactly like the file (each file includes what it uses, so every one compiles on its own)
(`Main`, `Grid`, `Item`, `Fighter`, `Tactics`, `Threat`, `Route`, `Brain`), LeekScript version 4, and give `Main` to the leek.

## Local testing

With a `generator.jar` built from [leek-wars-generator](https://github.com/leek-wars/leek-wars-generator)
(Java 25, Gradle 9.2.1, leekscript submodule and `libs/fetch-isolate.sh` done):

```
sh test/run.sh "C:/Dev/LeekWars/Sources for Claude/leek-wars-generator" [opponent] [fights] [scenario]
```

`[scenario]` is a fight file of `test/`: `1v1.json` (default), `mirror.json` (same level, stats and items on both
sides, with vulnerability, nova, life damage and steal life items), `mirror_1v2.json` (the same against Expert + Basic),
`mirror_movement.json` / `mirror_movement_1v2.json` (MP buffs, MP shackles, repel, push, attract, with 200 magic).
The summary also compares what the AI predicted for its own actions with what happened (hits, max life lost, its own
life change, MP taken by shackles, enemies' landing cells) and shows the most operations used in one turn.

It compiles both AIs (`[]` = no error) and runs `fights` 1v1 fights (default 5) against `test/<opponent>`
(default `Expert`, also `Basic`), then prints each fight's winner, turns, life left, damage, operations and items used.
Each seed gives a different random map with 30 to 80 obstacles, drawn by the generator like a real fight (it ignores any `map` field of the scenario). The leeks' levels, stats and equipment are in `test/1v1.json`. `test/Expert` is an Expert-style
opponent written for these tests: the site's Expert bot is server-side and not public.

## Effect types handled

Damage, life damage, poison, nova damage, vulnerability, absolute vulnerability, steal life, heal, absolute and
relative shields, strength, TP and MP buffs (relative ones scale with science, raw ones do not), TP and MP shackles,
repel, push, attract (the enemy's answer is simulated from its landing cell; a displacement is the last action fired
on its enemy), teleport.
Effects marked "on caster" (for example the damage Dark Katana deals its wielder) count against the caster.
Expected critical hits (agility / 1000 chance, x1.3) and erosion (5 % of damage, 10 % of poison taken from max life)
are part of the estimates. Every other effect type is ignored for now.
