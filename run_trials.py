"""Headless re-run of the TriFinger and Allegro experiments of
"Complementarity-Free Multi-Contact Modeling and Optimization for Dexterous
Manipulation" (Jin, RSS 2025), using the authors' code unchanged.

  python run_trials.py --repo <clone> --hands allegro,trifinger \
      --seeds 0-19 --variants base --out base.jsonl

The loop in trial() follows the steps of the authors'
examples/mpc/<hand>/<object>/test.py; the viewer window is replaced by a stub.
Variants: base = released code; veto = with the look-ahead check; veto_wrong =
the same check with a wrong model; the others are rules that were tried and dropped.
--sense gives the controller and the check a measured state instead of the exact
one (Allegro only); success and drops are still judged on the true state.
"""
import argparse, importlib, json, multiprocessing as mp, os, re, sys, time, types

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
OBJECTS = ("airplane binoculars bowl bunny camera can cube cup elephant foambrick mug "
           "piggy_bank rubber_duck stick teapot torus water_bottle").split()
# warm: drop the solver warm start; regrasp: fingers return to the start pose for
# n steps; k: contact stiffness used until the next stall
VARIANTS = {
    "base": None,
    "warm": dict(regrasp=0, ks=[0.5]),
    "stiff": dict(regrasp=0, ks=[0.1, 2.0, 0.5]),
    "regrasp": dict(regrasp=10, ks=[0.5]),
    "regrasp_stiff": dict(regrasp=10, ks=[0.1, 2.0, 0.5]),
}

# Allegro only: keep the object on the palm. pos = factor on the authors' terminal
# position weight; ub = joint step limit (theirs: 0.2 rad); guard = extra terminal
# weight on the part of the position error above 2 cm
KEEP = {
    "pos5": dict(pos=5), "pos20": dict(pos=20),
    "ub10": dict(ub=0.1), "ub05": dict(ub=0.05),
    "pos5_ub10": dict(pos=5, ub=0.1), "guard": dict(guard=1e5),
}
VARIANTS.update({k: None for k in KEEP})


def keep_on_palm(param, pos=1, ub=None, guard=0):
    import casadi as cs
    if ub:
        param.mpc_u_lb_, param.mpc_u_ub_ = -ub, ub
    old = param.init_cost_fns

    def init_cost_fns():
        path, final = old()
        x, p = cs.SX.sym("x", param.n_qpos_), cs.SX.sym("p", final.size1_in(1))
        d2 = cs.sumsqr(x[0:3] - p[0:3])
        over = cs.fmax(cs.sqrt(d2 + 1e-10) - 0.02, 0)
        return path, cs.Function("final_cost_fn", [x, p], [final(x, p) + 1000 * (pos - 1) * d2 + guard * over ** 2])
    param.init_cost_fns = init_cost_fns

# Allegro only: play each plan forward in a copy of the simulator before acting.
# veto: keep the authors' plan unless it drops the object, then take the best
# alternative; pick: always take the plan with the lowest cost of the authors.
# veto_wrong: the copy has 30 % too little friction and a 30 % too heavy object;
# veto_grip: the copy has 30 % too much friction and a 30 % too light object, so it holds better than the hand.
LOOK = {"veto": False, "pick": True, "veto_wrong": False, "veto_grip": False}
WRONG = {"veto_wrong": (1.3, 0.7), "veto_grip": (0.7, 1.3)}  # mass, friction
VARIANTS.update({k: None for k in LOOK})
ALTERNATIVES = [(0.1, 0.5), (0.2, 0.1), (0.2, 2.0), (0.05, 0.5)]  # (joint step limit, contact stiffness)
HOLD, DROP = 4, 0.07  # extra steps with the fingers held; metres from the target


# What the controller sees: standard deviations of the fixed error (one draw per
# trial) and of the error of each reading, and the age of the reading in simulator
# steps of 2 ms. Sources of the numbers: PLAN-sensing.md
ERROR = dict(pos=(5e-3, 1e-3), rot=(0.1, 0.1), joint=5e-3)  # m, rad, rad
HALF = dict(pos=(2.5e-3, 5e-4), rot=(0.05, 0.05), joint=2.5e-3)
SENSE = {"exact": None, "delay": dict(late=40), "error": dict(ERROR, late=0),
         "both": dict(ERROR, late=40), "half": dict(HALF, late=20)}


class Sensor:
    """Stands in for the simulator wherever the controller or the check reads it.

    The object pose and the joint angles are `late` steps old and carry the error;
    velocities are not measured and count as zero. The error sequence depends only
    on object and seed, so every variant gets the same one."""

    def __init__(self, env, obj, seed, late=0, pos=(0, 0), rot=(0, 0), joint=0, steps=500):
        import collections, mujoco, numpy as np
        self.mj, self.np, self.env, self.late = mujoco, np, env, late
        self.model_, self.data_ = env.model_, mujoco.MjData(env.model_)
        rng = np.random.default_rng([seed, OBJECTS.index(obj)])
        self.shift = pos[0] * rng.standard_normal(3) + pos[1] * rng.standard_normal((steps, 3))
        axes = rng.standard_normal((steps + 1, 3))
        axes /= np.linalg.norm(axes, axis=1, keepdims=True)
        angle = rng.standard_normal(steps + 1) * np.r_[rot[0], np.full(steps, rot[1])]
        self.turn = [self.quat(a, t) for a, t in zip(axes, angle)]
        self.joint = joint * rng.standard_normal((steps, 16))
        self.past = collections.deque([env.data_.qpos.copy()], maxlen=late + 1)
        env.viewer_.sync = lambda: self.past.append(env.data_.qpos.copy())  # called after every simulator step

    def quat(self, axis, angle):
        q = self.np.zeros(4)
        self.mj.mju_axisAngle2Quat(q, axis, angle)
        return q

    def read(self, k):
        d, q = self.data_, self.past[0].copy()
        q[:16] += self.joint[k]
        q[-7:-4] += self.shift[k]
        for turn in (self.turn[1 + k], self.turn[0]):
            old = q[-4:].copy()
            self.mj.mju_mulQuat(q[-4:], turn, old)
        self.mj.mj_resetData(self.model_, d)
        d.qpos[:] = q
        self.mj.mj_forward(self.model_, d)
        return self.np.concatenate((q[-7:], q[:16]))


def nearest_contacts(contact, limit):
    """A measured pose can overlap the hand and give more contacts than the
    authors' arrays hold: keep the deepest ones."""
    old = contact.reformat

    def reformat(c):
        keep = sorted(range(len(c["con_phi_list"])), key=lambda i: c["con_phi_list"][i])[:limit]
        return old({n: [v[i] for i in sorted(keep)] for n, v in c.items()})
    contact.reformat = reformat


class LookAhead:
    def __init__(self, param, env, contact, mpc, always, wrong=None):
        import mujoco
        self.model = mujoco.MjModel.from_xml_path(param.model_path_)
        if wrong:
            body = self.model.geom_bodyid[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "obj")]
            self.model.body_mass[body] *= wrong[0]
            self.model.body_inertia[body] *= wrong[0]
            self.model.geom_friction[:] *= wrong[1]
        self.p, self.env, self.contact, self.mpc, self.always, self.mj = param, env, contact, mpc, always, mujoco
        self.copy, self.used = mujoco.MjData(self.model), 0
        self.ref = (param.mpc_u_ub_, param.model_params)

    def cost(self, plan, info):
        import numpy as np
        m, d, T = self.model, self.copy, len(plan)
        full = self.mj.mjtState.mjSTATE_INTEGRATION
        state = np.empty(self.mj.mj_stateSize(m, full))
        self.mj.mj_getState(m, self.env.data_, state, full)
        self.mj.mj_setState(m, d, state, full)
        J, pose = 0.0, lambda: np.concatenate((d.qpos[-7:], d.qpos[:16]))
        for k in range(T + HOLD):
            u = plan[k] if k < T else np.zeros(16)
            if k < T:
                J += float(self.mpc.path_cost_fn(pose(), u, info))
            goal = d.qpos[:16] + u
            for _ in range(self.p.frame_skip_):
                d.ctrl = goal
                self.mj.mj_step(m, d)
            if k == T - 1:
                J += float(self.mpc.final_cost_fn(pose(), info))
            if np.linalg.norm(d.qpos[-7:-4] - self.p.target_p_) > DROP:
                return J + 1e4 - k
        return J

    def solve(self, q, phi, jac, ub, k):
        self.p.mpc_u_lb_, self.p.mpc_u_ub_, self.p.model_params = -ub, ub, k
        sol = self.mpc.plan_once(self.p.target_p_, self.p.target_q_, q, phi, jac, sol_guess=self.p.sol_guess_)
        self.p.mpc_u_lb_, self.p.mpc_u_ub_, self.p.model_params = -self.ref[0], self.ref[0], self.ref[1]
        return sol, sol["sol_guess"]["x0"].reshape(self.p.mpc_horizon_, -1)[:, :16]

    def __call__(self, q, phi, jac):
        import casadi as cs, numpy as np
        info = cs.vvcat([self.p.target_p_, self.p.target_q_, phi, jac])
        sol, plan = self.solve(q, phi, jac, *self.ref)
        best, action = self.cost(plan, info), sol["action"]
        if self.always or best > 5e3:
            for ub, k in ALTERNATIVES:
                alt, plan = self.solve(q, phi, jac, ub, k)
                J = self.cost(plan, info)
                if J < best:
                    best, sol, action = J, alt, alt["action"]
            home = np.clip(np.array(self.p.init_robot_qpos_) - q[7:], -0.1, 0.1)
            for u in (np.zeros(16), home):
                J = self.cost(np.tile(u, (4, 1)) if u is not home else np.vstack([home] + [np.zeros(16)] * 3), info)
                if J < best:
                    best, action = J, u
            self.used += 1
        self.p.sol_guess_ = sol["sol_guess"]
        return action


def seeds_of(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def setup(repo):
    os.chdir(repo)
    sys.path.insert(0, repo)
    import mujoco
    v = types.ModuleType("mujoco.viewer")
    v.launch_passive = lambda *a, **k: types.SimpleNamespace(sync=lambda: None, close=lambda: None)
    sys.modules["mujoco.viewer"] = v
    mujoco.viewer = v


def trial(job):
    import contextlib, numpy as np
    hand, obj, seed, variant, window, min_drop, sense = job
    mod = lambda n: importlib.import_module(n)
    param = mod(f"examples.mpc.{hand}.{obj}.params").ExplicitMPCParams(rand_seed=seed, target_type="rotation")
    if variant in KEEP:
        keep_on_palm(param, **KEEP[variant])
    src = open(f"examples/mpc/{hand}/{obj}/test.py").read()
    num = lambda k: float(re.search(rf"^{k}\s*=\s*([\d.]+)", src, re.M).group(1))
    q_thr, p_thr = num("success_quat_threshold"), num("success_pos_threshold")
    hold, H = num("consecutive_success_time_threshold"), int(num("max_rollout_length"))
    from utils import metrics
    contact = mod(f"contact.{hand}_collision_detection").Contact(param)
    env = mod(f"envs.{hand}_env").MjSimulator(param)
    seen = Sensor(env, obj, seed, steps=H, **SENSE[sense]) if SENSE[sense] else None
    if seen:
        nearest_contacts(contact, param.max_ncon_)
    with contextlib.redirect_stdout(open(os.devnull, "w")):
        mpc = mod("planning.mpc_explicit").MPCExplicit(param)
        look = LookAhead(param, seen or env, contact, mpc, LOOK[variant], WRONG.get(variant)) if variant in LOOK else None
        rule, n_rec, left, since, best = VARIANTS[variant], 0, 0, 0, np.inf
        home = np.array(param.init_robot_qpos_, float)
        ok, steps, traj, t0 = 0, 0, [], time.time()
        while steps < H:
            q = seen.read(steps) if seen else env.get_state()
            if left > 0:
                action = np.clip(home - q[7:], param.mpc_u_lb_, param.mpc_u_ub_)
                left -= 1
            else:
                phi, jac = contact.detect_once(seen or env)
                if look:
                    action = look(q, phi, jac)
                    n_rec = look.used
                else:
                    sol = mpc.plan_once(param.target_p_, param.target_q_, q, phi, jac, sol_guess=param.sol_guess_)
                    param.sol_guess_, action = sol["sol_guess"], sol["action"]
            env.step(action + seen.joint[steps] if seen else action)  # the target is built on the joint reading
            steps += 1
            q = env.get_state()
            ep = metrics.comp_pos_error(q[:3], param.target_p_)
            eq = metrics.comp_quat_error(q[3:7], param.target_q_)
            traj.append((ep, eq))
            good = eq < q_thr and (hand == "allegro" or ep < p_thr)
            ok = ok + 1 if good else 0
            if ok > hold:
                break
            if rule and left == 0:
                # progress is measured on the terms the success test uses, in units of its thresholds
                e = eq / q_thr + (0 if hand == "allegro" else ep / p_thr)
                if e < best - min_drop:
                    best, since = e, 0
                else:
                    since += 1
                if since >= window and ok == 0:
                    n_rec += 1
                    param.sol_guess_ = None
                    param.model_params = rule["ks"][(n_rec - 1) % len(rule["ks"])]
                    left, since, best = rule["regrasp"], 0, np.inf
    tail = np.array(traj[-20:]).mean(0)
    return dict(hand=hand, obj=obj, seed=seed, variant=variant, window=window, **({"sense": sense} if seen else {}), success=bool(steps < H),
                steps=steps, recoveries=n_rec, pos_err=float(tail[0]), quat_err=float(tail[1]),
                sec=round(time.time() - t0, 1), **({"trace": [round(float(x[1]), 4) for x in traj[::5]]}))


def safe(job):
    try:
        return trial(job)
    except Exception as e:
        return dict(hand=job[0], obj=job[1], seed=job[2], variant=job[3], window=job[4], sense=job[6], success=False, error=repr(e))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--repo", required=True)
    a.add_argument("--hands", default="allegro,trifinger")
    a.add_argument("--objects", default=",".join(OBJECTS))
    a.add_argument("--seeds", default="0-19")
    a.add_argument("--variants", default="base")
    a.add_argument("--window", default="60")
    a.add_argument("--min-drop", type=float, default=0.25)
    a.add_argument("--sense", default="exact", help=", ".join(SENSE))
    a.add_argument("--out", required=True)
    a.add_argument("--procs", type=int, default=os.cpu_count())
    a = a.parse_args()
    out = os.path.abspath(a.out)
    jobs = [(h, o, s, v, w, a.min_drop, x) for s in seeds_of(a.seeds) for x in a.sense.split(",") for v in a.variants.split(",")
            for w in ([60] if VARIANTS[v] is None else map(int, a.window.split(",")))
            for h in a.hands.split(",") for o in a.objects.split(",")]
    print(len(jobs), "trials", flush=True)
    t0, n, wins = time.time(), 0, 0
    with mp.get_context("spawn").Pool(a.procs, setup, (os.path.abspath(a.repo),)) as pool, open(out, "w") as f:
        for r in pool.imap_unordered(safe, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
            n += 1; wins += r["success"]
            if n % 20 == 0 or n == len(jobs) or "error" in r:
                print(f"{n}/{len(jobs)} success {wins} {time.time()-t0:.0f}s {r.get('error','')}", flush=True)
