# Smaller stream for lumi's single-channel linear propagator

These scripts recompile the glider stream of lumi's propagator (May 8, 2026,
`data/Replicator-p688176.mc`). The machine, the construction sequence and the loop are unchanged.

| options of `optimize_salvo.py` | stream gliders | cells at generation 0 | file |
|---|---|---|---|
| (lumi's original) | 2413 | 12376 | `data/Replicator-p688176.mc` |
| none | 1885 | 9736 | `patterns/propagator-9736.mc` |
| `--drop-parent-block` | 1835 | 9486 | |
| `--model data/salvo_model_far_blocks.json` | 1785 | 9237 | `patterns/propagator-9237.mc` |

Both files in `patterns/` were run for 3 cycles in Golly and in lifelib, with identical results.
Every cycle adds an exact copy of the start pattern, 168 cells further on.

With `--drop-parent-block` the salvo no longer rebuilds the start block of the parent. Every child
is still an exact copy of the start pattern, but its parent is left without that block and with one
leftover block nearby.

The far-block model also leaves out that rebuild. In addition, two start blocks are placed far away
by an LWSS + glider collision (16 stream gliders each) instead of being pushed there. The idea comes from
russellsprouts' `far_blocks.txt`. `cost_report.py` does not list the new steps of this model.

## Usage

`optimize_salvo.py` and `cost_report.py` need only Python 3.10+. The others need `python-lifelib`.

    python3 optimize_salvo.py out/salvo.json          # about 10 s; add --drop-parent-block if wanted
    python3 cost_report.py    out/salvo.json          # cost of every constructed object
    python  apply_recipes.py  out/salvo.json out/stream.json
    python  build_pattern.py  out/stream.json out/propagator.mc
    python  verify.py         out/propagator.mc       # 3 cycles, 1-2 minutes, several GB of memory

Cross-check with Golly:

    bgolly -a HashLife -M 6000 -m 2066715 -o out/golly.mc out/propagator.mc
    python verify.py out/propagator.mc --compare out/golly.mc

## How it works

1. **Slow salvo.** A slow glider costs 2, 3 or 4 stream gliders depending on lane colour and parity.
   Often several lanes or both parities give the same result. A dynamic program chooses the
   cheapest sequence that respects the arm timing, the settling times and the blinker phases.
2. **Recipes.** Pushes, block duplicator and elbow retraction are replaced by shorter ones
   (the retraction is `pull_odd1` + `pull_odd2` from russellsprouts' `sc.rec`)
   (see the constants in `apply_recipes.py`).

## Comparison with `compile_p120_fast.py`

Stream gliders for lumi's construction sequence, with russellsprouts' compiler
(repository state of Dec 19, 2026; `--direction NE --parity 1`, `--color 1` for A and `--color 0` for B and C):

| | A | B | C | total with the 4-glider unit between B and C |
|---|---|---|---|---|
| lumi's stream | | | | 1803 |
| `--optimize time` | 67 | 737 | 922 | 1730 |
| `--optimize population` | 53 | 641 | 798 | 1496 |
| `optimize_salvo.py` | 53 | 604 | 746 | 1407 |

`--beam-width 400` gives the same population result as the default 100. The compiler output was only
counted, not built into the propagator, and gliders needed between the parts are not included.
Input and output are in `comparison/`.

## Data and limits

- `data/salvo_model.json` is a finished intermediate result. It holds the usable variants, their
  timing and the arm units. The scripts that produced it are not part of this
  repository. The same goes for `data/salvo_model_far_blocks.json`.
- `data/states_*.txt` hold the salvo's intermediate still lifes (first line: count and offsets; then
  lane, parity, cost, blinker flag, cell count and cells).
- `search/` has the C search programs. They are research code and not cleaned up.

## Credits

Machine and construction sequence: lumi. Arm, Snarkmaker and recipe tables: russellsprouts and
inductivetype (`shorter-snarkmaker-search`, see `THIRD_PARTY.md`). Edgy eater seed: Goldtiger997. The scripts were written by
Claude (Anthropic).
