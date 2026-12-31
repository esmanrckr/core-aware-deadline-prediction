"""Supplemental profiles share wire ID S01. Use profile and alias in plan.json."""
import random
from main_experiment import ROOT, OUT, read, run

DATA = ROOT/"data/raw/architectures03"


def plan():
    cfg = read(OUT/"plan.json")["config"]
    profiles = read(ROOT/"configs/experiments.json")["scenarios"]
    extra = [[80,60,"random","constant"],[65,85,"constant","random"],
             [75,80,"step","burst"],[85,65,"ramp","periodic"]]
    cfg.update(train=[9511,9512,9513,9514],validation=[9521,9522],test=[9531],
               unseen=[9541,9542],order_seed=9530, supplemental=extra)
    jobs = []
    for part in ("train","validation"):
        for i,seed in enumerate(cfg[part]):
            j = i if part=="train" else 2*i
            jobs.append(dict(split=part,seed=seed,scenario="S01",alias=f"A{j+1}",profile=extra[j]))
    rest = [dict(split=part,scenario=k,seed=s,profile=profiles[k])
            for part in ("test","unseen") for s in cfg[part]
            for k in cfg["profiles" if part=="test" else "held_profiles"]]
    random.Random(cfg["order_seed"]).shuffle(rest)
    return dict(config=cfg,jobs=jobs+rest)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",required=True)
    run(parser.parse_args().port,DATA,plan())
