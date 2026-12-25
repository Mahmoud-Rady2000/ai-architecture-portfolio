"""Minimal web UI for the demo (standard library only; shows Arabic right-to-left correctly).
Usage: python web.py   then open http://localhost:8000"""
import json
import sys
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from rag.pipeline import RagService

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Arabic Document Q&A Bot - PoC</title><style>
body{font-family:system-ui,Segoe UI,Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1c1c1c}
h1{font-size:20px;color:#0b3a6e;margin:0 0 4px}.sub{color:#667;font-size:13px;margin-bottom:14px}
#log{border:1px solid #ccd;border-radius:6px;min-height:300px;padding:12px;background:#fafbfd}
.m{margin:0 0 12px}.u{font-weight:600}.a{background:#fff;border:1px solid #dde;border-radius:6px;padding:8px 10px;margin-top:4px;white-space:pre-wrap}
.t{font:12px ui-monospace,Consolas,monospace;color:#556;margin-top:4px;direction:ltr;text-align:left;word-break:break-word}
.tag{display:inline-block;padding:1px 7px;border-radius:10px;font-size:12px;margin-right:6px;background:#e8eef6}
.answered{background:#d5e8d4}.abstain{background:#fff2cc}.short_circuit{background:#f8cecc}
form{display:flex;gap:8px;margin-top:12px}input{flex:1;padding:9px;font-size:15px}select,button{padding:9px;font-size:14px}
</style></head><body><h1>Arabic Document Q&amp;A Bot - PoC</h1>
<div class="sub">Path B online inference. Role comes from the Identity Provider in production; here you pick it.</div>
<div id="log"></div>
<form id="f"><select id="role"><option>support</option><option>sales</option><option>legal</option></select>
<input id="q" dir="auto" placeholder="Ask in Arabic or English" autofocus><button>Ask</button></form>
<script>
const conv=crypto.randomUUID(),log=document.getElementById('log');
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const q=document.getElementById('q'),role=document.getElementById('role').value;
 if(!q.value.trim())return;const text=q.value;q.value='';
 const r=await (await fetch('/ask',{method:'POST',body:JSON.stringify({question:text,role,conversation_id:conv})})).json();
 const kind=r.route.split(':')[0];
 const cites=(r.citations||[]).map(c=>c.doc_id+' p.'+c.page).join(', ')||'-';
 const top=(r.retrieved||[]).map(h=>h.doc_id+' p.'+h.page+' ('+h.score+')').join(' | ')||'-';
 log.insertAdjacentHTML('beforeend','<div class="m"><div class="u" dir="auto">['+role+'] '+esc(text)+'</div><div class="a" dir="auto">'+esc(r.answer)+'</div>'+
 '<div class="t"><span class="tag '+kind+'">'+esc(r.route)+'</span>LLM called: '+r.llm_called+(r.provider?' ('+r.provider+')':'')+' | citations: '+esc(cites)+' | '+r.latency_ms+' ms<br>retrieved: '+esc(top)+'</div></div>');
 log.scrollTop=log.scrollHeight;};
</script></body></html>"""

svc = None


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, ctype: str):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(PAGE.encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        role = data.get("role") if data.get("role") in ("sales", "support", "legal") else "support"
        r = svc.answer(str(data.get("question", ""))[:1000], {"user_id": f"demo-{role}", "roles": [role]},
                       data.get("conversation_id") or str(uuid.uuid4()))
        r.pop("context", None)
        self._send(json.dumps(r, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    svc = RagService()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Open http://localhost:{port}  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
