"""Quick regression checks (a few minutes, no Monte Carlo campaigns). Run from code/:  python3 tests/test_kmc.py
Also runs under pytest. Checks the thresholds and their limit cases, the admissibility filter of the headroom
procedure, the acceptance fallback, the reproduction of the tutorial calibration and Bayesian update, the
denominators of the reliability criterion, and the uniqueness of the conditions of Table S3-5b."""
import json, math, os, sys, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.dirname(HERE); sys.path.insert(0, CODE)
import kmc_model as km

def test_thresholds_and_limits():
    p = dict(km.P)
    assert 0 <= km.K_need(p) <= 1 and 0 <= km.K_haz(p) <= 1
    q = dict(p, lamT=0.0); assert km.K_haz(q) == 0.0                       # no test hazard: no exposure threshold
    q = dict(p, ml=0.0, mb=0.05); assert math.isinf(km.K_need(q))           # ml = 0, mb below target: infeasible
    q = dict(p, ml=0.0, mb=0.85); assert km.K_need(q) == 0.0                # ml = 0, mb already above target
    q = dict(p, mb=0.05, ml=0.60); assert math.isinf(km.K_need(q))          # mb + ml < M_req: infeasible
    for K in (0.0, 0.5, 1.0):
        for M in (0.0, 0.5, 1.0):
            for a in "SET":
                fk, fm, h = km.rates(K, M, a, p)
                assert float(fk) >= 0 and float(fm) >= 0 and float(h) >= 0

def test_inadmissible_test_excluded():
    p = dict(km.P, eT=0.80, lamT=1.5)                                       # T teaches most but its hazard is 0.96/BU
    a = km.policy_procedure(0.20, 0.10, {}, p=p, haz_max=0.05, wait_haz=True)
    assert a != "T" and float(km.rates(0.20, 0.10, a, p)[2]) <= 0.05
    a = km.policy_procedure(0.80, 0.85, {}, p=dict(km.P, lamT=1.5), haz_max=0.05, wait_haz=True)   # in X_f, test above limit
    assert a != "T"

def test_tutorial_calibration_and_update():
    import shutil, tempfile
    src = os.path.join(CODE, "tutorial"); old = {f: json.load(open(os.path.join(src, f))) for f in ("calib.json", "update.json")}
    tmp = tempfile.mkdtemp(); t = os.path.join(tmp, "tutorial")                # run on a copy: archived results stay untouched
    shutil.copytree(src, t); shutil.copy(os.path.join(CODE, "kmc_model.py"), tmp)
    for s in ("calib.py", "update.py"):
        subprocess.run([sys.executable, s], cwd=t, check=True, capture_output=True)
    def close(a, b):
        if isinstance(a, dict): return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
        if isinstance(a, list): return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
        if isinstance(a, float) or isinstance(b, float): return abs(a - b) <= 1e-9 * max(1.0, abs(a))
        return a == b
    for f, o in old.items():
        assert close(o, json.load(open(os.path.join(t, f)))), f        # equal up to floating-point rounding
    shutil.rmtree(tmp)
    u = old["update.json"]; assert abs(u["after"][1] - 1.6205) < 0.01 and abs(u["exposure"] - 0.187) < 0.001

def test_reliability_denominators():
    c = json.load(open(os.path.join(CODE, "rev1", "stopping2.json")))["conditions"]["0.03|0.0|headroom"]
    q = c["criterion_distinct3"]
    assert q["n_defined"] + q["n_undefined"] == q["n_all"] == c["decisions"] == 4813
    a_all = (q["n_defined"] * q["agree_defined"] + q["n_undefined"] * q["agree_undefined"]) / q["n_all"]
    assert abs(a_all - q["agree_all"]) < 1e-12
    o = q["share_outside"] * q["agree_outside"] + (1 - q["share_outside"]) * q["agree_inside"]
    assert abs(o - q["agree_defined"]) < 1e-9
    assert sum(s["n"] for s in q["stages"]) == q["n_defined"]

def test_bias_conditions_unique():
    B = json.load(open(os.path.join(CODE, "rev1", "bias_safeguards.json")))
    keys = [(r["sd_team"], r["review"], r["rho"], r["sd_rev"], r["margin"]) for r in B["results"]]
    assert len(keys) == len(set(keys)) == 58
    for r in B["results"]:
        k = round(r["premature"] * B["runs"]); assert abs(k / B["runs"] - r["premature"]) < 1e-12

if __name__ == "__main__":
    fs = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in fs:
        f(); print("ok", f.__name__)
    print(f"{len(fs)} checks passed")
