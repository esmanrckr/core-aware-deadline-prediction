"""Ölçekleme parametreleri eğitim satırlarından sabittir."""
import numpy as np
import torch
from torch.utils.data import TensorDataset
from features import FEATURES, select


def inputs(x, name, scaler):
    if scaler["features"] != FEATURES or x.shape[1:] != (scaler["length"], len(FEATURES)):
        raise ValueError("Özellik dizisi veya uzunluk uyuşmuyor")
    if name == "threshold":
        return select(x, name)
    return select((x-scaler["mean"])/scaler["scale"], name).astype(np.float32)


def dataset(block, name, scaler):
    x = inputs(block["x"], name, scaler)
    return TensorDataset(torch.from_numpy(x), torch.as_tensor(block["y"], dtype=torch.float32))
