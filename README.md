# Look-ahead check for in-hand reorientation with complementarity-free MPC

In simulation, an Allegro hand that turns an object on its palm with complementarity-free MPC drops the object in 39 of 510 trials. Playing each plan forward in a copy of the simulator before using it brings that down to 9, and success rises from 88.2% to 92.5%. With sensor error and an 80 ms delay of the size reported for real hands, both versions get much worse, and the check still cuts drops from 173 to 104.

![The same trial twice: with the released code the binoculars fall off the palm, with the check they reach the target orientation](demo.gif)

*Same object, same start, same target (seed 2011). The object floating above the hand shows the target orientation.*

## Results

The method and the controller are from W. Jin, "Complementarity-Free Multi-Contact Modeling and Optimization for Dexterous Manipulation" (RSS 2025, [arXiv 2408.07855](https://arxiv.org/abs/2408.07855)). This is an independent rerun of its TriFinger and Allegro experiments with the [released code](https://github.com/asu-iris/Complementarity-Free-Dexterous-Manipulation), unchanged at commit `87b320f`, plus the check.

| | Paper | Released code, rerun | With look-ahead check |
|---|---|---|---|
| Allegro, new seeds 2000-2029: success | | 450/510 = 88.2% | **472/510 = 92.5%** |
| Allegro, new seeds 2000-2029: object dropped | | 39 | **9** |
| Allegro, paper's seeds 0-19 (Table VIII): success | 97.64% | 316/340 = 92.9% | 322/340 = 94.7% |
| Allegro, paper's seeds 0-19: object dropped | | 15 | 4 |
| TriFinger, paper's seeds 0-19 (Table VII): success | 97.0% | 326/340 = 95.9% | not tested |

- On the new seeds, the check turned 25 failures into successes and 3 successes into failures.
- With a wrong model in the copy (object 30% too heavy, friction 30% too low) it still reached 471/510 = 92.4%, with 13 drops.
- A drop is a failed trial that ends with the object more than 10 cm from its target. The rule was chosen on seeds 1000-1009 and then fixed.

### With sensor error and delay

A real hand does not know the exact state. In this test the controller and the check both see the object pose with an error of about 8 mm and 7.5 degrees, joint angles with an error of 0.005 rad, and readings that are 80 ms old. Same 510 trials, seeds 2000-2029. The levels, their sources and the expected outcome were [committed before the run](PLAN-sensing.md).

| What the controller sees | Success, released code | Success, with check | Dropped, released code | Dropped, with check |
|---|---|---|---|---|
| Exact state | 450 (88.2%) | 472 (92.5%) | 39 | 9 |
| 80 ms delay | 416 (81.6%) | 436 (85.5%) | 77 | 38 |
| Half the error, 40 ms delay | 364 (71.4%) | 376 (73.7%) | 102 | 64 |
| Full error, no delay | 302 (59.2%) | 321 (62.9%) | 156 | 94 |
| **Full error, 80 ms delay** | 281 (55.1%) | **305 (59.8%)** | 173 | **104** |

![Success rate and dropped objects at each level of sensor error, with and without the check](figure.png)

- The test set in the plan is met: fewer drops (exact McNemar test, p < 0.0001) and not fewer successes (35 failures became successes, 11 successes became failures, p = 0.0005).
- The plan expected 70-80% success for the released code at the full level. It was 55.1%, so sensor error hurts far more than expected. Error costs more than delay, as expected.
- The check prevents 40% of the drops here, against 77% with the exact state. Many saved objects stay on the palm without reaching the target: failures of that kind rise from 56 to 101.
- With the wrong model as well (30% too heavy, friction 30% too low): 300 successes, 105 drops.

One-page write-up: [result.pdf](result.pdf).

## How the check works

1. The MPC plan is played forward for 8 steps in a copy of the MuJoCo simulation.
2. If the object stays within 7 cm of its target position, the plan is used as it is.
3. If not, four plans solved again with other step limits and contact stiffnesses, holding still, and moving the fingers toward their start pose are compared by the paper's own cost plus a penalty for a drop. The best one is used.

## Limits

- Everything is in simulation. In the sensor test the readings are not filtered, the delay is not compensated, and the copy starts at rest because velocities are not measured.
- A control step takes about 0.13 s instead of 0.05 s on a shared CPU, and 0.17 s with full sensor error, where the check steps in more often. That is longer than the 0.1 s control step.
- The slender stick is still the hardest object: 12 failures in 30 new trials, with and without the check.

## Run it

Python 3.11, no GPU:

```
pip install mujoco==3.2.2 casadi==3.6.7 numpy==1.26.4 matplotlib==3.9.2
git clone https://github.com/asu-iris/Complementarity-Free-Dexterous-Manipulation lab && git -C lab checkout 87b320f
python run_trials.py --repo lab --hands allegro --objects binoculars,cup,piggy_bank --seeds 2011 --variants base,veto --out quick.jsonl
python stats.py quick.jsonl
```

These six trials take about a minute: the released code succeeds in 1 of 3, the version with the check in 3 of 3. For the table, leave out `--objects` and use `--seeds 2000-2029` (about 2.3 CPU hours). Add `--sense both` for the sensor test. `python figure.py` draws the figure from `results/`.

`.github/workflows/run.yml` holds the full environment and splits a run over several machines. `results/` has one line per trial:

- `paper.jsonl`, `paper-trifinger.jsonl`: seeds 0-19; `paper-kaggle.jsonl` is the first run of the same trials, `paper-mujoco316.jsonl` uses MuJoCo 3.1.6
- `fresh.jsonl`, `fresh-wrong.jsonl`: seeds 2000-2029, look-ahead with the exact and with the wrong model
- `sensing.jsonl`: seeds 2000-2029 with sensor error and delay (`--sense both,error,delay,half`)
- `dev-*.jsonl`: seeds 1000-1009; `dev-other-rules.jsonl` and `dev-pick.jsonl` hold the other rules tried (restarting stalled grasps, other cost weights, always choosing the cheapest plan); none gained more than 2 successes in 170 Allegro trials, against 7 for the look-ahead check

## Credit and licence

The controller, the contact model, the hand and object models and the experiments are the work of Wanxin Jin and the IRIS Lab at Arizona State University. Their repository has no licence file, so none of its files are copied here: the commands above download it from the authors. The trial loop in `run_trials.py` follows the steps of their `test.py` scripts. To use their code beyond running it, ask the authors.

The [MIT licence](LICENSE) covers only the code and results in this repository. This project is not affiliated with the lab.
