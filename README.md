# Smaller stream for lumi's single-channel linear propagator

These scripts recompile the glider stream of lumi's propagator (May 8, 2026,
`data/Replicator-p688176.mc`). The machine, the construction sequence and the loop are unchanged.
The smaller `patterns/propagator-7926.mc`, `patterns/propagator-7946.mc` and `patterns/propagator-7991.mc`
also change the construction sequence; see below.

| options of `optimize_salvo.py` | stream gliders | cells at generation 0 | file |
|---|---|---|---|
| (lumi's original) | 2413 | 12376 | `data/Replicator-p688176.mc` |
| none | 1885 | 9736 | `patterns/propagator-9736.mc` |
| `--drop-parent-block` | 1835 | 9486 | |
| `--model data/salvo_model_far_blocks.json` | 1785 | 9237 | `patterns/propagator-9237.mc` |

Both files from this table in `patterns/` were run for 3 cycles in Golly and in lifelib, with identical results.
Every cycle adds an exact copy of the start pattern, 168 cells further on.

With `--drop-parent-block` the salvo no longer rebuilds the start block of the parent. Every child
is still an exact copy of the start pattern, but its parent is left without that block and with one
leftover block nearby.

The far-block model also leaves out that rebuild. In addition, two start blocks are placed far away
by an LWSS + glider collision (16 stream gliders each) instead of being pushed there. The idea comes from
russellsprouts' `far_blocks.txt`. `cost_report.py` does not list the new steps of this model.

## 7,926, 7,946 and 7,991 cells

| file | cells at generation 0 | stream gliders |
|---|---|---|
| `patterns/propagator-7926.mc` | 7926 | 1523 |
| `patterns/propagator-7946.mc` | 7946 | 1527 |
| `patterns/propagator-7991.mc` | 7991 | 1536 |

All three were run for 3 cycles in Golly and in lifelib, with identical results. Every cycle adds an exact copy
of the start pattern, 168 cells further on. **The scripts in this repository do not build them**; they are
only included as patterns. `verify.py` can check them:

    python verify.py patterns/propagator-7926.mc

Main changes since the 9,237-cell version:

- cheaper start blocks: one comes from an LWSS on the other side, others from splitting a single block
- parts of the salvo rebuilt or reordered, with debris allowed in places where it does no harm
- shorter endings for the snarkmaker recipe and the arm construction, which leave debris behind
- the arm is switched off by a shorter recipe that also places the snarkmaker's start block
- only in the two smaller versions: the final pushes and the new start elbow take 56 (7,926 cells) or
  60 (7,946 cells) instead of 69 stream gliders, because the pushes may also leave debris behind

The price is more debris next to each copy. A parent is no longer complete after copying: its stream is
used up and a few of its start objects are missing.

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

- `data/salvo_model.json` holds the usable variants of every slow glider, their contact and settling
  times, and the arm units. `search/export_model.py` rebuilds all variants and times from
  `data/states_*.txt` (see below). It copies the stream, the arm units and the timing constants of
  the machine from the existing file.
- `data/salvo_model_far_blocks.json` is a finished intermediate result. The script that produced it is
  not part of this repository.
- `data/states_*.txt` hold the salvo's intermediate still lifes (first line: count and offsets; then
  lane, parity, cost, blinker flag, cell count and cells).
- `search/` has the C search programs. They are research code and not cleaned up.

## Variants and settling times

    python3 search/export_model.py out/salvo_model.json     # about 10 s, needs a C compiler

The result is identical to `data/salvo_model.json`. The script uses these programs:

- `search/salvo_variants.c` tries every lane and both parities for each slow glider, in all blinker
  phases. It keeps those that lead to the next still life and prints the contact time and the settling time.
- `search/salvo_shortcuts.c` looks for other sequences of up to 3 gliders that reach a later still
  life more cheaply. The full search takes about half an hour of CPU time, so its 12 results are
  listed in `export_model.py`.
- `search/check_shortcuts.c` re-checks these shortcuts and measures their times.

The order of the slow gliders is fixed. Only the gliders themselves are exchanged.

## Credits

Machine and construction sequence: lumi. Arm, Snarkmaker and recipe tables: russellsprouts and
inductivetype (`shorter-snarkmaker-search`, see `THIRD_PARTY.md`). Edgy eater seed: Goldtiger997. The scripts were written by
Claude (Anthropic).
