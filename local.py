"""Portable two-stage decision model. Prediction uses only Python's standard library."""
import json, math, re
from functools import lru_cache
from dataset import ROOT, LETTERS

WORDS = {"amt":"amount","qty":"quantity","dt":"date","id":"identifier","key":"identifier",
         "no":"number","sts":"status","state":"status","current":"latest","recent":"latest",
         "each":"per","every":"per","individual":"per","full":"whole","entire":"whole",
         "sum":"total","adjustments":"adjustment","adj":"adjustment","ingested":"loaded",
         "load":"loaded","rollup":"rolled","lines":"line","claims":"claim","payments":"paid",
         "payment":"paid","payout":"paid","allocated":"allocation","split":"allocation",
         "repeats":"repeated","copied":"repeated","copieddown":"repeated","global":"enterprise",
         "local":"source","lifecycle":"status","updated":"update","items":"item","orders":"order",
         "cost":"amount","dollars":"usd","rupees":"inr","parcels":"parcel"}
STOP=set("a an of at use and is it which was to on the this that when for from i me our in all new please be should one need want data report dashboard".split())
CONTRAST=[{"gross","net"},{"after","before"},{"source","enterprise"},{"historical","latest"},
          {"usd","inr","cad","aud","gbp","jpy","eur"},{"repeated","once","allocation","combined"}]
@lru_cache(16384)
def words(s):
    raw = re.findall("[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2",s).lower())
    return tuple(WORDS.get(w,w) for w in raw if w not in STOP)

def ratio(a,b):
    return len(a & b)/max(1,len(a))

def features(field,desc,c):
    seq=words(desc)
    d=set(seq)
    f=set(words(field))
    g=set(words(c["grain"]))
    t=set(words(c["definition"]))
    col=set(words(c["path"].split(".")[-1]))
    common=d & (g|t)
    conflict=sum(bool(d&v) and bool(t&v) and not bool(d&t&v) for v in CONTRAST)
    phrase=" "+" ".join(seq)+" "
    grain=" ".join(words(c["grain"]))
    return [len(common),ratio(d,g|t),ratio(t,d),ratio(g,d),int(bool(g) and g<=d),
            int(" per "+grain+" " in phrase), int(phrase.endswith(" per "+grain+" ")),
            int(c["state"]=="current"),ratio(f,col),ratio(f,t|col),int(f==col),conflict,
            len((t&d)-f-g),len(g-d),int("repeated" in t and "repeated" not in d),
            int("once" in d and "once" in t),int("total" in d and "total" in t),len(t-d)]

def overlap(row):
    """Simple token overlap baseline with the same alias dictionary and lifecycle filter."""
    f,d,cs=row["field"],row["description"],row["candidates"]
    query=set(words(f+" "+d))
    scores=[]
    for c in cs:
        v=set(words(" ".join([c["path"],c["definition"],c["grain"]])))
        scores.append(len(query&v) if c["state"]=="current" else -1)
    best=max(scores)
    if best<=0:return "NONE"
    if scores.count(best)>1:return "ASK"
    return LETTERS[scores.index(best)]

def linear(m,x):
    return m["bias"] + sum(a*b for a,b in zip(m["weights"],x,strict=True))

def stage(row,rank):
    fs=[features(row["field"],row["description"],c) for c in row["candidates"]]
    values=[linear(rank,x) if x[7] else -50. for x in fs]
    order=sorted(range(4),key=lambda i:values[i], reverse=True)
    a,b=order[:2]
    action_features=[len(set(words(row["description"]))),values[a],values[b],values[a]-values[b],
                     sum(v>0 for v in values),sum(x[7] for x in fs),sum(x[11] for x in fs),
                     sum(x[4] for x in fs),sum(x[5] for x in fs),sum(x[0]==fs[a][0] for x in fs)]
    action_features+=fs[a]+fs[b]+[u-v for u,v in zip(fs[a],fs[b])]
    return values,order,action_features

def predict(row,model):
    values,order,x=stage(row,model["rank"])
    node=model["route"]
    while isinstance(node,list):
        idx,limit,left,right=node
        node=left if x[idx]<=limit else right
    if max(values)==-50:return "NONE"
    if node=="MAP" and abs(values[order[0]]-values[order[1]])<1e-8:return "ASK"
    return LETTERS[order[0]] if node=="MAP" else node

def model_file():
    return json.loads((ROOT/"artifacts"/"local_model.json").read_text(encoding="utf-8"))
