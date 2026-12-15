"""Run sealed coordinator evaluation and actual source-level mutations, no external dependencies."""
import json,hashlib,sys,importlib.util,copy,tempfile,platform
from pathlib import Path
from collections import Counter
import fixture_oracle as fo
import engine
ROOT=Path(__file__).resolve().parent
def load():
    raw=(ROOT/"evaluation.json").read_bytes()
    seal=json.loads((ROOT/"evaluation-seal.json").read_text(encoding="utf8"))
    if seal.get("sha256")!="73c15bd06f51857b297c22ca5ba796b31c91882033a2842390881ab592dd4742" or fo.digest(raw)!=seal["sha256"]:raise ValueError("pinned evaluation seal mismatch")
    cases=json.loads(raw)
    assert len(cases)==seal["count"]==45
    assert len({fo.digest(fo.canonical(c["manifest"])) for c in cases})==45
    for c,m in zip(cases,seal["cases"]):
        assert c["id"]==m["id"]
        assert fo.digest(fo.canonical(c["manifest"]))==m["input_sha256"]
        assert fo.digest(fo.canonical({"expected":c["expected"],"admission":c["admission"]}))==m["label_sha256"]
    return cases,seal
def evaluate(m,man):return m.evaluate(man,trusted_tenant="SYN-T",trusted_context="SYN-C")
def run_cases(m,cases):
    results=[]
    for c in cases:
        r=evaluate(m,c["manifest"])
        fs=[x for x in r["findings"] if x["rule"]==c["target"]["rule"] and x["subject"]==c["target"]["subject"]]
        ex=c["expected"]
        actual={k:fs[0].get(k) for k in ex} if ex is not None and len(fs)==1 else None
        status=r["admissions"].get("A",{}).get("status")
        ok=(actual==ex and (len(fs)==0 if ex is None else len(fs)==1) and (c["admission"] is None or status==c["admission"]))
        if ex is not None and ex["verdict"] in ("PASS","FAIL") and ex["reason"] not in ("VALUE_INVALID",):ok=ok and bool(fs[0].get("evidence")) if fs else False
        if ex is None:ok=ok and r["aggregate"]["status"]!="PASS"
        results.append({"id":c["id"],"matched":bool(ok),"expected":ex,"observed":actual,"admission":status})
    return results
def adversarial(m):
    rs=[]
    def test(id,ok):rs.append({"id":id,"matched":bool(ok)})
    def single(x):return evaluate(m,fo.batch([fo.artifact(x)]))
    x=fo.invoice(id="SYN-X")
    for id,xml in [("dtd","<!DOCTYPE Invoice [<!ENTITY a 'x'>]>"+x),("external","<!DOCTYPE Invoice SYSTEM 'file:///nonexistent'>"+x),("xinclude",x.replace("</Invoice>",'<i:include xmlns:i="http://www.w3.org/2001/XInclude" href="file:///nonexistent"/></Invoice>')),("depth",x.replace("</Invoice>","<z:N>"*65+"</z:N>"*65+"</Invoice>")),("oversize",x.replace("</Invoice>"," "*1048576+"</Invoice>"))]:
        r=single(xml);test(id,r["aggregate"]["status"]=="INCOMPLETE" and not r["findings"])
    r=single('<?xml version="1.0" encoding="ISO-8859-1"?>'+x);test("non_utf8_declaration",r["aggregate"]["status"]=="INCOMPLETE" and not r["findings"])
    r=single(fo.invoice(version="<b:UBLVersionID>2.1</b:UBLVersionID><b:UBLVersionID>2.1</b:UBLVersionID>"));test("duplicate_version",r["admissions"]["A"]["reason"]=="VERSION_AMBIGUOUS" and not r["findings"])
    r=single(x.replace("<Invoice ","<Unknown ").replace("</Invoice>","</Unknown>"));test("wrong_root",not r["findings"])
    d=fo.artifact(x);d["sha256"]="0"*64;r=evaluate(m,fo.batch([d]));test("hash_mismatch",r["admissions"]["A"]["reason"]=="EVIDENCE_MISMATCH" and not r["findings"])
    d=fo.artifact(x,tenant="SYN-OTHER");r=evaluate(m,fo.batch([d]));test("tenant_mismatch",r["admissions"]["A"].get("reason")=="TENANT_REJECTED" and not r["findings"])
    d=fo.artifact(x);d["context_id"]="SYN-OTHER";r=evaluate(m,fo.batch([d]));test("context_mismatch",not r["findings"])
    d=fo.artifact(x);d["source_pin"]="bad";r=evaluate(m,fo.batch([d]));test("pin_mismatch",not r["findings"])
    d=fo.artifact(x);r=evaluate(m,fo.batch([d,fo.artifact(x,"B","L")],fo.pair()));test("ambiguous_side",r["aggregate"]["status"]=="INCOMPLETE" and not r["findings"])
    r=evaluate(m,fo.batch([fo.artifact(x)],fo.pair()));test("absent_counterpart",r["findings"][-1]["verdict"]=="UNKNOWN")
    r=evaluate(m,fo.batch([fo.artifact(x),fo.artifact(x,"B","R")],fo.pair(mapping=None)));test("absent_mapping",r["findings"][-1]["verdict"]=="UNKNOWN")
    r=evaluate(m,fo.batch([fo.artifact(fo.invoice(amount="1",currency=None,suffix="<b:DocumentCurrencyCode>SYN-A</b:DocumentCurrencyCode>")),fo.artifact(fo.invoice(amount="1"),"B","R")],fo.pair()));test("header_currency_no_fallback",r["findings"][-1]["verdict"]=="UNKNOWN")
    r=evaluate(m,fo.batch([fo.artifact(fo.invoice(amount="<z:child/>1")),fo.artifact(fo.invoice(amount="1"),"B","R")],fo.pair()));test("complex_scalar",r["findings"][-1]["verdict"]=="UNSUPPORTED")
    r=evaluate(m,fo.batch([fo.artifact(fo.invoice(amount="0."+"1"*19)),fo.artifact(fo.invoice(amount="0"),"B","R")],fo.pair()));test("scale_cap",r["findings"][-1]["verdict"]=="UNSUPPORTED")
    ctx="C";f=m.finding("PD-STRUCT-001","A",ctx,"APPLIES","PASS","COUNT_EXACT");k=m.key(f)
    fail={**f,"verdict":"FAIL"};stale={**f,"revision":0};unk={**f,"rule":"PD-STRUCT-002","verdict":"UNKNOWN"}
    test("empty_expected",m.aggregate([],[])["status"]=="INCOMPLETE")
    test("stale_revision",m.aggregate([k],[stale])["status"]=="INCOMPLETE")
    test("duplicate_findings",m.aggregate([k],[f,f])["status"]=="INCOMPLETE")
    test("configured_fail_with_missing",m.aggregate([k,m.key(unk)],[fail])["status"]=="FAIL")
    test("configured_fail_with_unknown",m.aggregate([k,m.key(unk)],[fail,unk])["status"]=="FAIL")
    test("unexpected_fail",m.aggregate([k],[f,{**fail,"rule":"PD-STRUCT-002"}])["status"]=="INCOMPLETE")
    test("stale_config",m.aggregate([m.key(stale)],[stale])["status"]=="INCOMPLETE")
    test("boolean_revision",m.aggregate([("PD-STRUCT-001",True,"A",ctx)],[f])["status"]=="INCOMPLETE")
    test("malformed_finding",m.aggregate([k],[{"applicability":"APPLIES","verdict":"PASS"}])["status"]=="INCOMPLETE")
    test("unhashable_expected",m.aggregate([list(k)],[f])["status"]=="INCOMPLETE")
    test("two_docs_no_pair",evaluate(m,fo.batch([fo.artifact(x),fo.artifact(x,"B","R")]))["aggregate"]["status"]=="INCOMPLETE")
    test("unknown_pair_key",evaluate(m,fo.batch([fo.artifact(x),fo.artifact(x,"B","R")],{**fo.pair(),"unexpected":"ignored"}))["aggregate"]["status"]=="INCOMPLETE")
    r=evaluate(m,fo.batch([fo.artifact(fo.invoice(amount="1e2")),fo.artifact(x,"B","R")],fo.pair(mapping=None)))
    test("missing_mapping_invalid_amount",r["findings"][-1]["verdict"]=="UNKNOWN" and r["findings"][-1]["applicability"]=="UNDETERMINED")
    return rs
def mutants():
    return [
    ("local_name_only","x.name==name","x.name.split('|')[-1]==name.split('|')[-1]"),
    ("missing_count_pass",'"PASS" if n==1 else "FAIL"','"PASS" if n<=1 else "FAIL"'),
    ("duplicate_count_pass",'"PASS" if n==1 else "FAIL"','"PASS" if n>=1 else "FAIL"'),
    ("absent_parent_pass",'"DOES_NOT_APPLY","NOT_APPLICABLE","PARENT_ABSENT"','"APPLIES","PASS","PARENT_ABSENT"'),
    ("currency_fallback",'n.attrs.get("currencyID")','n.attrs.get("currencyID") or "SYN-A"'),
    ("rounding",'d=x*10**(k-s)-y*10**(k-t)','d=x*10**(k-s)-y*10**(k-t)\n    if abs(d)*100<10**k:d=0'),
    ("float_coercion",'d=x*10**(k-s)-y*10**(k-t)','d=int((float(x)/10**s-float(y)/10**t)*10**k)'),
    ("scale_alignment",'d=x*10**(k-s)-y*10**(k-t)','d=x-y'),
    ("cross_scope",'if doc.get("tenant")!=tenant or doc.get("context_id")!=context:','if False:'),
    ("ambiguous_side",' or len({d["side"] for d in ds})!=len(ds)',''),
    ("empty_config_pass",'elif not coverage or any(f["verdict"] not in {"PASS","NOT_APPLICABLE"} for f in relevant):status="INCOMPLETE"','elif not expected:status="PASS"\n    elif not coverage or any(f["verdict"] not in {"PASS","NOT_APPLICABLE"} for f in relevant):status="INCOMPLETE"'),
    ("stale_expected",'type(k[1]) is int and k[1]==1','type(k[1]) is int and k[1]>=0'),
    ("mask_failure",'if any(f["verdict"]=="FAIL" for f in relevant):status="FAIL"','if any(f["verdict"]=="FAIL" for f in relevant) and coverage and all(f["verdict"]!="UNKNOWN" for f in relevant):status="FAIL"')
    ]
def mutate(cases):
    original=(ROOT/"engine.py").read_text(encoding="utf8")
    results=[]
    with tempfile.TemporaryDirectory() as td:
        for i,(id,old,new) in enumerate(mutants()):
            assert original.count(old)==1,(id,original.count(old))
            p=Path(td)/f"mutant_{i}.py";p.write_text(original.replace(old,new),encoding="utf8")
            spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec);sys.modules[p.stem]=m
            try:
                spec.loader.exec_module(m)
                checks=run_cases(m,cases)+adversarial(m)
                failures=[r["id"] for r in checks if not r["matched"]]
                results.append({"id":id,"status":"KILLED" if failures else "SURVIVED","witnesses":failures})
            except Exception as e:results.append({"id":id,"status":"ERROR_NOT_COUNTED","error":repr(e)})
            finally:sys.modules.pop(p.stem,None)
    return results
def main():
    if not __debug__:raise RuntimeError("Run verification without -O")
    cases,seal=load()
    rows=run_cases(engine,cases);extra=adversarial(engine)
    muts=mutate(cases)
    by_rule={}
    for x in rows:
        rule=x["id"].split("-")
        rule="-".join(rule[1:4])
        d=by_rule.setdefault(rule,{"total":0,"matched":0});d["total"]+=1;d["matched"]+=x["matched"]
    receipt={"status":"PASS" if all(x["matched"] for x in rows+extra) and all(x["status"]=="KILLED" for x in muts) else "FAIL","python":platform.python_version(),"evaluation_sha256":seal["sha256"],"engine_sha256":fo.digest((ROOT/"engine.py").read_bytes()),"evaluation":{"total":len(rows),"matched":sum(x["matched"] for x in rows),"per_rule":by_rule,"rows":rows},"adversarial":{"total":len(extra),"matched":sum(x["matched"] for x in extra),"rows":extra},"mutations":{"total":len(muts),"killed":sum(x["status"]=="KILLED" for x in muts),"rows":muts},"limitations":["Coordinator-generated sealed cases, not independent Gold; DOM and Fraction oracle for selected labels.","Mutations of isolated prototype source only, no production security or full UBL validation.","No professional/normative certification, real data or production integration."]}
    (ROOT/"run-receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(json.dumps({**{k:v for k,v in receipt.items() if k not in ("evaluation","adversarial","mutations")}, "evaluation":{k:v for k,v in receipt["evaluation"].items() if k!="rows"},"adversarial":{k:v for k,v in receipt["adversarial"].items() if k!="rows"},"mutations":receipt["mutations"],"failures":[r for r in rows+extra if not r["matched"]]}))
    return int(receipt["status"]!="PASS")
if __name__=="__main__":sys.exit(main())
