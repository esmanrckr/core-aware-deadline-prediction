import numpy as np
from sklearn.ensemble import RandomForestClassifier


def dynamic_score(x):
    # En son marj ve yakın geçmişteki tepki süresi oynaklığı.
    response = x[:, -10:, 0]
    margin = x[:, -1, 3]
    projected = response.mean(axis=1) + response.std(axis=1)
    deadline = response[:, -1] + margin
    return (projected - deadline - margin) / (2*deadline)


def forest(x, y, cfg):
    model = RandomForestClassifier(n_estimators=cfg["trees"], min_samples_leaf=cfg["min_leaf"],
                                   class_weight="balanced", random_state=cfg["seed"], n_jobs=cfg["threads"])
    return model.fit(x.reshape(len(x), -1), y)
