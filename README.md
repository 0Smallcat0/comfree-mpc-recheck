# Rerun of complementarity-free MPC, with a look-ahead check

Independent rerun of the TriFinger and Allegro experiments of W. Jin, "Complementarity-Free Multi-Contact Modeling and Optimization for Dexterous Manipulation" (RSS 2025, [arXiv 2408.07855](https://arxiv.org/abs/2408.07855)), using the [released code](https://github.com/asu-iris/Complementarity-Free-Dexterous-Manipulation) unchanged at commit `87b320f`, plus one addition: each MPC plan is played forward in a copy of the simulator before it is used.

| | Paper | Rerun | With look-ahead check |
|---|---|---|---|
| TriFinger, seeds 0-19 (Table VII) | 97.0% | 326/340 = 95.9% | |
| Allegro, seeds 0-19 (Table VIII) | 97.64% | 316/340 = 92.9% | 322/340 = 94.7% |
| Allegro, new seeds 2000-2029 | | 450/510 = 88.2% | 472/510 = 92.5% |
| Same, copy with 30% heavier object and 30% less friction | | | 471/510 = 92.4% |

The check was chosen on seeds 1000-1009. One-page write-up: [result.pdf](result.pdf).

![Success rates and failure types](figure.png)

## Run it

```
pip install mujoco==3.2.2 casadi==3.6.7 numpy==1.26.4 matplotlib==3.9.2
git clone https://github.com/asu-iris/Complementarity-Free-Dexterous-Manipulation lab && git -C lab checkout 87b320f
python run_trials.py --repo lab --hands allegro --seeds 2000-2029 --variants base,veto --out fresh.jsonl
python stats.py fresh.jsonl
```

`.github/workflows/run.yml` holds the full environment and splits a run over several machines. `results/` has one line per trial:

- `paper.jsonl`, `paper-trifinger.jsonl`: seeds 0-19; `paper-kaggle.jsonl` is the first run of the same trials, `paper-mujoco316.jsonl` uses MuJoCo 3.1.6
- `fresh.jsonl`, `fresh-wrong.jsonl`: seeds 2000-2029, look-ahead with the exact and with the wrong model
- `dev-*.jsonl`: seeds 1000-1009; `dev-other-rules.jsonl` and `dev-pick.jsonl` hold the other rules tried (restarting stalled grasps, other cost weights, always choosing the cheapest plan); none gained more than 2 successes in 170 Allegro trials, against 7 for the look-ahead check
