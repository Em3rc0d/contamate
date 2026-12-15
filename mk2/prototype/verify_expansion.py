"""Coordinator-authored separate DOM oracle and targeted source mutation suite."""
import json,sys,hashlib,copy,tempfile,importlib.util
from pathlib import Path
from xml.dom import minidom
import engine as e,fixture_oracle as f,expansion as x
ROOT=Path(__file__).resolve().parent
RULES=x.catalog()
def build(rule,n,kind="direct"):
    ref=rule["child_ref"];prefix,local=ref.split(":");tag=("b" if prefix=="cbc" else "a")+":"+local
    elem=f"<{tag}/>"
    if kind=="wrong_ns":elem=f"<z:{local}/>"
    elif kind=="nested":elem=f"<z:Wrapper>{elem}</z:Wrapper>"
    elif kind=="override":elem=f'<{tag} xsi:nil="true"/>'
    additions=elem*n
    xml=f.invoice(id="SYN-EXP",amount="8")
    if rule["parent_type"]=="MonetaryTotalType":
        xml=xml.replace("</a:LegalMonetaryTotal>",additions+"</a:LegalMonetaryTotal>")
    else:xml=xml.replace("</Invoice>",additions+"</Invoice>")
    return xml
def doc_oracle(xml,r):
    root=minidom.parseString(xml).documentElement
    uri={"cbc":e.CBC,"cac":e.CAC}
    def direct(node,namespace,local):
        return [z for z in node.childNodes if z.nodeType==z.ELEMENT_NODE and z.namespaceURI==namespace and z.localName==local]
    if r["parent_type"]=="MonetaryTotalType":
        p=direct(root,e.CAC,"LegalMonetaryTotal")
        if not p:return ("NOT_APPLICABLE",None)
        if len(p)>1:return ("UNKNOWN",None)
        root=p[0]
    pref,local=r["child_ref"].split(":");ns=uri[pref]
    children=direct(root,ns,local)
    if any(z.hasAttributeNS(e.XSI,"type") or z.hasAttributeNS(e.XSI,"nil") for z in children):return ("UNKNOWN",None)
    if len(children)>256:return ("UNSUPPORTED",None)
    n=len(children);b=r["cardinality"]
    return ("PASS" if n>=b["min"] and (b["max"] is None or n<=b["max"]) else "FAIL",n)
def ev(mod,xml):
    man=f.batch([f.artifact(xml)])
    return mod.evaluate(man,trusted_tenant="SYN-T",trusted_context="SYN-C")
def suite(mod):
    rows=[]
    def check(id,ok):rows.append({"id":id,"matched":bool(ok)})
    for r in RULES:
        scenarios=[(n,"direct") for n in (0,1,2,3)]+[(1,"wrong_ns"),(1,"nested"),(1,"override")]
        for n,kind in scenarios:
            xml=build(r,n,kind)
            expected=doc_oracle(xml,r);out=ev(mod,xml)
            matches=[v for v in out["findings"] if v["rule"]==r["id"]]
            actual=(matches[0]["verdict"],matches[0].get("count")) if len(matches)==1 else None
            check(r["id"]+"_"+kind+"_"+str(n),actual==expected and bool(matches[0]["evidence"]) and matches[0]["source"]==r["source"] if matches else False)
        if r["parent_type"]=="MonetaryTotalType":
            for name,xml in [("absent_parent",f.invoice(parent=False)),("duplicate_parent",f.invoice(suffix="<a:LegalMonetaryTotal/>"))]:
                out=ev(mod,xml);matches=[v for v in out["findings"] if v["rule"]==r["id"]]
                check(r["id"]+"_"+name,len(matches)==1 and (matches[0]["verdict"],matches[0].get("count"))==doc_oracle(xml,r))
    line=next(r for r in RULES if r["child_ref"]=="cac:InvoiceLine")
    out=ev(mod,build(line,257));check("evidence_cap",next(v for v in out["findings"] if v["rule"]==line["id"])["verdict"]=="UNSUPPORTED")
    complete=f.invoice(suffix="<a:AccountingSupplierParty/><a:AccountingCustomerParty/><a:InvoiceLine/>")
    out=ev(mod,complete);check("complete_profile",out["aggregate"]=={"status":"PASS","coverage_complete":True,"expected":16,"findings":16})
    out=ev(mod,f.invoice());check("missing_required_root",out["baseline_aggregate"]["status"]=="PASS" and out["aggregate"]["status"]=="FAIL")
    xml=complete.replace("</Invoice>","<b:InvoiceTypeCode/><b:InvoiceTypeCode/></Invoice>")
    out=ev(mod,xml);check("optional_duplicate_propagation",out["aggregate"]["status"]=="FAIL")
    a=f.artifact(complete);b=f.artifact(complete,"B","R");man=f.batch([a,b],f.pair())
    out=mod.evaluate(man,trusted_tenant="SYN-T",trusted_context="SYN-C");check("pair_profile",out["aggregate"]=={"status":"PASS","coverage_complete":True,"expected":33,"findings":33})
    b["sha256"]="0"*64;out=mod.evaluate(man,trusted_tenant="SYN-T",trusted_context="SYN-C");check("rejected_artifact_coverage",out["aggregate"]["status"]=="INCOMPLETE" and not out["aggregate"]["coverage_complete"])
    man=f.batch([f.artifact(f.invoice()),b],f.pair());out=mod.evaluate(man,trusted_tenant="SYN-T",trusted_context="SYN-C");check("fail_with_missing_coverage",out["aggregate"]["status"]=="FAIL" and not out["aggregate"]["coverage_complete"])
    check("legacy_unchanged_shape",e.evaluate(f.batch([f.artifact(complete)]),trusted_tenant="SYN-T",trusted_context="SYN-C")["aggregate"]["expected"]==4)
    return rows
def main():
    rows=suite(x);mutations=[]
    src=(ROOT/"expansion.py").read_text(encoding="utf8")
    variants=[
        ("ignore_min","ok=n>=lo and (hi is None or n<=hi)","ok=(hi is None or n<=hi)"),
        ("ignore_max","ok=n>=lo and (hi is None or n<=hi)","ok=n>=lo"),
        ("choose_first_parent","if len(parents)!=1:","if len(parents)<1:"),
        ("ignore_override","if any(e.override(n) for n in [parent]+found):","if False:"),
        ("mask_new_failure",'if old["status"]=="FAIL" or any_fail:status="FAIL"','if old["status"]=="FAIL":status="FAIL"'),
        ("ignore_missing_coverage",'coverage=old["coverage_complete"] and complete','coverage=True'),
        ("ignore_evidence_cap","if len(found)>256:","if False:")]
    with tempfile.TemporaryDirectory() as td:
        for i,(name,a,b) in enumerate(variants):
            assert src.count(a)==1
            p=Path(td)/f"expanded_mutant_{i}.py";p.write_text(src.replace(a,b),encoding="utf8")
            # Same pinned catalog available to each mutant.
            (p.parent/"expansion_catalog.json").write_bytes((ROOT/"expansion_catalog.json").read_bytes())
            spec=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(m);fails=[r["id"] for r in suite(m) if not r["matched"]]
                mutations.append({"id":name,"status":"KILLED" if fails else "SURVIVED","witnesses":fails})
            except Exception as err:mutations.append({"id":name,"status":"ERROR_NOT_COUNTED","error":repr(err)})
    out={"status":"PASS" if all(r["matched"] for r in rows) and all(m["status"]=="KILLED" for m in mutations) else "FAIL","checks":len(rows),"matched":sum(r["matched"] for r in rows),"rows":rows,"mutants":mutations,"catalog_sha256":x.CATALOG_SHA,"limitations":"Synthetic coordinator checks using a separate DOM oracle. Not independent Gold or complete XSD validation."}
    (ROOT/"expansion-receipt.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in out.items() if k!="rows"}));print("FAILED", [r for r in rows if not r["matched"]])
    return int(out["status"]!="PASS")
if __name__=="__main__":sys.exit(main())
