# Look-ahead check for in-hand reorientation with complementarity-free MPC

In simulation, an Allegro hand that turns an object on its palm with complementarity-free MPC drops the object in 39 of 510 trials. Playing each plan forward in a copy of the simulator before using it brings that down to 9, and success rises from 88.2% to 92.5%.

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

![Success rates and failure types](figure.png)

One-page write-up: [result.pdf](result.pdf).

## How the check works

1. The MPC plan is played forward for 8 steps in a copy of the MuJoCo simulation.
2. If the object stays within 7 cm of its target position, the plan is used as it is.
3. If not, four plans solved again with other step limits and contact stiffnesses, holding still, and moving the fingers toward their start pose are compared by the paper's own cost plus a penalty for a drop. The best one is used.

## Limits

- Everything is in simulation, and the copy starts from the exact simulator state. A real hand would need state estimation.
- A control step takes about 0.13 s instead of 0.05 s on a shared CPU.
- The slender stick is still the hardest object: 12 failures in 30 new trials, with and without the check.

## Run it

Python 3.11, no GPU:

```
pip install mujoco==3.2.2 casadi==3.6.7 numpy==1.26.4 matplotlib==3.9.2
git clone https://github.com/asu-iris/Complementarity-Free-Dexterous-Manipulation lab && git -C lab checkout 87b320f
python run_trials.py --repo lab --hands allegro --objects binoculars,cup,piggy_bank --seeds 2011 --variants base,veto --out quick.jsonl
python stats.py quick.jsonl
```

These six trials take about a minute: the released code succeeds in 1 of 3, the version with the check in 3 of 3. For the table, leave out `--objects` and use `--seeds 2000-2029` (about 2.3 CPU hours). `python figure.py` draws the figure from `results/`.

`.github/workflows/run.yml` holds the full environment and splits a run over several machines. `results/` has one line per trial:

- `paper.jsonl`, `paper-trifinger.jsonl`: seeds 0-19; `paper-kaggle.jsonl` is the first run of the same trials, `paper-mujoco316.jsonl` uses MuJoCo 3.1.6
- `fresh.jsonl`, `fresh-wrong.jsonl`: seeds 2000-2029, look-ahead with the exact and with the wrong model
- `dev-*.jsonl`: seeds 1000-1009; `dev-other-rules.jsonl` and `dev-pick.jsonl` hold the other rules tried (restarting stalled grasps, other cost weights, always choosing the cheapest plan); none gained more than 2 successes in 170 Allegro trials, against 7 for the look-ahead check

## Credit and licence

The controller, the contact model, the hand and object models and the experiments are the work of Wanxin Jin and the IRIS Lab at Arizona State University. Their repository has no licence file, so none of its files are copied here: the commands above download it from the authors. The trial loop in `run_trials.py` follows the steps of their `test.py` scripts. To use their code beyond running it, ask the authors.

The [MIT licence](LICENSE) covers only the code and results in this repository. This project is not affiliated with the lab.
