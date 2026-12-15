"""Synthetic tests. Separate DOM and Fraction references, not independent Gold."""
import json,sys,tempfile,importlib.util
from pathlib import Path
from fractions import Fraction
from xml.dom import minidom
import engine as e,fixture_oracle as f,nested as n
ROOT=Path(__file__).resolve().parent
CAT=n.catalog()
def line(value="1",cur="SYN-A",id="1",extra="",omit=False):
    amount="" if omit else '<b:LineExtensionAmount'+(' currencyID="'+cur+'"' if cur is not None else '')+'>'+value+'</b:LineExtensionAmount>'
    return '<a:InvoiceLine><b:ID>'+id+'</b:ID>'+amount+'<a:Item/>'+extra+'</a:InvoiceLine>'
def role(name,party="<a:PartyIdentification><b:ID>SYN-ID</b:ID></a:PartyIdentification>"):
    return "<a:"+name+"><a:Party>"+party+"</a:Party></a:"+name+">"
def xml(lines=None,head="3",cur="SYN-A",roles=None):
    if lines is None:lines=line("1")+line("2",id="2")
    if roles is None:roles=role("AccountingSupplierParty")+role("AccountingCustomerParty")
    s=f.invoice(id="SYN-NEST",suffix=roles+lines)
    header="" if head is None else '<b:LineExtensionAmount'+(' currencyID="'+cur+'"' if cur is not None else '')+'>'+head+'</b:LineExtensionAmount>'
    return s.replace("</a:LegalMonetaryTotal>",header+"</a:LegalMonetaryTotal>")
def ev(mod,s,enable=True):
    return mod.evaluate(f.batch([f.artifact(s)]),trusted_tenant="SYN-T",trusted_context="SYN-C",sum_lines=enable)
def rows(out,id):return [r for r in out["findings"] if r["rule"]==id]
def sumrow(out):return rows(out,"E-LOCAL-SUM-001")[0]
def suite(mod):
    results=[]
    def check(id,ok):results.append({"id":id,"matched":bool(ok)})
    for r in CAT["rules"]:
        prefix,local=r["child_ref"].split(":");tag=("b" if prefix=="cbc" else "a")+":"+local
        base='<'+tag+'/>'
        for count,kind in [(0,"direct"),(1,"direct"),(2,"direct"),(3,"direct"),(1,"wrong"),(1,"nested"),(1,"override")]:
            elem=base if kind=="direct" else ('<z:'+local+'/>' if kind=="wrong" else ('<z:Wrapper>'+base+'</z:Wrapper>' if kind=="nested" else '<'+tag+' xsi:nil="true"/>'))
            typ=r["parent_type"];content=elem*count
            if typ=="InvoiceLineType":s=xml(lines="<a:InvoiceLine>"+content+"</a:InvoiceLine>")
            elif typ=="PartyIdentificationType":s=xml(roles=role("AccountingSupplierParty","<a:PartyIdentification>"+content+"</a:PartyIdentification>")+role("AccountingCustomerParty",""))
            else:
                role_name="AccountingSupplierParty" if typ=="SupplierPartyType" else "AccountingCustomerParty"
                other="AccountingCustomerParty" if typ=="SupplierPartyType" else "AccountingSupplierParty"
                s=xml(roles="<a:"+role_name+">"+content+"</a:"+role_name+">"+role(other,""))
            doc=minidom.parseString(s);parent={"InvoiceLineType":"InvoiceLine","PartyIdentificationType":"PartyIdentification","SupplierPartyType":"AccountingSupplierParty","CustomerPartyType":"AccountingCustomerParty"}[typ]
            p=doc.getElementsByTagNameNS(e.CAC,parent)[0];ns=e.CBC if prefix=="cbc" else e.CAC
            found=[v for v in p.childNodes if v.nodeType==v.ELEMENT_NODE and v.namespaceURI==ns and v.localName==local]
            num=len(found);b=r["cardinality"];verdict="UNKNOWN" if any(v.hasAttributeNS(e.XSI,"nil") for v in found) else ("PASS" if num>=b["min"] and (b["max"] is None or num<=b["max"]) else "FAIL")
            fs=[v for v in rows(ev(mod,s,False),r["id"]) if v["applicability"]!="DOES_NOT_APPLY"]
            check(r["id"]+"_"+kind+"_"+str(count),len(fs)==1 and fs[0]["verdict"]==verdict and (verdict=="UNKNOWN" or fs[0].get("count")==num) and fs[0]["source"]==r["source"] and bool(fs[0]["evidence"]))
    out=ev(mod,xml());check("complete",out["aggregate"]["status"]=="PASS" and out["aggregate"]["coverage_complete"])
    fs=rows(ev(mod,xml(lines=line(id="D")+line(id="D"),head="2")),"E-TECH-XSD-012")
    check("same_lexical_id_distinct_occurrence",len(fs)==2 and len({v["subject"] for v in fs})==2)
    out=ev(mod,xml(lines=line()+line(id="2").replace("<a:Item/>",""),head="2"))
    check("second_line_failure",out["aggregate"]["status"]=="FAIL" and [v["verdict"] for v in rows(out,"E-TECH-XSD-016")]==["PASS","FAIL"])
    check("no_lines",all(v["verdict"]=="NOT_APPLICABLE" for v in rows(ev(mod,xml(lines=""),False),"E-TECH-XSD-012")))
    out=ev(mod,xml(roles=role("AccountingSupplierParty")*2+role("AccountingCustomerParty")),False)
    check("duplicate_role",rows(out,"E-TECH-XSD-029")[0]["verdict"]=="UNKNOWN")
    check("duplicate_role_identity_not_resolved",any(v["verdict"]=="UNKNOWN" and "AccountingSupplierParty" in v["subject"] for v in rows(out,"E-TECH-XSD-028")))
    out=ev(mod,xml(roles="<a:AccountingSupplierParty><a:Party/><a:Party/></a:AccountingSupplierParty>"+role("AccountingCustomerParty")),False)
    check("duplicate_party_no_first",any(v["verdict"]=="UNKNOWN" for v in rows(out,"E-TECH-XSD-028")))
    out=ev(mod,xml(lines=line()*33,head="33"))
    check("line_cap",rows(out,"E-TECH-XSD-012")[0]["verdict"]=="UNSUPPORTED" and sumrow(out)["verdict"]=="UNSUPPORTED")
    check("cap_coverage_unknown",not out["aggregate"]["coverage_complete"] and out["aggregate"]["expected_is_lower_bound"])
    out=ev(mod,xml(roles=role("AccountingSupplierParty","<a:PartyIdentification><b:ID>SYN</b:ID></a:PartyIdentification>"*33)+role("AccountingCustomerParty")),False)
    check("identity_cap",any(v["verdict"]=="UNSUPPORTED" for v in rows(out,"E-TECH-XSD-028")))
    for i,(a,b,h) in enumerate([("0.1","0.2","0.3"),("100.001","-0.001","100.00"),("1.000000000000000001","2","3"),("9007199254740993","1","9007199254740994"),("-1.50","0.50","-1"),("0","0","0"),("99999999999999999999999999999999999999","1","99999999999999999999999999999999999999")]):
        s=xml(lines=line(a)+line(b,id="2"),head=h);r=sumrow(ev(mod,s));d=Fraction(a)+Fraction(b)-Fraction(h)
        delta=r.get("difference",{});actual=Fraction(int(delta["coefficient"]),10**delta["scale"]) if delta else None
        check("fraction_"+str(i),actual==d and r["verdict"]==("PASS" if d==0 else "FAIL"))
    scenarios=[
      ("absent_header",xml(head=None),"UNKNOWN"),("absent_line_amount",xml(lines=line(omit=True)+line()),"UNKNOWN"),
      ("different_currency",xml(lines=line(cur="SYN-B")+line()),"UNSUPPORTED"),
      ("missing_currency",xml(lines=line(cur=None)+line()),"UNKNOWN"),
      ("invalid_amount",xml(lines=line("1e2")+line()),"FAIL"),
      ("scale_overflow",xml(lines=line("0.0000000000000000001")+line()),"UNSUPPORTED"),
      ("duplicate_amount",xml(lines=line(extra='<b:LineExtensionAmount currencyID="SYN-A">1</b:LineExtensionAmount>')+line()),"REQUIRES_REVIEW"),
      ("scalar_override",xml(lines=line().replace("<b:LineExtensionAmount ","<b:LineExtensionAmount xsi:nil=\"true\" ")+line()),"UNSUPPORTED")]
    for name,s,v in scenarios:
        r=sumrow(ev(mod,s));check(name,r["verdict"]==v and "difference" not in r)
    check("explicit_opt_in",not rows(ev(mod,xml(),False),"E-LOCAL-SUM-001"))
    a=f.artifact(xml());b=f.artifact(xml(),"B","R");b["sha256"]="0"*64
    out=mod.evaluate(f.batch([a,b],f.pair()),trusted_tenant="SYN-T",trusted_context="SYN-C",sum_lines=True)
    check("unresolved_discovery",out["aggregate"]["status"]=="INCOMPLETE" and out["aggregate"]["expected_is_lower_bound"] and out["unresolved_subject_discovery"]==["B"])
    a=f.artifact(xml(lines=line().replace("<a:Item/>","")))
    out=mod.evaluate(f.batch([a,b],f.pair()),trusted_tenant="SYN-T",trusted_context="SYN-C",sum_lines=True)
    check("failure_survives_gap",out["aggregate"]["status"]=="FAIL" and not out["aggregate"]["coverage_complete"])
    return results
def main():
    results=suite(n)
    source=(ROOT/"nested.py").read_text(encoding="utf8")
    mutants=[
    ("ignore_min","ok=n>=lo and (hi is None or n<=hi)","ok=(hi is None or n<=hi)"),
    ("ignore_max","ok=n>=lo and (hi is None or n<=hi)","ok=n>=lo"),
    ("collapse_occurrences","node.loc if node else None","None"),
    ("first_role","if len(rs)>1:add","if False:add"),
    ("skip_line","total=sum(aligned[:-1])","total=sum(aligned[:-2])"),
    ("no_scale","aligned=[c*10**(k-s) for c,s in vals]","aligned=[c for c,s in vals]"),
    ("missing_currency_accepted","if any(c is None for c in currencies):","if False:"),
    ("ignore_cap","if len(nodes)>CAP:add","if False:add")]
    mrows=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);(p/"nested_catalog.json").write_bytes((ROOT/"nested_catalog.json").read_bytes())
        for i,(id,a,b) in enumerate(mutants):
            assert source.count(a)==1,(id,source.count(a))
            file=p/f"mutant_{i}.py";file.write_text(source.replace(a,b),encoding="utf8")
            spec=importlib.util.spec_from_file_location(file.stem,file);mod=importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(mod);bad=[v["id"] for v in suite(mod) if not v["matched"]]
                mrows.append({"id":id,"status":"KILLED" if bad else "SURVIVED","witnesses":bad})
            except Exception as err:mrows.append({"id":id,"status":"ERROR_NOT_COUNTED","error":repr(err)})
    out={"status":"PASS" if all(v["matched"] for v in results) and all(v["status"]=="KILLED" for v in mrows) else "FAIL","checks":len(results),"matched":sum(v["matched"] for v in results),"rows":results,"mutants":mrows,"limitations":"Coordinator synthetic tests, separate DOM and Fraction reference; no independent Gold, normative proof or runtime certification."}
    (ROOT/"nested-receipt.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
    (ROOT/"nested-demo.json").write_bytes(f.canonical(f.batch([f.artifact(xml())])))
    print(json.dumps({k:v for k,v in out.items() if k!="rows"}));print("FAILED",[v for v in results if not v["matched"]])
    return int(out["status"]!="PASS")
if __name__=="__main__":sys.exit(main())
