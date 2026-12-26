"""Local-only demo; no stored uploads or network calls."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, sys
from protocoltrace import agent
ROOT=Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def reply(self,body,status=200,mime="application/json; charset=utf-8"):
        self.send_response(status);self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path=="/": self.reply((ROOT/"index.html").read_bytes(),mime="text/html; charset=utf-8")
        elif self.path=="/fixtures":
            self.reply(json.dumps([{"name":p.name,"text":p.read_text()} for p in sorted(ROOT.glob("fixture-*.txt"))]).encode())
        else: self.reply(b'{"error":"not found"}',404)
    def do_POST(self):
        if self.path!="/audit": return self.reply(b'{"error":"not found"}',404)
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<600_000: raise ValueError("Invalid input length")
            body=json.loads(self.rfile.read(n))
            self.reply(json.dumps(agent(body["query"],body["docs"]),ensure_ascii=False).encode())
        except (ValueError,KeyError,TypeError) as e:
            self.reply(json.dumps({"error":str(e)}).encode(),400)
if __name__=="__main__":
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8765
    print(f"ProtocolTrace http://127.0.0.1:{port}",flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
