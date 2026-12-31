"""Kaydedilmiş yerel modellerden risk puanı üret."""
import argparse
from pathlib import Path
import joblib
import pandas as pd
import torch
from baselines import dynamic_score
from dataset import inputs
from features import FEATURES, INPUTS
from lstm_model import DeadlineLSTM
from main_experiment import read
from train import MODELS
from validate_data import summarize


def load_model(name, meta, folder=MODELS):
    if name=="forest":
        model = joblib.load(folder/"forest.joblib")
        model.n_jobs = 1
        return lambda x: model.predict_proba(x.reshape(len(x),-1))[:,1]
    if name=="threshold":
        return dynamic_score
    model = DeadlineLSTM(len(INPUTS[name]),meta["config"])
    model.load_state_dict(torch.load(folder/f"{name}.pt",map_location="cpu",weights_only=True))
    model.eval()
    @torch.inference_mode()
    def predict(x):
        return model(torch.from_numpy(x)).sigmoid().numpy()
    return predict


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--model",choices=INPUTS,default="core")
    args = parser.parse_args()
    meta = read(MODELS/"training.json")
    info = meta["models"][args.model]
    s = summarize(args.csv)
    n = meta["scaler"]["length"]
    if not s["complete"] or s["invalid_cpu"] or s["rows"]<n:
        parser.error("Kesintisiz geçerli geçmiş gerekli")
    x = pd.read_csv(args.csv)[FEATURES].to_numpy()[-n:][None]
    score = load_model(args.model,meta)(inputs(x,args.model,meta["scaler"]))[0]
    print("Çevrim dışı sonraki çevrim puanı", float(score), "karar", int(score>=info["thresholds"]["f1"]))
