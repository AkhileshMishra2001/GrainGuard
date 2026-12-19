"""Optional evaluation of the unmodified base or an extracted Adaption checkpoint.
Text-only inputs. Requires the packages in requirements-hf.txt and access to base weights.
"""
import argparse, json
from pathlib import Path
from dataset import ROOT, as_sft, load, save
from scoring import score, prompt_hash
BASE="Qwen/Qwen3.5-0.8B"

def identify(folder):
    if folder is None:return "base"
    if (folder/"adapter_config.json").is_file() and (folder/"adapter_model.safetensors").is_file():
        return "adapter"
    if (folder/"config.json").is_file() and list(folder.glob("*.safetensors")):return "full"
    raise ValueError("Point --checkpoint at the extracted directory containing adapter_config.json + adapter_model.safetensors or a full Transformers checkpoint.")

class Runner:
    def __init__(self,base,checkpoint=None):
        self.kind=identify(checkpoint)
        import torch
        import transformers as tr
        self.torch=torch
        self.tokenizer=tr.AutoTokenizer.from_pretrained(base,padding_side="left",trust_remote_code=False)
        if self.tokenizer.pad_token_id is None:self.tokenizer.pad_token=self.tokenizer.eos_token
        source=str(checkpoint) if self.kind=="full" else base
        config=tr.AutoConfig.from_pretrained(source,trust_remote_code=False)
        cls=tr.AutoModelForImageTextToText if getattr(config,"vision_config",None) is not None else tr.AutoModelForCausalLM
        dtype=(torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16) if torch.cuda.is_available() else torch.float32
        self.model=cls.from_pretrained(source,device_map="auto",dtype=dtype,trust_remote_code=False,use_safetensors=True)
        if self.kind=="adapter":
            from peft import PeftModel
            cfg=json.loads((checkpoint/"adapter_config.json").read_text(encoding="utf-8"))
            expected=cfg.get("base_model_name_or_path")
            if expected and expected != base:
                print("Verify the exact base. The adapter metadata names",expected,"and you selected",base)
            self.model=PeftModel.from_pretrained(self.model,str(checkpoint),is_trainable=False)
        self.model.eval()
        self.info={"base":base,"mode":self.kind,"transformers":tr.__version__,"torch":str(torch.__version__),
                   "dtype":str(dtype),"greedy":True,"max_new_tokens":12,"enable_thinking":False,
                   "base_revision":getattr(self.tokenizer,"init_kwargs",{}).get("_commit_hash")}
    def batch(self,rows):
        messages=[[dict(role="user",content=as_sft(dict(r,answer=""))["prompt"])] for r in rows]
        texts=[self.tokenizer.apply_chat_template(m,tokenize=False,add_generation_prompt=True,
                 enable_thinking=False) for m in messages]
        batch=self.tokenizer(texts,padding=True,add_special_tokens=False,return_tensors="pt",
                             return_token_type_ids=False).to(self.model.device)
        with self.torch.inference_mode():
            outs=self.model.generate(**batch,max_new_tokens=12,do_sample=False,
                                     pad_token_id=self.tokenizer.pad_token_id)
        return [s.strip() for s in self.tokenizer.batch_decode(outs[:,batch["input_ids"].shape[1]:],skip_special_tokens=True)]
    def __call__(self,row):
        return self.batch([row])[0]

def run_split(runner,rows,destination,size):
    preds=[]
    for i in range(0,len(rows),size):
        part=rows[i:i+size]
        outputs=runner.batch(part)
        for r,out in zip(part,outputs,strict=True):
            preds.append(dict(id=r["id"],prompt_hash=prompt_hash(r),prediction=out))
        if i==0 or (i//size+1)%10==0:print(len(preds),"/",len(rows),flush=True)
    save(destination,preds)
    out=score(rows,[p["prediction"] for p in preds])
    destination.with_suffix(".metrics.json").write_text(json.dumps(dict(settings=runner.info,metrics=out),indent=2),encoding="utf-8")
    print(destination, json.dumps(out,indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--base",default=BASE)
    ap.add_argument("--checkpoint",type=Path)
    ap.add_argument("--batch-size",type=int,default=4)
    ap.add_argument("--splits",nargs="+",choices=["dev","test","stress"],default=["test","stress"])
    ap.add_argument("--output",type=Path,default=ROOT/"evaluation")
    ap.add_argument("--export-full",type=Path,help="Optional new directory for merged LoRA or full weights")
    args=ap.parse_args()
    if args.batch_size<1:ap.error("Use a positive batch size")
    if args.export_full and not args.checkpoint:ap.error("Supply a trained checkpoint to export")
    args.output.mkdir(parents=True,exist_ok=True)
    runner=Runner(args.base,args.checkpoint)
    tag="adapted" if args.checkpoint else "base"
    for split in args.splits:
        run_split(runner,load(split),args.output/f"{tag}_{split}.jsonl",args.batch_size)
    if args.export_full:
        if args.export_full.exists():raise FileExistsError("Choose a new directory for the exported model")
        model=runner.model.merge_and_unload(safe_merge=True) if runner.kind=="adapter" else runner.model
        model.save_pretrained(args.export_full,safe_serialization=True)
        runner.tokenizer.save_pretrained(args.export_full)
        print("Re-evaluate the merged model and verify licensing and files before releasing.")
