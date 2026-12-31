"""Model kontrolleri geçici verilerle yapılır."""
import sys
import tempfile
from pathlib import Path
import unittest
import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"python"))
from main_experiment import make_plan, read
from features import FEATURES, INPUTS, LSTMS
from preprocess import windows
from dataset import inputs
from lstm_model import DeadlineLSTM
from predict import load_model
from evaluate import metrics


class TestModels(unittest.TestCase):
    def test_plan(self):
        jobs = make_plan()["jobs"]
        sets = {s:{j["seed"] for j in jobs if j["split"]==s}
                for s in ("train","validation","test","unseen")}
        self.assertEqual(len(set.union(*sets.values())),sum(map(len,sets.values())))
        held = {j["scenario"] for j in jobs if j["split"]=="unseen"}
        self.assertFalse(held & {j["scenario"] for j in jobs if j["split"]=="train"})
        self.assertEqual(len(jobs),80)

    def test_windows(self):
        t = np.arange(34)
        df = pd.DataFrame({f:t for f in FEATURES}).assign(sample_id=t, session_id="x",scenario_id="S00",
             cpu_valid=1, deadline_miss=t%2, feature_available_time_us=t+1, release_time_us=t+2,
             start_time_us=t+3,absolute_deadline_us=t+4)
        block = windows(df,30)
        np.testing.assert_array_equal(block["x"][0,:,0],np.arange(30))
        np.testing.assert_array_equal(block["y"],[0,1,0,1])
        df.loc[30,FEATURES]=999
        np.testing.assert_array_equal(windows(df,30)["x"][0],block["x"][0])
        df.loc[30,"session_id"]="y"
        with self.assertRaises(ValueError):
            windows(df,30)

    def test_saved_models(self):
        cfg=read(ROOT/"configs/model.json")
        torch.set_num_threads(1)
        scaler=dict(features=FEATURES,length=30,mean=np.zeros(7),scale=np.ones(7))
        with tempfile.TemporaryDirectory() as temp:
            for name in LSTMS:
                x = inputs(np.zeros((3,30,7)),name,scaler)
                model = DeadlineLSTM(len(INPUTS[name]),cfg).eval()
                y = model(torch.from_numpy(x)).sigmoid().detach().numpy()
                self.assertEqual(y.shape,(3,))
                torch.save(model.state_dict(),Path(temp)/f"{name}.pt")
                np.testing.assert_allclose(y,load_model(name,dict(config=cfg),Path(temp))(x),atol=1e-6)

    def test_metrics(self):
        r=metrics(np.array([1,0,0,1]),np.array([.6,.6,.4,.3]),.5,np.ones(4),np.zeros(4),5)
        self.assertEqual((r["fpr"],r["recall"],r["f1"],r["coverage"]),(.5,.5,.5,.8))
