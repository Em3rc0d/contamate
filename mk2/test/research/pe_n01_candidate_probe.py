"""PE-N01 research probe only. No admission, tax engine, document mapping or legal decision."""
from fractions import Fraction
from datetime import date
from pathlib import Path
import json,hashlib,re
from pypdf import PdfReader
P=Path(__file__).resolve().parent
PIN="65640f33fdbc011e900ca2c3fc27feb26ff1e00a7838350dce5a40ac5e3b04dd"
b=(P/(PIN+".pdf")).read_bytes()
assert hashlib.sha256(b).hexdigest()==PIN
pdf=PdfReader(P/(PIN+".pdf"))
p1=" ".join(pdf.pages[0].extract_text().split()).casefold()
p17=" ".join(pdf.pages[16].extract_text().split()).casefold()
anchors={"art1_domestic_goods":"venta en el país de bienes muebles" in p1,"art4_issue":"emita el comprobante de pago" in p17,"art4_delivery":"entregue el bien" in p17,"art4_first":"lo que ocurra primero" in p17}
assert all(anchors.values()),anchors
# Observed schedule, not a general tax classifier or future-law guarantee.
def reference(year):
    if type(year) is not int or not 2025<=year<=2029:return None
    step=year-2025
    return (1600-50*step,200+50*step)
# Synthetic arithmetic hypothesis only. No PASS/FAIL of tax compliance.
def probe(event,classification,base,conflict=False):
    if conflict:return ("REQUIRES_REVIEW",None)
    if event is None or classification is None or base is None:return ("UNKNOWN",None)
    if type(event) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",event):return ("INVALID_INPUT",None)
    try:d=date.fromisoformat(event)
    except ValueError:return ("INVALID_INPUT",None)
    if not date(2026,2,1)<=d<=date(2026,2,28):return ("OUTSIDE_RESEARCH_PERIOD",None)
    if classification!="DECLARED_GENERAL_DOMESTIC_SALE":return ("UNSUPPORTED",None)
    if type(base) is not int or not 0<base<=10**12:return ("INVALID_INPUT",None)
    g,m=reference(d.year)
    nums=[base*g,base*m,base*(g+m)]
    if any(v%10000 for v in nums):return ("ROUNDING_AUTHORITY_OPEN",None)
    return ("EXACT_CONDITIONAL_RESULT",tuple(v//10000 for v in nums))
rows=[]
def check(id,condition):
    rows.append({"id":id,"matched":bool(condition)})
for y,want in [(2025,(1600,200)),(2026,(1550,250)),(2027,(1500,300)),(2028,(1450,350)),(2029,(1400,400))]:
    check("schedule_"+str(y),reference(y)==want and sum(reference(y))==1800)
for y in [2024,2030,True,"2026",None]:check("schedule_out_"+str(y),reference(y) is None)
good="DECLARED_GENERAL_DOMESTIC_SALE";d="2026-02-15"
vectors=[("start","2026-02-01",good,200,False,"EXACT_CONDITIONAL_RESULT"),("end","2026-02-28",good,200,False,"EXACT_CONDITIONAL_RESULT"),("jan","2026-01-31",good,200,False,"OUTSIDE_RESEARCH_PERIOD"),("march","2026-03-01",good,200,False,"OUTSIDE_RESEARCH_PERIOD"),("invalid_date","2026-02-29",good,200,False,"INVALID_INPUT"),("date_missing",None,good,200,False,"UNKNOWN"),("class_missing",d,None,200,False,"UNKNOWN"),("special",d,"SPECIAL_MYPE",200,False,"UNSUPPORTED"),("exempt",d,"EXEMPT",200,False,"UNSUPPORTED"),("mixed",d,"MIXED",200,False,"UNSUPPORTED"),("base_missing",d,good,None,False,"UNKNOWN"),("conflict",d,good,200,True,"REQUIRES_REVIEW"),("negative",d,good,-200,False,"INVALID_INPUT"),("zero",d,good,0,False,"INVALID_INPUT"),("boolean",d,good,True,False,"INVALID_INPUT"),("cap",d,good,10**12+1,False,"INVALID_INPUT"),("combined_only",d,good,100,False,"ROUNDING_AUTHORITY_OPEN"),("fractional",d,good,1,False,"ROUNDING_AUTHORITY_OPEN")]
for name,event,cls,base,conflict,want in vectors:
    status,result=probe(event,cls,base,conflict)
    check(name,status==want and (result is not None)==(want=="EXACT_CONDITIONAL_RESULT"))
# Independent rational representation of conditional arithmetic, same coordinator.
domain=list(range(1,10001))+[10**12-200,10**12]
exact=0;abstain=0
for b in domain:
    vals=tuple(Fraction(b*r,10000) for r in (1550,250,1800))
    eligible=all(v.denominator==1 for v in vals)
    status,result=probe(d,good,b)
    if eligible:exact+=1
    else:abstain+=1
    check("base_"+str(b), (status=="EXACT_CONDITIONAL_RESULT" and result==tuple(int(v) for v in vals)) if eligible else (status=="ROUNDING_AUTHORITY_OPEN" and result is None))
out={"status":"PASS" if all(r["matched"] for r in rows) else "FAIL","total":len(rows),"matched":sum(r["matched"] for r in rows),"arithmetic_bases":len(domain),"exact_component_bases":exact,"rounding_abstentions":abstain,"source_anchor_checks":anchors,"source_sha256":PIN,"failed":[r for r in rows if not r["matched"]],"limits":"Finite research calculations under declared synthetic premises; same coordinator; not independent Gold, full temporal closure, tax classification, tax compliance or engine implementation."}
(P/"candidate-probe-receipt.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
print(json.dumps(out))
if out["status"]!="PASS":raise SystemExit(1)
