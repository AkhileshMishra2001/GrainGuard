"""Fit local comparators only. Do not present this as a transformer fine-tune."""
import json, argparse
from dataset import ROOT, load, save, LETTERS
from scoring import report, prompt_hash
from local import features, stage, predict, overlap

def fit(rows):
    from sklearn.linear_model import LogisticRegression
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.model_selection import GroupKFold
    import numpy as np
    def ranker(batch):
        X,y=[],[]
        for row in batch:
            if row["answer"] not in set(LETTERS):continue
            for k,c in zip(LETTERS,row["candidates"]):
                X.append(features(row["field"],row["description"],c))
                y.append(int(k==row["answer"]))
        reg=LogisticRegression(C=1,max_iter=2000,random_state=27).fit(X,y)
        return {"weights":reg.coef_[0].tolist(),"bias":reg.intercept_[0].item()}
    X=[None]*len(rows)
    # Train the action policy on out-of-fold ranker outputs.
    for train,hold in GroupKFold(5).split(rows,groups=[r["domain"] for r in rows]):
        rank=ranker([rows[i] for i in train])
        for i in hold:X[i]=stage(rows[i],rank)[2]
    y=["MAP" if r["answer"] in set(LETTERS) else r["answer"] for r in rows]
    clf=DecisionTreeClassifier(max_depth=5,min_samples_leaf=14,random_state=27).fit(X,y)
    tree=clf.tree_
    def export(i):
        if tree.children_left[i]<0:return str(clf.classes_[np.argmax(tree.value[i])])
        return [int(tree.feature[i]),float(tree.threshold[i]),export(tree.children_left[i]),export(tree.children_right[i])]
    return {"rank":ranker(rows),"route":export(0)}

def evaluate(split,model):
    rows=load(split)
    a=[overlap(r) for r in rows]
    b=[predict(r,model) for r in rows]
    for name,pred in [("overlap",a),("local",b)]:
        save(ROOT/"artifacts"/f"{name}_{split}.jsonl",
             [dict(id=r["id"],prompt_hash=prompt_hash(r),prediction=x) for x,r in zip(pred,rows)])
    out=report(rows,a,b)
    (ROOT/"artifacts"/f"results_{split}.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    print(split,json.dumps(out,indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--evaluate",nargs="+",default=["dev"],choices=["dev","test","stress"])
    args=ap.parse_args()
    m=fit(load("train"))
    (ROOT/"artifacts").mkdir(exist_ok=True)
    (ROOT/"artifacts"/"local_model.json").write_text(json.dumps(m,indent=2)+"\n",encoding="utf8")
    for s in args.evaluate:evaluate(s,m)
