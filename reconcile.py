"""Compare two authorized snapshots at a declared unique key. No raw values leave the process."""
import argparse, csv, json
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path

def summary(path,keys,measure):
    unique={}
    duplicates=set()
    n=0
    total=Decimal(0)
    with Path(path).open("r",encoding="utf-8-sig",newline="") as f:
        rows=csv.DictReader(f)
        if not rows.fieldnames or len(set(rows.fieldnames))!=len(rows.fieldnames) or not set(keys+[measure]).issubset(rows.fieldnames):
            raise ValueError("Check the CSV headers, keys and amount field")
        for i,r in enumerate(rows,2):
            k=tuple((r[x] or "").strip() for x in keys)
            if not all(k):raise ValueError(f"Blank key at row {i}")
            try:val=Decimal((r[measure] or "").strip())
            except InvalidOperation as exc:raise ValueError(f"Invalid amount at row {i}") from exc
            if not val.is_finite() or val.as_tuple().exponent < -8 or val.adjusted()>22:
                raise ValueError(f"Use finite decimal amounts with at most 8 decimals and 23 integer digits at row {i}")
            if k in unique:duplicates.add(k)
            unique[k]=val
            total+=val
            n+=1
    if n==0:raise ValueError("Empty snapshot. Nothing can be verified.")
    return unique,duplicates,dict(rows=n,keys=len(unique),duplicated_keys=len(duplicates),total=str(total))

def compare_snapshots(left,right,oldkeys,newkeys,oldvalue,newvalue):
    if len(oldkeys)!=len(newkeys) or not oldkeys:raise ValueError("Supply corresponding keys in the same order")
    with localcontext() as ctx:
        ctx.prec=48
        a,da,x=summary(left,oldkeys,oldvalue)
        b,db,y=summary(right,newkeys,newvalue)
        changed=sum(a[k]!=b[k] for k in (a.keys() & b.keys())-da-db)
        missing=len(a.keys()-b.keys())
        extra=len(b.keys()-a.keys())
        return {"before":x,"after":y,"missing_keys":missing,"new_keys":extra,
                "changed_values_on_unique_shared_keys":changed,
                "decision":"BLOCK" if da or db or missing or extra or changed else "PASS"}

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("previous")
    ap.add_argument("proposed")
    ap.add_argument("--old-key",default="claim_id")
    ap.add_argument("--new-key",default="claim_id")
    ap.add_argument("--old-value",default="paid_amount")
    ap.add_argument("--new-value",default="net_paid_usd")
    a=ap.parse_args()
    results=compare_snapshots(a.previous,a.proposed,a.old_key.split(","),a.new_key.split(","),a.old_value,a.new_value)
    print(json.dumps(results,indent=2))
    raise SystemExit(1 if results["decision"]=="BLOCK" else 0)
