"""Interactive chat for the demo. Usage: python chat.py --role support   (roles: sales | support | legal)
Type a question in Arabic or English. Commands: /trace toggles the trace, /quit exits."""
import argparse
import json
import sys
import uuid

sys.stdout.reconfigure(encoding="utf-8")
from rag.pipeline import RagService

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", default="support", choices=["sales", "support", "legal"])
    ap.add_argument("--question", "-q", help="ask one question and exit")
    args = ap.parse_args()
    auth = {"user_id": f"demo-{args.role}", "roles": [args.role]}   # comes from the IdP token in production
    svc, conv, show_trace = RagService(), str(uuid.uuid4()), True

    def ask(q):
        r = svc.answer(q, auth, conv)
        print(f"\nBot> {r['answer']}")
        if show_trace:
            keep = {k: r.get(k) for k in ("route", "llm_called", "provider", "retrieval_query", "retrieved",
                                          "citations", "grounded", "latency_ms")}
            print("     trace:", json.dumps(keep, ensure_ascii=False))

    if args.question:
        ask(args.question)
    else:
        print(f"Signed in as role={args.role}. Ask a question (/trace, /quit).")
        while True:
            try:
                q = input("\nYou> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if q in ("/quit", "/exit"):
                break
            if q == "/trace":
                show_trace = not show_trace
                continue
            if q:
                ask(q)
