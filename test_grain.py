import io, contextlib, json, tempfile, threading, unittest, urllib.request
from pathlib import Path
from app import server
from engine import compare, read_catalog, review, DEFAULT, REQUEST, ORIGINAL, REPLACEMENT, prove
from dataset import as_sft, load, DATA, ROOT, records
from local import predict, model_file, overlap
from scoring import check, score, predictions, report
from hf_eval import identify, run_split
from reconcile import compare_snapshots
class Tests(unittest.TestCase):
    def test_rebuild(self):
        seen=set()
        for name,n in [("train",1800),("dev",180),("test",270)]:
            src=load(name)
            self.assertEqual(len(src),n)
            self.assertEqual(src,json.loads(json.dumps(records(name))))
            for r in src:
                p=as_sft(r)["prompt"]
                self.assertNotIn(p,seen)
                seen.add(p)
                self.assertNotEqual(check(r["answer"]),"INVALID")
                self.assertEqual(len(set(c["path"] for c in r["candidates"])),4)
                if r["answer"] in set("ABCD"):
                    self.assertEqual(r["candidates"]["ABCD".index(r["answer"])]["state"],"current")
        self.assertEqual([as_sft(r) for r in load("train")], load("GrainGuard_train"))
    def test_no_shared_domain(self):
        groups=[{r["domain"] for r in load(k)} for k in ("train","dev","test")]
        self.assertEqual(sum(len(g) for g in groups),len(set.union(*groups)))
    def test_policy(self):
        self.assertEqual(review(DEFAULT,"")["decision"],"ASK")
        self.assertEqual(len(review(DEFAULT,"")["exact"]),4)
        self.assertEqual(review(DEFAULT,REQUEST,before=True)["chosen"]["path"],ORIGINAL)
        self.assertEqual(review(DEFAULT,REQUEST)["chosen"]["path"],REPLACEMENT)
        self.assertTrue(review(DEFAULT,REQUEST)["verified"])
        self.assertEqual(review(DEFAULT,"Paid for each individual service line")["chosen"]["path"],"mart.service.paid_amount")
        self.assertEqual(review("loyalty_points","Reward points earned")["decision"],"NONE")
        self.assertEqual(review(DEFAULT,REQUEST,mismatch=True)["decision"],"BLOCK")
    def test_validator(self):
        for result in ["not-an-id","A","B"]:
            self.assertIsNone(review(DEFAULT,REQUEST,model_fn=lambda _:result)["chosen"])
        self.assertEqual(review(DEFAULT,REQUEST,model_fn=lambda _:"C")["chosen"]["path"],REPLACEMENT)
    def test_catalog(self):
        old,new=[read_catalog(DATA/(n+".csv")) for n in ("catalog_before","catalog")]
        self.assertEqual({c["change"] for c in compare(old,new)},{"added","grain changed"})
        self.assertIsNone(review(DEFAULT,REQUEST,custom=new)["proof"])
    def test_sql(self):
        good=prove()
        self.assertEqual([good[k] for k in ("old","naive","distinct","fixed","allocated")],[320,600,200,320,320])
        self.assertTrue(good["passed"])
        bad=prove(True)
        self.assertEqual(bad["old"],bad["fixed"])
        self.assertEqual(bad["mismatches"],2)
        self.assertFalse(bad["passed"])
    def test_reconcile(self):
        def run(name):
            return compare_snapshots(DATA/"old.csv",DATA/(name+".csv"),["claim_id"],["claim_id"],"paid_amount","net_paid_usd")
        self.assertEqual(run("shifted")["changed_values_on_unique_shared_keys"],2)
        self.assertEqual(run("repeated")["decision"],"BLOCK")
        self.assertEqual(run("new")["decision"],"PASS")
    def test_eval(self):
        self.assertEqual(check(" A "),"A")
        self.assertEqual(check("A and B"),"INVALID")
        model=model_file()
        for split in ("dev","test","stress"):
            src=load(split)
            a=[overlap(r) for r in src]
            b=[predict(r,model) for r in src]
            self.assertEqual(b,predictions(src,ROOT/"artifacts"/f"local_{split}.jsonl"))
            self.assertEqual(report(src,a,b),json.loads((ROOT/"artifacts"/f"results_{split}.json").read_text()))
    def test_fake_writer(self):
        class Fake:
            info={"test":True}
            def batch(self,rows):return ["NONE"]*len(rows)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            with self.assertRaises(ValueError):identify(d)
            out=d/"mock.jsonl"
            src=load("dev")[:7]
            with contextlib.redirect_stdout(io.StringIO()):run_split(Fake(),src,out,3)
            self.assertEqual(predictions(src,out),["NONE"]*7)
    def test_http(self):
        with server(0) as serv:
            th=threading.Thread(target=serv.serve_forever,daemon=True)
            th.start()
            try:
                url=f"http://127.0.0.1:{serv.server_port}/"
                self.assertIn(b"GrainGuard",urllib.request.urlopen(url,timeout=3).read())
                r=urllib.request.Request(url+"review",data=json.dumps(dict(field=DEFAULT,description=REQUEST)).encode(),headers={"Content-Type":"application/json"})
                result=json.load(urllib.request.urlopen(r,timeout=3))
                self.assertTrue(result["verified"])
            finally:serv.shutdown();th.join()
if __name__=="__main__":unittest.main()
