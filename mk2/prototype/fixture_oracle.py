"""Synthetic evaluation fixtures. Authored by coordinator, not independent Gold."""
import json, hashlib
from pathlib import Path
from fractions import Fraction
from xml.dom import minidom
from decimal import Decimal
INV="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
CBC="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
CAC="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
PIN="60b80d76394a8a2add90723ecb8e0e2e9d826775de9749df37a72d60703f86ed"
ROOT=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
def invoice(id="SYN",date="2026-02-03",amount="42.50",currency="SYN-A",prefix="b",suffix="",version="",parent=True):
    q=prefix
    a=f'<{q}:PayableAmount'+(f' currencyID="{currency}"' if currency is not None else "")+f'>{amount}</{q}:PayableAmount>' if amount is not None else ""
    return f'<Invoice xmlns="{INV}" xmlns:{q}="{CBC}" xmlns:a="{CAC}" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:z="urn:synthetic:other">{version}'+(f'<{q}:ID>{id}</{q}:ID>' if id is not None else "")+(f'<{q}:IssueDate>{date}</{q}:IssueDate>' if date is not None else "")+(f'<a:LegalMonetaryTotal>{a}</a:LegalMonetaryTotal>' if parent else "")+suffix+'</Invoice>'
def artifact(xml,id="A",side="L",tenant="SYN-T"):
    return dict(id=id,side=side,tenant=tenant,context_id="SYN-C",xml=xml,sha256=digest(xml.encode()),source_pin=PIN)
def batch(arts,pair=None):
    return dict(synthetic=True,tenant="SYN-T",context_id="SYN-C",period="2026-02",contract_revision="1.2",documents=arts,pair=pair)
def pair(mapping="SYN-M",**kw):
    return dict(left="A",right="B",subject_mapping=mapping,**kw)
def count_oracle(xml,rule):
    root=minidom.parseString(xml).documentElement
    def children(n,uri,local):return [x for x in n.childNodes if x.nodeType==x.ELEMENT_NODE and (x.namespaceURI,x.localName)==(uri,local)]
    uri,local=[(CBC,"ID"),(CBC,"IssueDate"),(CAC,"LegalMonetaryTotal"),(CBC,"PayableAmount")][rule-1]
    if rule==4:
        parents=children(root,CAC,"LegalMonetaryTotal")
        if not parents:return {"applicability":"DOES_NOT_APPLY","verdict":"NOT_APPLICABLE","reason":"PARENT_ABSENT"}
        if len(parents)>1:return {"applicability":"UNDETERMINED","verdict":"UNKNOWN","reason":"PARENT_AMBIGUOUS"}
        root=parents[0]
    n=len(children(root,uri,local))
    return {"applicability":"APPLIES","verdict":"PASS" if n==1 else "FAIL","reason":"COUNT_EXACT" if n==1 else "COUNT_MISMATCH","count":n}
def money_oracle(a,b):
    d=Fraction(Decimal(a))-Fraction(Decimal(b))
    scale=max(max(0,-Decimal(x).as_tuple().exponent) for x in (a,b))
    return {"applicability":"APPLIES","verdict":"PASS" if d==0 else "FAIL","reason":"EXACT_EQUAL" if d==0 else "EXACT_DIFFERENT","difference":{"coefficient":str(int(d*10**scale)),"scale":scale}}
def run():
    cases=[]
    def add(rule,cat,n,man,expected,subject="A",admission=None):
        cases.append(dict(id=f"G-{rule}-{cat}-{n}",manifest=man,target=dict(rule=rule,subject=subject),expected=expected,admission=admission))
    for i in range(1,5):
        rule=f"PD-STRUCT-{i:03}"
        base=invoice(id=f"SYN-{i}-base")
        positives=[base,invoice(id=f"SYN-{i}-alt",prefix="x"),invoice(id=f"SYN-{i}-var",suffix="<z:Unrelated/>",amount="0.010")]
        for n,x in enumerate(positives,1):add(rule,"POSITIVE",n,batch([artifact(x)]),count_oracle(x,i))
        if i==1:
            negatives=[invoice(id=None),invoice(id="SYN-dup",suffix="<b:ID>other</b:ID>"),invoice(id=None,suffix="<z:ID>lookalike</z:ID>")]
        elif i==2:
            negatives=[invoice(id="SYN-date-missing",date=None),invoice(id="SYN-date-dup",suffix="<b:IssueDate>2026-02-04</b:IssueDate>"),invoice(id="SYN-date-wrong",date=None,suffix="<z:IssueDate/>")]
        elif i==3:
            negatives=[invoice(id="SYN-total-missing",parent=False),invoice(id="SYN-total-dup",suffix="<a:LegalMonetaryTotal/>"),invoice(id="SYN-total-wrong",parent=False,suffix="<z:LegalMonetaryTotal/>")]
        else:
            negatives=[invoice(id="SYN-pay-missing",amount=None),invoice(id="SYN-pay-dup").replace("</a:LegalMonetaryTotal>","<b:PayableAmount>1</b:PayableAmount></a:LegalMonetaryTotal>"),invoice(id="SYN-pay-wrong",amount=None).replace("</a:LegalMonetaryTotal>","<z:PayableAmount>7</z:PayableAmount></a:LegalMonetaryTotal>")]
        for n,x in enumerate(negatives,1):add(rule,"NEGATIVE",n,batch([artifact(x)]),count_oracle(x,i))
        if i==4:
            for n,x in enumerate([invoice(id="SYN-parent-absent",parent=False),invoice(id="SYN-parent-ambiguous",suffix="<a:LegalMonetaryTotal/>")],1):add(rule,"BOUNDARY_OR_ABSTENTION",n,batch([artifact(x)]),count_oracle(x,i))
            x=invoice(id="SYN-parent-override").replace("<a:LegalMonetaryTotal>","<a:LegalMonetaryTotal xsi:nil=\"true\">")
            add(rule,"BOUNDARY_OR_ABSTENTION",3,batch([artifact(x)]),None,admission="UNSUPPORTED")
        else:
            x=invoice(id=f"SYN-version-{i}",version="<b:UBLVersionID>2.3</b:UBLVersionID>")
            add(rule,"BOUNDARY_OR_ABSTENTION",1,batch([artifact(x)]),None,admission="UNSUPPORTED")
            x=invoice(id=f"SYN-type-{i}").replace("<Invoice ","<Invoice xsi:type=\"z:Other\" ")
            add(rule,"BOUNDARY_OR_ABSTENTION",2,batch([artifact(x)]),None,admission="UNSUPPORTED")
            x=invoice(id=f"SYN-malformed-{i}")[:-3]
            add(rule,"BOUNDARY_OR_ABSTENTION",3,batch([artifact(x)]),None,admission="REJECTED")
    rule="PD-MONEY-001"
    def mb(a,b,ca="SYN-A",cb="SYN-A",mapping="SYN-M"):
        return batch([artifact(invoice(id="SYN-MONEY",amount=a,currency=ca)),artifact(invoice(id="SYN-MONEY",amount=b,currency=cb),"B","R")],pair(mapping))
    for n,(a,b) in enumerate([("37.1200","37.12"),("-0.000","+0"),("12345678901234567890.123456789012345678","12345678901234567890.123456789012345678")],1):add(rule,"POSITIVE",n,mb(a,b),money_oracle(a,b),"PAIR")
    for n,(a,b) in enumerate([("51.000000000000000001","51"),("9007199254740995","9007199254740994")],1):add(rule,"NEGATIVE",n,mb(a,b),money_oracle(a,b),"PAIR")
    add(rule,"NEGATIVE",3,mb("7e1","70"),dict(applicability="APPLIES",verdict="FAIL",reason="VALUE_INVALID"),"PAIR")
    add(rule,"BOUNDARY_OR_ABSTENTION",1,mb("6.25","6.25",cb=None),dict(applicability="APPLIES",verdict="UNKNOWN",reason="METADATA_MISSING"),"PAIR")
    add(rule,"BOUNDARY_OR_ABSTENTION",2,mb("8","8",mapping="CONFLICT"),dict(applicability="APPLIES",verdict="REQUIRES_REVIEW",reason="METADATA_CONFLICT"),"PAIR")
    add(rule,"BOUNDARY_OR_ABSTENTION",3,mb("9","9",cb="SYN-B"),dict(applicability="APPLIES",verdict="UNSUPPORTED",reason="METADATA_INCOMPATIBLE"),"PAIR")
    assert len(cases)==45 and len({digest(canonical(c["manifest"])) for c in cases})==45
    raw=canonical(cases)
    (ROOT/"evaluation.json").write_bytes(raw)
    receipt=dict(status="COORDINATOR_SEALED_EVALUATION_NOT_INDEPENDENT_GOLD",count=len(cases),unique_manifests=45,sha256=digest(raw),cases=[dict(id=c["id"],input_sha256=digest(canonical(c["manifest"])),label_sha256=digest(canonical({"expected":c["expected"],"admission":c["admission"]}))) for c in cases])
    (ROOT/"evaluation-seal.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    print(json.dumps({k:v for k,v in receipt.items() if k!="cases"}))
if __name__=="__main__":run()
