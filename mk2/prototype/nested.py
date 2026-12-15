"""Experimental nested profile, no fiscal claims. Prior profiles unchanged."""
import argparse,json,sys,hashlib
from collections import Counter
from pathlib import Path
import engine as e
import expansion as prior
PROFILE="MK2-E-TECH-002"
VERSION="0.3.0"
CATALOG_SHA="bee49f93fb14db2f35b5b836c208190721d2aaad69ecaaf899b3a7275554d798"
CAP=32
def catalog():
    data=json.loads(Path(__file__).with_name("nested_catalog.json").read_text(encoding="utf8"))
    if hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()!=CATALOG_SHA:raise ValueError("catalog integrity mismatch")
    return data
def kids(node,name):return e.children(node,prior.qname(name))
def subject(doc,route,node):return json.dumps([doc["id"],route,node.loc if node else None],ensure_ascii=True,separators=(",",":"))
def discover(doc,root,cat,sum_lines):
    """Enumerate expected subjects before evaluation. Placeholder denotes unresolved/absent path."""
    plan=[]
    def add(r,route,node=None,status=None,reason=None,ev=None):
        plan.append((r,subject(doc,route,node),node,status,reason,ev or [root]))
    def each(r,route,nodes,parent):
        if len(nodes)>CAP:add(r,route,status="UNSUPPORTED",reason="OCCURRENCE_LIMIT",ev=[parent])
        elif not nodes:add(r,route,status="NOT_APPLICABLE",reason="PARENT_ABSENT",ev=[parent])
        else:
            for n in nodes:add(r,route,n,ev=[n])
    for r in cat["rules"]:
        typ=r["parent_type"]
        if typ=="InvoiceLineType":each(r,"lines",kids(root,"cac:InvoiceLine"),root)
        elif typ in ("SupplierPartyType","CustomerPartyType"):
            role="cac:AccountingSupplierParty" if typ=="SupplierPartyType" else "cac:AccountingCustomerParty"
            ps=kids(root,role)
            if len(ps)>1:add(r,role,status="UNKNOWN",reason="PARENT_AMBIGUOUS")
            else:each(r,role,ps,root)
        elif typ=="PartyIdentificationType":
            for role in ("cac:AccountingSupplierParty","cac:AccountingCustomerParty"):
                route=role+"/cac:Party/cac:PartyIdentification"
                rs=kids(root,role)
                if len(rs)>1:add(r,route,status="UNKNOWN",reason="PARENT_AMBIGUOUS");continue
                if not rs:add(r,route,status="NOT_APPLICABLE",reason="PARENT_ABSENT");continue
                if e.override(rs[0]):add(r,route,status="UNKNOWN",reason="TYPE_OVERRIDE_UNSUPPORTED",ev=rs);continue
                ps=kids(rs[0],"cac:Party")
                if len(ps)>1:add(r,route,status="UNKNOWN",reason="PARENT_AMBIGUOUS",ev=rs);continue
                if not ps:add(r,route,status="NOT_APPLICABLE",reason="PARENT_ABSENT",ev=rs);continue
                if e.override(ps[0]):add(r,route,status="UNKNOWN",reason="TYPE_OVERRIDE_UNSUPPORTED",ev=ps);continue
                each(r,route,kids(ps[0],"cac:PartyIdentification"),ps[0])
        else:raise ValueError("unsupported parent type")
    if sum_lines:add(cat["arithmetic"],"explicit-line-sum",root)
    return plan
def arithmetic(root):
    lines=kids(root,"cac:InvoiceLine");totals=kids(root,"cac:LegalMonetaryTotal")
    if len(lines)>CAP:return ("UNSUPPORTED","OCCURRENCE_LIMIT",[root],{})
    if not lines or not totals:return ("UNKNOWN","VALUE_ABSENT",[root],{})
    if len(totals)!=1:return ("REQUIRES_REVIEW","VALUE_AMBIGUOUS",[root],{})
    parents=lines+totals
    if any(e.override(p) for p in parents):return ("UNKNOWN","TYPE_OVERRIDE_UNSUPPORTED",[root],{})
    groups=[kids(p,"cbc:LineExtensionAmount") for p in parents]
    if any(len(g)>1 for g in groups):return ("REQUIRES_REVIEW","VALUE_AMBIGUOUS",[root],{})
    if any(not g for g in groups):return ("UNKNOWN","VALUE_ABSENT",[root],{})
    nodes=[g[0] for g in groups]
    if any(e.override(n) or n.children for n in nodes):return ("UNSUPPORTED","SCALAR_UNSUPPORTED",nodes,{})
    parsed=[e.number(n.text) for n in nodes]
    if any(s=="INVALID" for s,v in parsed):return ("FAIL","VALUE_INVALID",nodes,{})
    if any(s!="PRESENT" for s,v in parsed):return ("UNSUPPORTED","VALUE_UNSUPPORTED",nodes,{})
    currencies=[n.attrs.get("currencyID") for n in nodes]
    known=[c for c in currencies if c is not None]
    if any(c not in ("SYN-A","SYN-B") for c in known) or len(set(known))>1:return ("UNSUPPORTED","METADATA_INCOMPATIBLE",nodes,{})
    if any(c is None for c in currencies):return ("UNKNOWN","METADATA_MISSING",nodes,{})
    vals=[v for s,v in parsed];k=max(s for c,s in vals)
    aligned=[c*10**(k-s) for c,s in vals]
    total=sum(aligned[:-1]);delta=total-aligned[-1]
    return ("PASS" if delta==0 else "FAIL","EXACT_SUM_EQUAL" if delta==0 else "EXACT_SUM_DIFFERENT",nodes,{"difference":{"coefficient":str(delta),"scale":k},"line_sum":{"coefficient":str(total),"scale":k},"header_total":{"coefficient":str(aligned[-1]),"scale":k},"currency":currencies[0],"line_count":len(lines)})
def execute(doc,root,ctx,plan):
    out=[]
    for r,s,node,status,reason,ev in plan:
        extra={"source":r.get("source",r.get("source_refs")),"authority":r.get("authority","SELECTED_XSD_CARDINALITY")}
        if r["id"]=="E-LOCAL-SUM-001":
            status,reason,ev,kw=arithmetic(root);extra.update(kw)
        elif status is None:
            found=kids(node,r["child_ref"]);extra["bounds"]=r["cardinality"]
            if len(found)>64:status,reason,ev="UNSUPPORTED","EVIDENCE_LIMIT",[node]
            elif any(e.override(n) for n in [node]+found):status,reason,ev="UNKNOWN","TYPE_OVERRIDE_UNSUPPORTED",[node]
            else:
                n=len(found);lo=r["cardinality"]["min"];hi=r["cardinality"]["max"]
                ok=n>=lo and (hi is None or n<=hi)
                status,reason,ev="PASS" if ok else "FAIL","COUNT_IN_RANGE" if ok else "COUNT_MISMATCH",[node]+found
                extra["count"]=n
        app="DOES_NOT_APPLY" if status=="NOT_APPLICABLE" else ("UNDETERMINED" if status=="UNKNOWN" else "APPLIES")
        out.append(e.finding(r["id"],s,ctx,app,status,reason,evidence=[e.evidence(doc,n) for n in ev],**extra))
    return out
def evaluate(manifest,*,trusted_tenant,trusted_context,sum_lines=False):
    cat=catalog();base=prior.evaluate(manifest,trusted_tenant=trusted_tenant,trusted_context=trusted_context)
    out={**base,"profile":PROFILE,"profile_version":VERSION,"catalog_sha256":CATALOG_SHA,"sum_lines_enabled":sum_lines,"prior_aggregate":base["aggregate"]}
    out["findings"]=list(base["findings"])
    out["limitations"]=[v for v in base["limitations"] if v!="NO_NESTED_LINE_VALIDATION"]+["SELECTED_NESTED_CARDINALITIES_ONLY","LOCAL_SUM_NOT_NORMATIVE","NO_REAL_IDENTITY_OR_TAX_INFERENCE"]
    if "batch_rejection" in base:return out
    ctx=e.context_key(trusted_tenant,trusted_context,manifest["period"]);expected=[];extra=[];unresolved=[]
    for d in manifest["documents"]:
        if base["admissions"][d["id"]]["status"]!="ADMITTED":unresolved.append(d["id"]);continue
        root=e.admission(d,trusted_tenant,trusted_context)
        plan=discover(d,root,cat,sum_lines)
        if any(reason=="OCCURRENCE_LIMIT" for _,_,_,_,reason,_ in plan):unresolved.append(d["id"])
        expected.extend((r["id"],1,s,ctx) for r,s,*_ in plan)
        extra.extend(execute(d,root,ctx,plan))
    # Coverage counts only discovered subjects; rejected documents cannot be enumerated.
    valid=len(set(expected))==len(expected)
    ids=set(expected);counts=Counter(e.key(f) for f in extra)
    complete=valid and counts==Counter(expected) and not unresolved
    old=base["aggregate"];coverage=old["coverage_complete"] and complete
    if old["status"]=="FAIL" or (valid and any(f["verdict"]=="FAIL" and e.key(f) in ids for f in extra)):status="FAIL"
    elif not coverage or old["status"]=="INCOMPLETE" or any(f["verdict"] not in ("PASS","NOT_APPLICABLE") for f in extra):status="INCOMPLETE"
    elif old["status"]=="PASS" or any(f["verdict"]=="PASS" for f in extra):status="PASS"
    else:status="NO_APPLICABLE_CHECKS"
    out["findings"].extend(extra);out["unresolved_subject_discovery"]=unresolved
    out["aggregate"]={"status":status,"coverage_complete":coverage,"expected":old["expected"]+len(expected),"findings":len(out["findings"]),"expected_is_lower_bound":bool(unresolved)}
    return out
def main():
    p=argparse.ArgumentParser(description="Nested synthetic profile; --sum-lines enables a local arithmetic assertion.")
    p.add_argument("manifest",type=Path);p.add_argument("--tenant",required=True);p.add_argument("--context",required=True);p.add_argument("--sum-lines",action="store_true");a=p.parse_args()
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(x):raise ValueError("invalid JSON constant")
    try:
        with a.manifest.open("rb") as f:raw=f.read(e.MAX_MANIFEST+1)
        if len(raw)>e.MAX_MANIFEST:raise ValueError("manifest limit")
        m=json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
        print(json.dumps(evaluate(m,trusted_tenant=a.tenant,trusted_context=a.context,sum_lines=a.sum_lines),ensure_ascii=True,indent=2));return 0
    except (ValueError,OSError,UnicodeError,RecursionError):print(json.dumps({"certification":"NOT_CERTIFIED","aggregate":{"status":"INCOMPLETE"},"reason":"INPUT_REJECTED"}));return 2
if __name__=="__main__":sys.exit(main())
