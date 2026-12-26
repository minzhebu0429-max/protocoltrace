"""ProtocolTrace: a source-bound, read-only research protocol agent."""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
from typing import Any

FIELD_ALIASES = {
    "temperature": ("temperature", "temp", "温度"),
    "duration": ("duration", "time", "incubation time", "时长", "多久", "时间"),
    "volume": ("volume", "amount", "体积", "用量"),
    "speed": ("speed", "rpm", "rcf", "centrifuge", "centrifugation", "离心", "转速"),
    "storage": ("storage", "store", "保存", "储存"),
    "wash": ("wash", "rinse", "洗涤", "清洗"),
    "solvent": ("solvent", "buffer", "溶剂", "缓冲液"),
    "specimen": ("specimen", "sample type", "样本", "样品"),
    "order": ("order", "sequence", "顺序"),
}
ALIASES = {a: field for field, values in FIELD_ALIASES.items() for a in values}
DEFAULT_CHECKS = ("temperature", "duration", "volume", "speed", "solvent", "wash", "storage")

def digest(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()

def match_fields(query: str) -> list[str]:
    q=query.casefold()
    out=[]
    for field, aliases in FIELD_ALIASES.items():
        if any((a in q if any(ord(c)>127 for c in a) else re.search(r"(?<!\w)"+re.escape(a)+r"(?!\w)",q)) for a in aliases):
            out.append(field)
    return out

def parse_source(doc: dict) -> dict:
    name, content=doc.get("name"),doc.get("text")
    if not isinstance(name,str) or not name or not isinstance(content,str):
        raise ValueError("Each source must contain a nonempty name and text")
    if len(content)>200_000:
        raise ValueError("Source too large for this prototype")
    statuses=[]; records=[]
    for number,line in enumerate(content.splitlines(),1):
        key, sep, value=line.partition(":")
        if not sep: continue
        k=key.strip().casefold(); v=value.strip()
        if k=="status":
            statuses.append(v.casefold() if v.casefold() in {"current","superseded","draft"} else "unknown")
        if k in ALIASES and v:
            records.append({"field":ALIASES[k],"value":v,"source":name,"line":number,"quote":line})
    status = "unspecified" if not statuses else statuses[0] if len(set(statuses))==1 else "ambiguous"
    return {"name":name,"sha256":digest(content),"status":status,"records":records}

def agent(query: str, docs: list[dict]) -> dict:
    if not isinstance(query,str) or not query.strip() or len(query)>4000: raise ValueError("Enter a query (1–4000 characters)")
    if not isinstance(docs,list) or not docs or len(docs)>25: raise ValueError("Provide 1–25 sources")
    parsed=[parse_source(d) for d in docs]
    if len({d["name"] for d in parsed})!=len(parsed): raise ValueError("Source names must be unique")
    fields=match_fields(query)
    overview=any(x in query.casefold() for x in ("audit","checklist","missing","gaps","核对","缺","检查"))
    if overview: fields=list(dict.fromkeys([*fields,*DEFAULT_CHECKS]))
    trace=[{"tool":"plan","fields":fields,"mode":"audit" if overview else "answer"}]
    result={"query":query,"source_hashes":{d["name"]:d["sha256"] for d in parsed},"trace":trace,"findings":[]}
    if not fields:
        result["status"]="needs_clarification"
        result["message"]="No supported parameter could be identified. Ask about temperature, duration, volume, speed, solvent, wash, storage, specimen or order."
        return result
    active=[d for d in parsed if d["status"]=="current"]
    eligible=active or [d for d in parsed if d["status"]=="unspecified"]
    trace.append({"tool":"select_sources","considered":[d["name"] for d in eligible],"excluded":[d["name"] for d in parsed if d not in eligible],"provisional":not bool(active)})
    for field in fields:
        evidence=[r for d in eligible for r in d["records"] if r["field"]==field]
        trace.append({"tool":"retrieve","field":field,"matches":len(evidence)})
        values={re.sub(r"\s+"," ",r["value"].strip()).casefold() for r in evidence}
        if not evidence: status="missing"; explanation="No applicable source explicitly states this parameter."
        elif len(values)>1: status="conflict"; explanation="Applicable sources disagree. Ask the author; no value selected."
        elif not active: status="provisional"; explanation="Evidence agrees, but no source is explicitly current. Verify the revision."
        else: status="verified"; explanation="All matching current sources agree textually. No unit conversion or inference."
        # check direct citations against source bytes and retain only the original quotes.
        for e in evidence:
            original=next(d["text"] for d in docs if d["name"]==e["source"])
            if original.splitlines()[e["line"]-1]!=e["quote"]: raise RuntimeError("Citation integrity check failed")
        result["findings"].append({"field":field,"status":status,"value":evidence[0]["value"] if status in {"verified","provisional"} else None,"evidence":evidence,"explanation":explanation})
        trace.append({"tool":"verify","field":field,"status":status,"distinct_values":len(values)})
    result["status"]="needs_review" if any(f["status"]!="verified" for f in result["findings"]) else "verified"
    result["message"]="Read-only evidence report; it does not authorize experimental execution. A text match is not scientific validation."
    trace.append({"tool":"stop","status":result["status"],"no_autonomous_actions":True})
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("sources",type=Path,nargs="+")
    args=parser.parse_args()
    try:
        docs=[{"name":p.name,"text":p.read_text(encoding="utf-8")} for p in args.sources]
        print(json.dumps(agent(args.query,docs),ensure_ascii=False,indent=2))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))

if __name__=="__main__": main()
