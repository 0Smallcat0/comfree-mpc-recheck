# Sensor error and delay: plan, written before the run

Committed on 2026-12-23, before any trial with sensor error or delay was run. The result goes into the README whatever it is.

**Question.** The check starts its copy of the simulation from the exact state. Does it still prevent drops when controller and check only see what a real hand would see?

## Levels

| | Value used | Where it comes from |
|---|---|---|
| Object position | 5 mm fixed per trial + 1 mm per reading, each axis (standard deviation) | OpenAI, *Learning Dexterous In-Hand Manipulation*, [arXiv 1808.00177](https://arxiv.org/abs/1808.00177), Table 7 |
| Object orientation | 0.1 rad fixed per trial + 0.1 rad per reading, about a random axis | same table |
| Joint angles | 0.005 rad per reading | Allegro hand, Qi et al., [arXiv 2210.04887](https://arxiv.org/abs/2210.04887), appendix C: noise up to 0.005 rad for "real-world noisy joint readings" |
| Age of the reading | 80 ms of a 100 ms control step | OpenAI, same paper, appendix C.2: actions delayed by "approximately 80ms" |

These levels give a mean error of about 8 mm and 7.5 degrees. Camera systems measured on real hands had 9.3 mm and 5.0 degrees (arXiv 1808.00177, Table 6) and 6.5 mm and 7.8 degrees ([arXiv 1910.07113](https://arxiv.org/abs/1910.07113), Table 2). The authors' own real-hand setup reads the object pose at about 25 Hz and plans in 14 to 28 ms ([arXiv 2603.12185](https://arxiv.org/abs/2603.12185)), which is of the same order as 80 ms.

Velocities are not measured: the copy starts at rest. There is no filter on the readings and no compensation of the delay. Success and drops are judged on the true state.

## Trials

Allegro hand, 17 objects, seeds 2000-2029, the same 510 trials as in the README. Object and seed fix the error sequence, so the runs with and without the check get the same one. The check keeps its settings.

| Name | Error | Delay | Variants |
|---|---|---|---|
| `both` (the main comparison) | full | 80 ms | without check, with check, check with the wrong model |
| `error` | full | none | without, with |
| `delay` | none | 80 ms | without, with |
| `half` | half | 40 ms | without, with |

## Expected

- `both`, without the check: success falls from 88% to 70-80%, drops rise from 39 to 60-90.
- `both`, with the check: still fewer drops than without, but the check prevents a quarter to a half of them instead of three quarters. Success gains 0 to 4 points instead of 4.3.
- The error costs more than the delay.
- Main risk: with a 5 mm offset the copy starts with the object overlapping a finger, is pushed apart and predicts drops that would not happen. The check then replaces good plans and trials stall.

## How it is judged

The check keeps its advantage if, in `both`, it has fewer drops (exact McNemar test on the 510 pairs, p < 0.05) and not fewer successes. If only one of the two holds, or neither, the README says so. A drop is a failed trial that ends more than 10 cm from the target, as before.

**Corrections after the run (2026-12-23).** The orientation error of these levels is 7.0 degrees on average, not 7.5. The joint error was drawn with a standard deviation of 0.005 rad, which is larger than the "up to 0.005 rad" of its source. Neither changes the trials.
