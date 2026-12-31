import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from evaluate_optimized import reduction
from features import LSTMS, FEATURES
from fresh_sessions import new_plan
from optimize import features, rolling, Network, infer, tensor, read, OUT, CFG


class OptimizationTests(unittest.TestCase):
    def test_separate(self):
        jobs = new_plan()["jobs"]
        old = read(OUT/"plan.json")["jobs"]
        self.assertEqual(len(jobs),36)
        self.assertFalse({j["seed"] for j in jobs} & {j["seed"] for j in old})
        self.assertFalse({j["scenario"] for j in jobs if j["split"]=="unseen"} &
                         {j["scenario"] for j in old if j["split"] in ("train","validation")})

    def test_history(self):
        np.testing.assert_allclose(rolling(np.array([[1,2,4,6]]),2),[[1,1.5,3,5]])
        cfg = dict(length=10,derived=True,phase=True)
        data = dict(x=np.ones((2,50,len(FEATURES))),phase=np.zeros((2,50)))
        data["x"][1,-1] = 6
        data["phase"][1,-1] = .25
        for name in LSTMS:
            a,cols = features(data,name,cfg)
            np.testing.assert_equal(a[0,:-1],a[1,:-1])
            self.assertEqual("gap" in cols,name=="core")
            self.assertEqual("total_cpu_usage_percent" in cols,name=="total")

    def test_variants(self):
        opt = read(CFG)
        for row in opt["trials"]:
            cfg = dict(zip(opt["fields"],row))
            x = tensor(np.ones((2,cfg["length"],4)),0,1)
            scores = infer(Network(4,cfg),x)
            self.assertEqual(scores.shape,(2,))
            self.assertTrue(np.isfinite(scores).all())

    def test_recall_guard(self):
        base = dict(recall=.85,fpr=.1)
        self.assertIsNone(reduction(base,dict(recall=.80,fpr=.01),.03))
        self.assertAlmostEqual(reduction(base,dict(recall=.84,fpr=.08),.03),.2)
