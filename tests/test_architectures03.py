import sys
import unittest
from pathlib import Path
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"python"))
from architectures03 import Model, RUNS, plan, infer
from features import INPUTS


class ComparisonTests(unittest.TestCase):
    def test_holdout(self):
        jobs=plan()["jobs"]
        trained={tuple(j["profile"]) for j in jobs if j["split"] in ("train","validation")}
        held={tuple(j["profile"]) for j in jobs if j["split"]=="unseen"}
        self.assertFalse(trained & held)
        self.assertEqual(len(trained),4)
        self.assertEqual(len(held),2)
        self.assertEqual(len(jobs),len({(j["scenario"],j["seed"]) for j in jobs}))

    def test_shapes(self):
        for kind,name,_ in RUNS:
            w=len(INPUTS[name])
            m=Model(kind,w)
            x=torch.randn(3,20,w)
            y=m(x)
            self.assertEqual(y.shape,(3,))
            y.sum().backward()
            self.assertTrue(all(torch.isfinite(p.grad).all() for p in m.parameters()))
            self.assertTrue((infer(m,x)==infer(m,x)).all())
