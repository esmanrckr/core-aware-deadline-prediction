"""Seçim verileriyle tohum paylaşmayan yeni oturumlar. Etiketler seçime girmez."""
import argparse
import random
from main_experiment import ROOT, OUT, read, run
from validate_data import require

FRESH = ROOT/"data/raw/independent02"


def new_plan():
    old = read(OUT/"plan.json")
    cfg = old["config"].copy()
    opt = read(ROOT/"configs/optimization.json")
    used = {j["seed"] for j in old["jobs"]}
    profiles = {j["scenario"]:j["profile"] for j in old["jobs"]}
    jobs = []
    cfg.update(train=[], validation=[], test=opt["test"], unseen=opt["unseen"], order_seed=opt["order_seed"])
    for part in ("test", "unseen"):
        for seed in cfg[part]:
            require(seed not in used, "Tekrarlı seed")
            used.add(seed)
            for key in cfg["profiles" if part=="test" else "held_profiles"]:
                jobs.append(dict(split=part,seed=seed,scenario=key,profile=profiles[key]))
    random.Random(cfg["order_seed"]).shuffle(jobs)
    return dict(config=cfg, jobs=jobs)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", required=True)
    run(p.parse_args().port, FRESH, new_plan())
