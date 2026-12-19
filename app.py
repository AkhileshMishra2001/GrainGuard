"""Local demonstration. No remote server or packages needed for the built-in model."""
import argparse, json, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from dataset import ROOT
from engine import review, read_catalog

def server(port,custom=None,model_fn=None,backend="Local ranker"):
    class Handler(BaseHTTPRequestHandler):
        def send(self,status,typ,body):
            self.send_response(status)
            self.send_header("Content-Type",typ+"; charset=utf-8")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if self.path!="/":return self.send(404,"text/plain",b"Unknown route")
            self.send(200,"text/html",(ROOT/"viewer.html").read_bytes())
        def do_POST(self):
            if self.path!="/review":return self.send(404,"text/plain",b"Unknown route")
            allowed=f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host")!=allowed or self.headers.get("Origin") not in {None,"http://"+allowed}:
                return self.send(403,"text/plain",b"Local requests only")
            if self.headers.get_content_type()!="application/json":return self.send(415,"text/plain",b"Expected JSON")
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<=8192:raise ValueError("Please use shorter input.")
                req=json.loads(self.rfile.read(n))
                result=review(req["field"],req.get("description",""),req.get("before",False),
                              req.get("mismatch",False),model_fn,custom)
                result["backend"]=backend
                self.send(200,"application/json",json.dumps(result).encode())
            except (ValueError,KeyError,TypeError,AttributeError):
                self.send(400,"application/json",b'{"error":"Enter a valid field and a one-line description without pipes."}')
            except Exception:
                self.send(500,"application/json",b'{"error":"Model error. Check the local runtime and checkpoint."}')
        def log_message(self,*_):pass
    return HTTPServer(("127.0.0.1",port),Handler)

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--port",type=int,default=8765)
    ap.add_argument("--no-browser",action="store_true")
    ap.add_argument("--catalog",type=Path,help="Use a pre-authorized catalog CSV instead of the fixture")
    ap.add_argument("--checkpoint",type=Path,help="An extracted local LoRA or full checkpoint folder")
    ap.add_argument("--base",default="Qwen/Qwen3.5-0.8B")
    args=ap.parse_args()
    fn=None
    name="Local ranker"
    if args.checkpoint:
        from hf_eval import Runner
        fn=Runner(args.base,args.checkpoint)
        name="Checkpoint · "+args.checkpoint.name
    custom=read_catalog(args.catalog) if args.catalog else None
    with server(args.port,custom,fn,name) as httpd:
        url=f"http://127.0.0.1:{httpd.server_port}/"
        print("GrainGuard is running at",url," | Press Ctrl+C to quit.",flush=True)
        if not args.no_browser:webbrowser.open(url)
        try:httpd.serve_forever()
        except KeyboardInterrupt:pass
