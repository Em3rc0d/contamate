"""Explicit opt-in experimental profile; the legacy engine and demo are unchanged."""
import argparse,json,sys,hashlib
from collections import Counter
from pathlib import Path
import engine as e
PROFILE="MK2-E-TECH-001"
VERSION="0.2.0"
CATALOG_SHA="7b95eb28d196673b0f0034c87a51de978256af944ed3d8013571825d895803b5"
def catalog():
    data=json.loads(Path(__file__).with_name("expansion_catalog.json").read_text(encoding="utf8"))
    actual=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
    if actual!=CATALOG_SHA:raise ValueError("catalog integrity mismatch")
    return data["rules"]
def qname(ref):
    prefix,local=ref.split(":")
    return e.q({"cbc":e.CBC,"cac":e.CAC}[prefix],local)
def structural(doc,root,ctx,rules):
    out=[]
    parents=e.children(root,e.q(e.CAC,"LegalMonetaryTotal"))
    for r in rules:
        def result(app,v,reason,ev,**kw):
            return e.finding(r["id"],doc["id"],ctx,app,v,reason,evidence=[e.evidence(doc,n) for n in ev],source=r["source"],bounds=r["cardinality"],**kw)
        if r["parent_type"]=="MonetaryTotalType":
            if not parents:
                out.append(result("DOES_NOT_APPLY","NOT_APPLICABLE","PARENT_ABSENT",[root]));continue
            if len(parents)!=1:
                out.append(result("UNDETERMINED","UNKNOWN","PARENT_AMBIGUOUS",[root]));continue
            parent=parents[0]
        else:parent=root
        found=e.children(parent,qname(r["child_ref"]))
        if len(found)>256:
            out.append(result("APPLIES","UNSUPPORTED","EVIDENCE_LIMIT",[parent]));continue
        if any(e.override(n) for n in [parent]+found):
            out.append(result("UNDETERMINED","UNKNOWN","TYPE_OVERRIDE_UNSUPPORTED",[parent]+found));continue
        n=len(found);lo=r["cardinality"]["min"];hi=r["cardinality"]["max"]
        ok=n>=lo and (hi is None or n<=hi)
        out.append(result("APPLIES","PASS" if ok else "FAIL","COUNT_IN_RANGE" if ok else "COUNT_MISMATCH",[parent]+found,count=n))
    return out
def evaluate(manifest,*,trusted_tenant,trusted_context):
    rules=catalog()
    base=e.evaluate(manifest,trusted_tenant=trusted_tenant,trusted_context=trusted_context)
    out={**base,"profile":PROFILE,"profile_version":VERSION,"catalog_sha256":CATALOG_SHA}
    out["findings"]=list(base["findings"])
    out["limitations"]=list(base["limitations"])+["PROFILE_OPT_IN","NO_NESTED_LINE_VALIDATION","NO_AMOUNT_CONTENT_OR_TAX_INFERENCE"]
    out["baseline_aggregate"]=base["aggregate"]
    if "batch_rejection" in base:return out
    ctx=e.context_key(trusted_tenant,trusted_context,manifest["period"])
    expected=[(r["id"],1,d["id"],ctx) for d in manifest["documents"] for r in rules]
    extra=[]
    for d in manifest["documents"]:
        if base["admissions"][d["id"]]["status"]!="ADMITTED":continue
        root=e.admission(d,trusted_tenant,trusted_context)
        extra.extend(structural(d,root,ctx,rules))
    counts=Counter(e.key(f) for f in extra)
    complete=counts==Counter(expected)
    all_resolved=all(f["verdict"] in {"PASS","NOT_APPLICABLE"} for f in extra)
    any_fail=any(f["verdict"]=="FAIL" for f in extra if e.key(f) in expected)
    old=base["aggregate"];coverage=old["coverage_complete"] and complete
    if old["status"]=="FAIL" or any_fail:status="FAIL"
    elif not coverage or not all_resolved or old["status"]=="INCOMPLETE":status="INCOMPLETE"
    elif old["status"]=="PASS" or any(f["verdict"]=="PASS" for f in extra):status="PASS"
    else:status="NO_APPLICABLE_CHECKS"
    out["findings"].extend(extra)
    out["aggregate"]={"status":status,"coverage_complete":coverage,"expected":old["expected"]+len(expected),"findings":len(out["findings"])}
    return out
def main():
    p=argparse.ArgumentParser(description="Opt-in expanded synthetic profile")
    p.add_argument("manifest",type=Path);p.add_argument("--tenant",required=True);p.add_argument("--context",required=True)
    a=p.parse_args()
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
        man=json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
        print(json.dumps(evaluate(man,trusted_tenant=a.tenant,trusted_context=a.context),ensure_ascii=True,indent=2))
        return 0
    except (ValueError,OSError,UnicodeError,RecursionError) as ex:
        print(json.dumps({"certification":"NOT_CERTIFIED","aggregate":{"status":"INCOMPLETE"},"reason":"INPUT_REJECTED"}))
        return 2
if __name__=="__main__":sys.exit(main())
