# LeekWars

A LeekScript v4 AI for [Leek Wars](https://leekwars.com), written from scratch (experimental).

## Files (`ai/`, no extension, like in the Leek Wars editor)

| File | Role |
|---|---|
| `Main` | Entry point. Builds one `Brain` on the first turn (kept in a global) and plays each turn. |
| `Grid` | Static map cache: coordinates, walkable neighbours, recoded distance / launch-type checks, reachable cells, free cells within a jump range. |
| `CellSet` | Sets of cells as bit arrays (one bit per cell in a `big_integer`): cells reachable within some MP, launch zone of an item around a cell (kept for the whole fight). |
| `Item` | `Item` base class, `Weapon` and `Chip`: costs, ranges and effects read once by one generic reader (one method per effect type), one generic `evaluateUse()` for what a use does; recoded "can I hit from this cell". |
| `Fighter` | `Fighter` (per-turn snapshot of any entity: stats, items) and `Me` (using items, moving, jumping). |
| `Tactics` | Best TP split over a set of items on one target (`Combo`), for me and for the enemies. |
| `Threat` | What one enemy can deal me next turn depending on the cell I end on (its reachable cells and its items' launch zones are `CellSet`s), and what I can deal from each cell (`Reach`, `ItemsInReach`, with `CellSet`s too). |
| `Contagion` | How the Covid chip spreads: who is infected (now, or by the Tactic), the cells where they can infect me before my next turn, and the enemies I infect from my end cell. |
| `GraalPuzzle` | Fennel King, while the Graal lives: uses of grapple, glove or inversion left for each crystal, and my best sequence of moves this turn. |
| `Route` | Fewest MP to fire a set of actions in any order, walking and jumping (subset dynamic programming over fire-cell groups). |
| `Placement` | Moving an entity with a push or an attract before attacking (`Placement`): an enemy leek, or a bulb that blocks an attack on one; or swapping places with an enemy leek, with any bulb when it allows a kill, with an allied leek to heal it or to attack an enemy leek out of reach otherwise, or with a bulb or plant of its team when nothing else saves it from a possible death (inversion); where its target stands then (`TargetSpot`) and the routes with attacks after the move (`MoveRoute`). |
| `Laser` | Cells a laser hits an enemy from through the entities in between, and who else its beam hits (never an allied leek or turret; through our own bulb only to kill). |
| `Bulb` | The turns my bulbs play (`BulbBrain`), the rules they follow (`BulbTurnRules`) and what a bulb I could summon would do (`BulbForecast`). |
| `Boost` | What I cast on myself in a Tactic: stat buffs cast first (`BoostChoice`), shields, heals, max life and summon cast after the attacks (`SelfCast`). |
| `FightLog` | What the AI shows of its choices: text logs (entities, items kept, best Tactics) and cell marks of the selected Tactic. `FightLog.ENABLED = false` turns it off. |
| `Brain` | Turn flow: keep the item and enemy pairs allowed and possible, combine them without repetition, keep the combinations a route can fire, try their repetitions with my boosts, shields, heals and end cells, play the Tactic leading to the best situation. |

## Install in Leek Wars

Create one AI per file in the same editor folder, named exactly like the file (each file includes what it uses, so every one compiles on its own)
(`Main`, `Grid`, `CellSet`, `Item`, `Fighter`, `Tactics`, `Threat`, `Contagion`, `Route`, `Placement`, `Laser`, `Bulb`, `Boost`, `FightLog`, `GraalPuzzle`, `Brain`), LeekScript version 4, and give `Main` to the leek.

## Local testing

With a `generator.jar` built from [leek-wars-generator](https://github.com/leek-wars/leek-wars-generator)
(Java 25, Gradle 9.2.1, leekscript submodule and `libs/fetch-isolate.sh` done):

```
sh test/run.sh "C:/Dev/LeekWars/Sources for Claude/leek-wars-generator" [opponent] [fights] [scenario]
```

`[scenario]` is a fight file of `test/`: `1v1.json` (default), `mirror.json` (same level, stats and items on both
sides, with vulnerability, nova, life damage and steal life items), `mirror_1v2.json` (the same against Expert + Basic),
`mirror_movement.json` / `mirror_movement_1v2.json` (MP buffs, MP shackles, repel, push, attract, with 200 magic),
`mirror_stats.json` / `mirror_stats_1v2.json` (stat buffs, stat shackles, damage return, j_laser, sword,
enhanced lightninger, destroyer), `mirror_stats_life*.json` (prism, vaccine, vitality, nova vitality, shields, heals),
`mirror_summon*.json` (attack bulbs and plants; `mirror_summon_support*.json`: savant, tactician, wizard, healer, metallic), `mirror_bulb_move*.json` (bulbs in the way, with grapple and boxing glove), `mirror_swap*.json` (the same with inversion; `mirror_swap_2v2.json`: with an allied leek), `mirror_cleanse*.json` (liberation, antidote, manumission, hemorrhage,
covid, superinfection, sabers), `mirror_covid*.json` (poisons with Covid, 500 magic), `mirror_laser*.json` (four lasers, with bulbs and plants to shoot through). The test leeks have 10 RAM: the generator equips 10 chips at most.
The summary also compares what the AI predicted for its own actions with what happened (hits, max life lost, its own
life change, MP taken by shackles, enemies' landing cells) and shows the most operations used in one turn.

It compiles both AIs (`[]` = no error) and runs `fights` 1v1 fights (default 5) against `test/<opponent>`
(default `Expert`, also `Basic`), then prints each fight's winner, turns, life left, damage, operations and items used.
Each seed gives a different random map with 30 to 80 obstacles, drawn by the generator like a real fight (it ignores any `map` field of the scenario). The leeks' levels, stats and equipment are in `test/1v1.json`. `test/Expert` is an Expert-style
opponent written for these tests: the site's Expert bot is server-side and not public.

`python3 test/boss/run.py <generator folder> [fights] [kit] [first fight]` plays the Fennel King boss with 4 leeks. The
generator has no mob, so `test/boss/com/leekwars/BossMain.java` adds them and `test/boss/Graal` imitates the Graal. Fight 1 is
the layout of the real fight 56959772, fight 0 the same with the crystals already aligned, the others place the Graal and the
crystals at random. It prints the turn of the alignment, the crystals we destroyed, the dead leeks and the most operations
used in one turn. The Fennels are played by `test/Expert`, not by their real AI.

## Reading a fight

Each turn, `FightLog` marks the selected Tactic on the map until my next turn: path in light blue, each firing cell and its
target in the same color (one color per target, shots numbered in order), ending cell in blue with `END`, and in green the
cells where the enemies' predicted damage is the lowest among those I can end on. A cell has one color and one text: a shot wins
over the ending cell, then the path, then green, and the text tells the rest (`1 END`, green text = also a least damage cell).
After a kill I may end elsewhere: `END` moves there and the planned cell reads `PLANNED`.
The text logs list the entities, the items kept on each enemy and on me, and the 5 best Tactics (selected one first): enemies' life
lost, damage taken, life ratio, readiness and cooldowns. It costs about 8 000 operations and 1 300 characters per turn; it stops
at 400 000 of the 500 000 characters the game allows per fight and farmer. Bulbs log nothing.

## Boss fights

Fennel King: while the Graal lives, the Fennels are invincible and a destroyed crystal kills my whole team. Until then the
Graal and its crystals are not enemies to fight (`Fighter.fightersAmong`) and nothing may hit a crystal: no item aimed at it,
no area around another target, no laser beam, no Covid, for me and my bulbs (`Item.protectedCells`). Damage on an invincible
enemy counts for nothing, shackles still do. Once the Graal is gone, the crystals are enemies like the others. 

The Graal casts fire balls until its crystals are aligned: `Brain.graalThreat` adds its damage to the damage map.

`GraalPuzzle` aligns the crystals. No crystal per leek: each leek plays the moves that leave the fewest uses of a grapple, a
glove or an inversion for the team, and ends its turn close to its next move (teleport or jump if it helps).
Known limits, in the local imitation: a Graal in a corner can be closed in by a crystal aligned too early, and a crystal far
away in a narrow corridor can wait for one inversion after another. The team then holds, until the draw at turn 64.

## Kills

A set of attacks that can kill an enemy is always simulated, even when a more damaging one costs no more (`Brain.enemiesKilledBy`),
unless the operations limit is reached first. Each enemy killed also counts for the damage it could have dealt next turn to the
allied leek it hurts the most where that leek stands (`Brain.damageOnAlliesOf`, computed only when a Tactic kills).

## Effect types handled

- Damage: damage, life damage, poison, aftereffect, nova damage, vulnerability, absolute vulnerability, steal life.
- Healing and protection: heal, raw heal, vitality, nova vitality, absolute and relative shields (scaled and raw),
  steal absolute shield.
- Stat buffs, one generic reader per stat: strength, agility, wisdom, resistance, magic, science, power, TP, MP and
  damage return. Relative buffs scale with science, damage return with agility, raw buffs with nothing (all with
  critical hits). Buffs, shields and heals have no value of their own: they are part of the Tactics, and the situation
  each Tactic leads to is compared (my life / the enemies' life at the start of my next turn, then, at equal lives,
  the damage in reach next turn plus the shields and boosts still active).
- Shackles: TP, MP, strength, agility, wisdom and magic (scaled by magic), raw strength. They lower the enemy's next
  turn: fewer TP and MP, less direct damage, fewer critical hits, less life steal.
- Displacement: repel, push, attract (the enemy's answer is simulated from its landing cell; a displacement is the
  last action fired on its enemy), and teleport.
- Cleansing: antidote (self care worth my next poison tick), remove shackles and debuff on myself (cast at the start
  of the turn when what they give back beats their TP), debuff on an enemy (an action: its shields, buffs, poisons
  and heals over time lose the debuff's share).
- Entity types: every `Fighter` has an `entityType` (`getType`: leek, bulb, turret, chest, mob, plant). Bulbs and plants
  are summoned: their life does not count in the situation, only what attacking them changes for me (damage they no
  longer deal, life I steal), and they die with their summoner. My leek only uses on them the items that harm nothing
  else (burning) and those with a cooldown of 0 or 1 turn (`Item.isAllowedOn`). Killing a turret wins; a chest is only
  needed to win in a chest hunt.
- Covid: at the end of each carrier's turn it spreads to everyone within 2 cells. When somebody carries it, or my Tactic
  infects an enemy, every cell a carrier can reach by walking (MP buff included), plus 2 cells, costs me one tick at the
  start of my next turn. If I end my turn infected, each enemy within 2 cells takes one tick at the start of its turn,
  after its heals over time and before it acts: it can die from it. Someone already infected takes nothing more, and an
  antidote on myself stops my spread, not the one of the others.
- A poison kills an enemy only if its heals over time, ticking first, do not save it.
- Summons: a bulb is one of the items a Tactic can hold. `BulbForecast` plays its first turn before I cast the chip
  (stats from the game's formula, reach from the cells I can summon it on): its shields, heals and max life count before
  the enemies' answer, its damage on them, its buffs and next turns in the readiness of the situation. So a bulb is
  summoned only when that situation is better. See "My bulbs" below.
- Rare effects: resurrection (a dead ally, non-summons first), states (unhealable: no heal for the
  enemy next turn; amputated: its answer without weapons), superinfection (a share of the poisons on the target, at once).

### My bulbs

A bulb plays four phases, each on its targets in priority order: heal (most life missing, a bulb counts for a third),
shield (highest strength or science), attack (leeks before bulbs, strong ones first; puny and rocky bulbs are ignored),
boost (like shield, itself last). On each target it fires the combination worth the most it can reach, moving between
the shots. An effect still active is not cast again, and chips with a cooldown over 3 turns are not spent on bulbs. After
a kill it starts again with the TP left. Then support bulbs (healer, savant, metallic, tactician) and bulbs under 1200
life retreat 4 to 7 MP from the closest allied leek, as far as possible from the enemy leek; the others take the safe
cell closest to the enemy leek. With a TP left, a bulb says one of its sentences.

Effects marked "on caster" (for example the damage Dark Katana deals its wielder, or the shield the j_laser gives)
count for the caster. An effect whose target flags cannot reach the entity the item is fired at (summons only,
allies only) is ignored: the AI fires items at an enemy or at itself. Expected critical hits (agility / 1000 chance, x1.3)
and erosion (5 % of damage, 10 % of poison, +10 % on a critical hit) are part of the estimates. Not handled:
the dense and sterile states (enemy
teleports and summons are not modelled), and the boss chips (awakening, kill, apocalypse, divine protection,
exasperation), left out of the AI's items.
