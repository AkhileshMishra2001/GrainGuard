"""Read-only catalog search, model-based selection, and contract checks."""
import csv, re, sqlite3
from dataset import DATA, LETTERS
from local import model_file, predict, words
from scoring import check

DEFAULT="paid_amount"
REQUEST="Net paid total once per claim"
ORIGINAL="mart.claims.paid_amount"
REPLACEMENT="finance.settlement.net_paid_usd"
MODEL=model_file()

def read_catalog(file):
    with open(file,encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    paths=set()
    for r in rows:
        for key in ("path","grain","definition","state"):
            if not r.get(key) or any(z in r[key] for z in ["\n","\r","|"]):
                raise ValueError("Every metadata field must be nonempty and on one line without pipes")
        if r["state"] not in ("current","retired") or r["path"].lower() in paths:
            raise ValueError("Use unique paths and lifecycle current or retired")
        paths.add(r["path"].lower())
    return rows

def discovery(field,desc,catalog):
    """Preserve every exact hit. Use alias and context evidence for the four-way decision."""
    q=set(words(field))
    d=set(words(desc))
    names=[]
    candidates=[]
    for c in catalog:
        name=c["path"].split(".")[-1]
        col=set(words(name))
        meta=set(words(c["definition"]+" "+c["grain"]))
        same=name.casefold()==field.casefold()
        if same:names.append(c)
        if not same and not q & (meta|col):continue
        weight=3*len(q&col)+2*len(q&meta)+len(d&meta)+int(same)
        candidates.append(((c["state"]=="current",weight),c))
    candidates.sort(key=lambda x:x[0],reverse=True)
    return names,[c for _,c in candidates]

def compare(old,new):
    prev={r["path"]:r for r in old}
    after={r["path"]:r for r in new}
    out=[]
    for path in sorted(prev.keys()|after.keys()):
        a,b=prev.get(path),after.get(path)
        if a==b:continue
        out.append({"path":path, "old":a, "new":b,
                    "change":"added" if not a else "removed" if not b else
                    "grain changed" if a["grain"]!=b["grain"] else "metadata changed"})
    return out

def lookup(field,description,catalog,model_fn=None):
    field,description=field.strip(),description.strip()
    if not field or len(field)>120 or len(description)>500 or any(s in field+description for s in ["|","\r","\n"]):
        raise ValueError("Supply a short field name and optional one-line meaning, without pipes.")
    names,pool=discovery(field,description,catalog)
    available=[c for c in pool if c["state"]=="current"]
    shortlist=pool[:4]
    decision="NONE"
    raw=None
    why="No current candidate has matching field evidence in this catalog."
    chosen=None
    if not description and available:
        decision="ASK"
        why="What should one row represent? Specify the business meaning before using a field."
    elif available and len(shortlist)<4:
        decision="ASK"
        why="Fewer than four candidates. Review the evidence manually. This model needs four choices."
    elif available:
        row=dict(field=field,description=description,candidates=shortlist)
        raw=check(model_fn(row) if model_fn else predict(row,MODEL))
        decision=raw
        if raw in set(LETTERS):
            c=shortlist[LETTERS.index(raw)]
            t=set(words(description))
            # Conservative vetoes are separate from benchmark predictions.
            if c["state"]!="current":
                decision,why="NONE","Retired source blocked."
            elif "repeated" in words(c["definition"]) and not ("repeated" in t and "display" in t):
                decision,why="ASK","This value repeats across rows. Confirm a display-only use or switch to a unique source."
            elif any(k in t and k not in set(words(c["path"]+" "+c["definition"])) for k in
                     ("usd","inr","cad","aud","eur","gbp","jpy","gross","net","historical","enterprise","source")):
                decision,why="NONE","A requested attribute is missing from the selected column's metadata."
            elif any("per "+g in description.lower() and g!=c["grain"].lower()
                    for g in ["claim","service line","member"] if not (g=="claim" and "per claim month" in description.lower())):
                decision,why="ASK","The proposed row grain conflicts with the request. Verify the business key."
            else:
                chosen=c
                why="The catalog describes "+c["definition"]+". Verify the key and totals before switching."
                if "repeated" in words(c["definition"]):
                    why="Display only. This measure repeats and must never be summed directly."
        elif raw=="ASK":why="Which grain, lifecycle event or identifier scope should the result use?"
        elif raw=="NONE":why="No shortlisted field reliably supports the supplied definition."
        else:decision,why="ASK","Unrecognized model output. Manual review required."
    return dict(field=field,description=description,exact=names,candidates=shortlist,
                pool=len(pool),raw=raw,decision=decision,chosen=chosen,reason=why)

def prove(mismatch=False):
    """Run fixed SQL over a documented fixture, never over submitted text."""
    db=sqlite3.connect(":memory:")
    try:
        db.executescript((DATA/"proof.sql").read_text(encoding="utf-8"))
        if mismatch:
            # Preserve the grand total so only reconciliation by key catches the corruption.
            db.execute("UPDATE settlement SET net_paid_usd = net_paid_usd + CASE claim_id WHEN 'CL-01' THEN -10 WHEN 'CL-03' THEN 10 ELSE 0 END")
        checks={"old":"SELECT SUM(paid_amount) FROM previous_snapshot",
                "naive":"SELECT SUM(paid_amount) FROM claims",
                "distinct":"SELECT SUM(DISTINCT paid_amount) FROM claims",
                "fixed":"SELECT SUM(net_paid_usd) FROM settlement",
                "allocated":"SELECT SUM(paid_amount) FROM service",
                "n":"SELECT COUNT(*) FROM claims",
                "keys":"SELECT COUNT(DISTINCT claim_id) FROM claims",
                "duplicate_keys":"SELECT COUNT(*) FROM (SELECT claim_id FROM settlement GROUP BY claim_id HAVING COUNT(*) <> 1)",
                "mismatches":"""WITH diff AS (
                    SELECT claim_id,paid_amount FROM previous_snapshot
                    EXCEPT SELECT claim_id,net_paid_usd FROM settlement
                  ), extra AS (
                    SELECT claim_id,net_paid_usd FROM settlement
                    EXCEPT SELECT claim_id,paid_amount FROM previous_snapshot
                  ) SELECT COUNT(*) FROM (SELECT claim_id FROM diff UNION SELECT claim_id FROM extra)"""}
        vals={k:db.execute(query).fetchone()[0] for k,query in checks.items()}
        vals["passed"]=vals["mismatches"]==vals["duplicate_keys"]==0 and vals["fixed"]==vals["old"]
        vals["impact_pct"]=round((vals["naive"]/vals["old"]-1)*100,1)
        vals["checks"]=checks
        vals["rows"]=db.execute("""SELECT p.claim_id,p.paid_amount,COUNT(c.line_id),
            SUM(c.paid_amount),f.net_paid_usd FROM previous_snapshot p
            JOIN claims c USING (claim_id) JOIN settlement f USING (claim_id)
            GROUP BY p.claim_id ORDER BY p.claim_id""").fetchall()
        return vals
    finally:db.close()

def review(field,desc,before=False,mismatch=False,model_fn=None,custom=None):
    old=read_catalog(DATA/"catalog_before.csv")
    new=read_catalog(DATA/"catalog.csv")
    cat=custom if custom is not None else old if before else new
    resp=lookup(field,desc,cat,model_fn)
    resp.update(size=len(cat),mode="custom" if custom is not None else "before" if before else "after",
                changes=compare(old,new) if custom is None and not before else [],proof=None)
    if custom is None and field.strip().casefold()==DEFAULT and not before:
        proof=prove(mismatch)
        resp["proof"]=proof
        resp["verified"]=bool(resp["chosen"] and resp["chosen"]["path"]==REPLACEMENT and proof["passed"])
        if resp["chosen"] and resp["chosen"]["path"]==REPLACEMENT and not proof["passed"]:
            resp.update(decision="BLOCK",reason="The total matches, but the new values disagree by claim ID. Keep the old mapping and investigate.")
    return resp
