"""Section E - Agentic-ready extension hooks: tool contracts with RBAC and a HITL approval hook.

Day 1: the LLM has NO tools; the pipeline calls `search_documents` itself. This registry is the contract a
Round-2 agent will be given. Rules enforced here, not in a prompt:
  - role check from the auth context (never from model output)
  - ACL scope injected by the server; the model cannot pass or widen it
  - read-only tools execute; any tool with side effects only creates a pending approval (HITL) and stops
"""
import json
import time
from .retrieval import retrieve

TOOL_CONTRACTS = [
    {"name": "search_documents", "side_effects": "none", "requires_approval": False,
     "allowed_roles": ["sales", "support", "legal"],
     "description": "Semantic search over the caller's permitted collections. Read-only.",
     "input_schema": {"type": "object", "required": ["query"], "additionalProperties": False,
                      "properties": {"query": {"type": "string", "maxLength": 500}}},
     "output": "list of {doc_id, page, text, rerank_score}", "timeout_ms": 800},
    {"name": "get_page_text", "side_effects": "none", "requires_approval": False,
     "allowed_roles": ["sales", "support", "legal"],
     "description": "Return the indexed text of one page of one document the caller may read. Read-only.",
     "input_schema": {"type": "object", "required": ["doc_id", "page"], "additionalProperties": False,
                      "properties": {"doc_id": {"type": "string"}, "page": {"type": "integer", "minimum": 1}}},
     "output": "list of {chunk_id, text}", "timeout_ms": 300},
    {"name": "flag_document_for_review", "side_effects": "write", "requires_approval": True,
     "allowed_roles": ["support", "legal"],
     "description": "Ask a human reviewer to re-check a page (wrong OCR, outdated clause). Never auto-executed.",
     "input_schema": {"type": "object", "required": ["doc_id", "page", "reason"], "additionalProperties": False,
                      "properties": {"doc_id": {"type": "string"}, "page": {"type": "integer"},
                                     "reason": {"type": "string", "maxLength": 300}}},
     "output": "{approval_id, status: 'pending'}", "timeout_ms": 300},
]
_BY_NAME = {t["name"]: t for t in TOOL_CONTRACTS}


class ToolError(Exception):
    pass


def call_tool(name: str, args: dict, auth: dict, store, history, conversation_id=None) -> dict:
    spec = _BY_NAME.get(name)
    if spec is None:
        raise ToolError(f"unknown tool: {name}")
    if not set(auth["roles"]) & set(spec["allowed_roles"]):
        raise ToolError(f"RBAC: roles {auth['roles']} may not call {name}")
    props = spec["input_schema"]["properties"]
    missing = [k for k in spec["input_schema"]["required"] if k not in args]
    extra = [k for k in args if k not in props]
    if missing or extra:                              # rejects e.g. a model-supplied "acl" or "roles" argument
        raise ToolError(f"schema: missing={missing} unexpected={extra}")

    if spec["requires_approval"]:                     # HITL hook: record intent, do nothing, return control
        cur = history.db.execute(
            "INSERT INTO approvals (conversation_id,user_id,tool,args,created_at) VALUES (?,?,?,?,?)",
            (conversation_id, auth["user_id"], name, json.dumps(args, ensure_ascii=False), time.time()))
        history.db.commit()
        return {"status": "pending_approval", "approval_id": cur.lastrowid}

    if name == "search_documents":
        hits = retrieve(store, args["query"], auth["roles"])
        return {"status": "ok", "result": [{k: h[k] for k in ("doc_id", "page", "text", "rerank_score")} for h in hits]}
    if name == "get_page_text":
        rows = [p["payload"] for p in store.points
                if p["payload"]["doc_id"] == args["doc_id"] and p["payload"]["page"] == args["page"]
                and set(p["payload"]["acl"]) & set(auth["roles"])]
        return {"status": "ok", "result": [{"chunk_id": r["chunk_id"], "text": r["text"]} for r in rows]}
    raise ToolError(f"no executor for {name}")
