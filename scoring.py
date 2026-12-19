"""Common, strict evaluation for local and transformer predictions."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse, json, random, hashlib
from dataset import DATA, LETTERS, load, save, as_sft

LABELS = set(LETTERS) | {"ASK","NONE"}

def check(text):
    stripped = text.strip() if isinstance(text,str) else ""
    return stripped if stripped in LABELS else "INVALID"

def prompt_hash(row):
    return hashlib.sha256(as_sft(row)["prompt"].encode()).hexdigest()

def pct(num,den):
    return round(100*num/den,2) if den else None

def score(rows, preds):
    if len(rows)!=len(preds) or not rows:
        raise ValueError("Need exactly one prediction for every example")
    cm = Counter()
    cats = defaultdict(list)
    groups = defaultdict(list)
    for r, raw in zip(rows,preds,strict=True):
        p=check(raw)
        a=r["answer"]
        cm[(a,p)] += 1
        cats[r["category"]].append(int(p==a))
        groups[r["group"]].append((a,p))
    n=len(rows)
    emit=sum(v for (_,p),v in cm.items() if p in set(LETTERS))
    gold=sum(v for (a,_),v in cm.items() if a in set(LETTERS))
    right=sum(cm[(l,l)] for l in LETTERS)
    unsafe=sum(v for (a,p),v in cm.items() if a in ("ASK","NONE") and p in set(LETTERS))
    invalid=sum(v for (_,p),v in cm.items() if p=="INVALID")
    hit=sum(cm[(l,l)] for l in LABELS)
    return {"n":n, "correct":hit, "exact_pct":pct(hit,n), "on_answerable_pct":pct(right,gold),
            "ask_recall_pct":pct(cm[("ASK","ASK")],sum(v for (a,_),v in cm.items() if a=="ASK")),
            "none_recall_pct":pct(cm[("NONE","NONE")],sum(v for (a,_),v in cm.items() if a=="NONE")),
            "automatic_selection_pct":pct(emit,n), "precision_if_selected_pct":pct(right,emit),
            "wrong_selections":emit-right, "false_selection_on_ask_or_none_pct":pct(unsafe,n-gold),
            "invalid_outputs":invalid, "all_group_decisions_correct_pct":
            pct(sum(all(a==p for a,p in g) for g in groups.values()),len(groups)),
            "by_category_pct":{k:pct(sum(v),len(v)) for k,v in sorted(cats.items())}}

def paired(rows,base,adapted):
    """Resample whole scenario groups, since a group's decisions share candidates."""
    delta=defaultdict(list)
    for r,b,a in zip(rows,base,adapted,strict=True):
        delta[r["group"]].append(int(r["answer"]==check(a))-int(r["answer"]==check(b)))
    vals=[(sum(v),len(v)) for v in delta.values()]
    rng=random.Random(2026)
    ds=[]
    for _ in range(3000):
        s=rng.choices(vals,k=len(vals))
        ds.append(100*sum(t for t,n in s)/sum(n for t,n in s))
    ds.sort()
    return {"difference_pp":round(100*sum(t for t,n in vals)/len(rows),2),
            "descriptive_group_bootstrap_95_pp":[round(ds[75],2),round(ds[2924],2)],
            "groups":len(vals)}

def predictions(rows, filename):
    objects=[json.loads(s) for s in Path(filename).read_text(encoding="utf-8").splitlines()]
    idx={o["id"]:o for o in objects}
    if len(idx)!=len(objects) or set(idx)!={r["id"] for r in rows}:
        raise ValueError("Repeated, missing or unexpected prediction IDs")
    if any(idx[r["id"]]["prompt_hash"]!=prompt_hash(r) for r in rows):
        raise ValueError("Prompts changed. Regenerate outputs using the same dataset.")
    return [idx[r["id"]]["prediction"] for r in rows]

def report(rows,a,b):
    return {"reference":score(rows,a), "challenger":score(rows,b),"paired":paired(rows,a,b)}

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("reference")
    ap.add_argument("challenger")
    ap.add_argument("--split",choices=["test","dev","stress"],default="test")
    args=ap.parse_args()
    rows=load(args.split)
    print(json.dumps(report(rows,predictions(rows,args.reference),predictions(rows,args.challenger)),indent=2))
