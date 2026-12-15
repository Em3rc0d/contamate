"""ContaMate MK2-D isolated synthetic prototype. No production imports."""
from dataclasses import dataclass,field
from xml.parsers import expat
import argparse,hashlib,json,re,unicodedata,sys
from pathlib import Path

VERSION="0.1.1"
PIN="60b80d76394a8a2add90723ecb8e0e2e9d826775de9749df37a72d60703f86ed"
INV="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
CBC="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"
CAC="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
XSI="http://www.w3.org/2001/XMLSchema-instance"
XI="http://www.w3.org/2001/XInclude"
WHITE={9,10,11,12,13,32,133,160,5760,*range(8192,8203),8232,8233,8239,8287,12288}
MAX_BYTES=1048576
MAX_MANIFEST=4*MAX_BYTES
RULES=[f"PD-STRUCT-{i:03}" for i in range(1,5)]
MONEY="PD-MONEY-001"
# Research-only input shape: no paths, no live data, maximum two explicitly paired artifacts.
LIMITATIONS=["SYNTHETIC_ONLY","NOT_CERTIFIED","SELECTED_CARDINALITIES_ONLY","NO_SUNAT_OR_ACCOUNTING_COMPLIANCE","NO_RUNTIME_ISOLATION_CERTIFICATION","NO_AUTOMATIC_MATCHING"]
def q(ns,name):return ns+"|"+name
def token(x):
    return isinstance(x,str) and 0<len(x)<=256 and ord(x[0]) not in WHITE and ord(x[-1]) not in WHITE and all(unicodedata.category(c) not in {"Cc","Cf","Cs"} for c in x)
def sha(b):return hashlib.sha256(b).hexdigest()
def context_key(tenant,context,period):return json.dumps([tenant,period,context,"1.2"],ensure_ascii=True,separators=(",",":"))
@dataclass
class Node:
    name:str
    attrs:dict
    loc:str
    children:list=field(default_factory=list)
    texts:list=field(default_factory=list)
    counts:dict=field(default_factory=dict)
    @property
    def text(self):return "".join(self.texts)
class AdmissionError(Exception):
    def __init__(self,status,reason):self.status=status;self.reason=reason
def stop(status,reason):raise AdmissionError(status,reason)
def parse_xml(raw):
    if len(raw)>MAX_BYTES:stop("UNSUPPORTED","RESOURCE_LIMIT")
    stack=[];root=None;total=0
    p=expat.ParserCreate(namespace_separator="|")
    def reject(*args):stop("REJECTED","INPUT_REJECTED")
    def start(name,attrs):
        nonlocal root,total
        total+=1
        if total>20000 or len(stack)>=64 or len(attrs)>64 or len(name)>1024:stop("UNSUPPORTED","RESOURCE_LIMIT")
        if name.startswith(XI+"|"):reject()
        if stack:
            parent=stack[-1];parent.counts[name]=parent.counts.get(name,0)+1
            loc=parent.loc+"/{"+name.replace("|","}")+"["+str(parent.counts[name])+"]"
        else:loc="/{"+name.replace("|","}")+"[1]"
        # Expanded QName locators, indexed among siblings with same expanded QName.
        if len(loc)>8192:stop("UNSUPPORTED","RESOURCE_LIMIT")
        n=Node(name,dict(attrs),loc)
        if stack:stack[-1].children.append(n)
        else:root=n
        stack.append(n)
    def end(name):stack.pop()
    def chars(s):
        if stack:stack[-1].texts.append(s)
    def declaration(version,encoding,standalone):
        if encoding and encoding.upper() not in ("UTF-8","UTF8"):stop("UNSUPPORTED","INPUT_REJECTED")
    p.XmlDeclHandler=declaration
    p.StartElementHandler=start;p.EndElementHandler=end;p.CharacterDataHandler=chars
    p.StartDoctypeDeclHandler=reject;p.EntityDeclHandler=reject;p.ExternalEntityRefHandler=reject
    p.SkippedEntityHandler=reject;p.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    try:p.Parse(raw,True)
    except (expat.ExpatError,UnicodeError):stop("REJECTED","INPUT_REJECTED")
    if root is None:stop("REJECTED","INPUT_REJECTED")
    return root
def children(n,name):return [x for x in n.children if x.name==name]
def override(n):return q(XSI,"type") in n.attrs or q(XSI,"nil") in n.attrs
def admission(doc,tenant,context):
    if doc.get("tenant")!=tenant or doc.get("context_id")!=context:stop("REJECTED","TENANT_REJECTED")
    if doc.get("source_pin")!=PIN:stop("UNSUPPORTED","VERSION_UNSUPPORTED")
    if not isinstance(doc.get("xml"),str):stop("REJECTED","INPUT_REJECTED")
    if len(doc["xml"])>MAX_BYTES:stop("UNSUPPORTED","RESOURCE_LIMIT")
    try:raw=doc["xml"].encode("utf-8")
    except UnicodeError:stop("REJECTED","INPUT_REJECTED")
    if len(raw)>MAX_BYTES:stop("UNSUPPORTED","RESOURCE_LIMIT")
    if sha(raw)!=doc.get("sha256"):stop("REJECTED","EVIDENCE_MISMATCH")
    root=parse_xml(raw)
    if root.name!=q(INV,"Invoice"):stop("UNSUPPORTED","ROOT_UNSUPPORTED")
    versions=children(root,q(CBC,"UBLVersionID"))
    if len(versions)>1:stop("INCOMPLETE","VERSION_AMBIGUOUS")
    if versions and (versions[0].children or versions[0].text!="2.1"):stop("UNSUPPORTED","VERSION_UNSUPPORTED")
    totals=children(root,q(CAC,"LegalMonetaryTotal"))
    selected=[root]+versions+children(root,q(CBC,"ID"))+children(root,q(CBC,"IssueDate"))+totals
    selected += [v for t in totals for v in children(t,q(CBC,"PayableAmount"))]
    if any(override(v) for v in selected):stop("UNSUPPORTED","TYPE_OVERRIDE_UNSUPPORTED")
    return root
def finding(rule,subject,ctx,app,verdict,reason,**extra):
    return {"rule":rule,"revision":1,"subject":subject,"context":ctx,"applicability":app,"verdict":verdict,"reason":reason,"certification":"NOT_CERTIFIED",**extra}
def evidence(doc,n):
    return {"artifact_sha256":doc["sha256"],"locator":n.loc,"locator_version":"expanded-qname-index-v1","parser_version":expat.EXPAT_VERSION}
def structural(doc,root,ctx):
    subject=doc["id"];out=[]
    def count(rule,parent,name):
        found=children(parent,name);n=len(found)
        return finding(rule,subject,ctx,"APPLIES","PASS" if n==1 else "FAIL","COUNT_EXACT" if n==1 else "COUNT_MISMATCH",count=n,evidence=[evidence(doc,parent)]+[evidence(doc,x) for x in found])
    for rule,name in zip(RULES[:3],[q(CBC,"ID"),q(CBC,"IssueDate"),q(CAC,"LegalMonetaryTotal")]):
        out.append(count(rule,root,name))
    parents=children(root,q(CAC,"LegalMonetaryTotal"))
    if not parents:out.append(finding(RULES[3],subject,ctx,"DOES_NOT_APPLY","NOT_APPLICABLE","PARENT_ABSENT",evidence=[evidence(doc,root)]))
    elif len(parents)>1:out.append(finding(RULES[3],subject,ctx,"UNDETERMINED","UNKNOWN","PARENT_AMBIGUOUS",evidence=[evidence(doc,x) for x in parents]))
    else:out.append(count(RULES[3],parents[0],q(CBC,"PayableAmount")))
    return out
def number(text):
    if not isinstance(text,str):return "INVALID",None
    if len(text)>40 or any(ord(c) in WHITE for c in text):return "UNSUPPORTED",None
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)",text,re.ASCII):return "INVALID",None
    a,_,b=text.lstrip("+-").partition(".")
    if len(a+b)>38 or len(b)>18:return "UNSUPPORTED",None
    return "PRESENT",(int(a+b)*(-1 if text.startswith("-") else 1),len(b))
def observe(doc,root):
    if root is None:return {"state":"ABSENT"}
    ps=children(root,q(CAC,"LegalMonetaryTotal"))
    if len(ps)!=1:return {"state":"AMBIGUOUS" if ps else "ABSENT","evidence":[evidence(doc,root)]}
    vals=children(ps[0],q(CBC,"PayableAmount"))
    if len(vals)!=1:return {"state":"AMBIGUOUS" if vals else "ABSENT","evidence":[evidence(doc,ps[0])]}
    n=vals[0]
    state,value=("UNSUPPORTED",None) if n.children else number(n.text)
    return {"state":state,"value":value,"currency":n.attrs.get("currencyID"),"lexical":n.text,"evidence":[evidence(doc,n)]}
def compare(pair,docs,roots,ctx):
    def result(v,r,app="APPLIES",**ex):return finding(MONEY,"PAIR",ctx,app,v,r,**ex)
    left,right=pair.get("left"),pair.get("right")
    if not token(left) or not token(right) or left==right:return result("UNKNOWN","METADATA_MISSING","UNDETERMINED")
    if left not in roots or right not in roots:return result("UNKNOWN","VALUE_ABSENT","UNDETERMINED")
    if docs[left]["side"]!="L" or docs[right]["side"]!="R":return result("REQUIRES_REVIEW","METADATA_CONFLICT")
    if not token(pair.get("subject_mapping")):return result("UNKNOWN","METADATA_MISSING","UNDETERMINED")
    a,b=observe(docs[left],roots[left]),observe(docs[right],roots[right])
    ev=a.get("evidence",[])+b.get("evidence",[])
    for state,v,r in [("INVALID","FAIL","VALUE_INVALID"),("AMBIGUOUS","REQUIRES_REVIEW","VALUE_AMBIGUOUS"),("UNSUPPORTED","UNSUPPORTED","VALUE_UNSUPPORTED"),("ABSENT","UNKNOWN","VALUE_ABSENT")]:
        if state in (a["state"],b["state"]):return result(v,r,evidence=ev)
    mapping=pair.get("subject_mapping")
    ca,cb=a["currency"],b["currency"]
    if mapping=="CONFLICT":return result("REQUIRES_REVIEW","METADATA_CONFLICT",evidence=ev)
    if (ca is not None and ca not in {"SYN-A","SYN-B"}) or (cb is not None and cb not in {"SYN-A","SYN-B"}) or (ca is not None and cb is not None and ca!=cb):
        return result("UNSUPPORTED","METADATA_INCOMPATIBLE",evidence=ev)
    if not token(mapping) or ca is None or cb is None:return result("UNKNOWN","METADATA_MISSING",evidence=ev)
    if not mapping.startswith("SYN-"):return result("REQUIRES_REVIEW","METADATA_CONFLICT",evidence=ev)
    x,s=a["value"];y,t=b["value"];k=max(s,t)
    d=x*10**(k-s)-y*10**(k-t)
    return result("PASS" if d==0 else "FAIL","EXACT_EQUAL" if d==0 else "EXACT_DIFFERENT",difference={"coefficient":str(d),"scale":k},evidence=ev,projection=[{"lexical":a["lexical"],"currency":ca,"coefficient":str(x),"scale":s},{"lexical":b["lexical"],"currency":cb,"coefficient":str(y),"scale":t}])
def key(f):return (f["rule"],f["revision"],f["subject"],f["context"])
def aggregate(expected,fs):
    def valid_key(k):
        return isinstance(k,tuple) and len(k)==4 and isinstance(k[0],str) and k[0] in RULES+[MONEY] and type(k[1]) is int and k[1]==1 and token(k[2]) and isinstance(k[3],str) and 0<len(k[3])<=2048
    if not isinstance(expected,list) or not isinstance(fs,list):return {"status":"INCOMPLETE","coverage_complete":False,"expected":0,"findings":0}
    valid=bool(expected) and all(valid_key(k) for k in expected) and len(set(expected))==len(expected)
    ids=set(expected) if valid else set()
    def well(f):
        if not isinstance(f,dict) or not all(k in f for k in ("rule","revision","subject","context")) or not valid_key((f["rule"],f["revision"],f["subject"],f["context"])):return False
        if not isinstance(f.get("verdict"),str) or not isinstance(f.get("applicability"),str):return False
        return (f.get("applicability")=="APPLIES" and f.get("verdict") in {"PASS","FAIL","UNKNOWN","UNSUPPORTED","REQUIRES_REVIEW"}) or (f.get("applicability")=="DOES_NOT_APPLY" and f.get("verdict")=="NOT_APPLICABLE") or (f.get("applicability")=="UNDETERMINED" and f.get("verdict")=="UNKNOWN")
    relevant=[f for f in fs if well(f) and key(f) in ids]
    coverage=valid and len(relevant)==len(fs) and all(sum(key(f)==k for f in relevant)==1 for k in ids)
    if any(f["verdict"]=="FAIL" for f in relevant):status="FAIL"
    elif not coverage or any(f["verdict"] not in {"PASS","NOT_APPLICABLE"} for f in relevant):status="INCOMPLETE"
    elif any(f["verdict"]=="PASS" for f in relevant):status="PASS"
    else:status="NO_APPLICABLE_CHECKS"
    return {"status":status,"coverage_complete":coverage,"expected":len(expected),"findings":len(fs)}
def evaluate(manifest,*,trusted_tenant,trusted_context):
    out={"prototype_version":VERSION,"certification":"NOT_CERTIFIED","limitations":LIMITATIONS,"admissions":{},"findings":[]}
    def reject(reason):
        out["batch_rejection"]=reason;out["aggregate"]={"status":"INCOMPLETE","coverage_complete":False,"expected":0,"findings":0};return out
    if not isinstance(manifest,dict) or manifest.get("synthetic") is not True or not token(trusted_tenant) or not trusted_tenant.startswith("SYN-") or not token(trusted_context) or not trusted_context.startswith("SYN-"):return reject("INPUT_REJECTED")
    if manifest.get("tenant")!=trusted_tenant or manifest.get("context_id")!=trusted_context:return reject("TENANT_REJECTED")
    period=manifest.get("period")
    if not isinstance(period,str) or not re.fullmatch(r"(?!0000)[0-9]{4}-(0[1-9]|1[0-2])",period) or manifest.get("contract_revision")!="1.2":return reject("INPUT_REJECTED")
    ds=manifest.get("documents");pair=manifest.get("pair")
    if not isinstance(ds,list) or not 1<=len(ds)<=2 or any(not isinstance(d,dict) or not token(d.get("id")) or d.get("side") not in ("L","R") for d in ds):return reject("INPUT_REJECTED")
    if len({d["id"] for d in ds})!=len(ds) or len({d["side"] for d in ds})!=len(ds):return reject("INPUT_REJECTED")
    if pair is not None and (not isinstance(pair,dict) or set(pair)!={"left","right","subject_mapping"}):return reject("INPUT_REJECTED")
    if len(ds)==2 and pair is None:return reject("PAIR_REQUIRED")
    ctx=context_key(trusted_tenant,trusted_context,period)
    expected=[(rule,1,d["id"],ctx) for d in ds for rule in RULES]
    if pair is not None:expected.append((MONEY,1,"PAIR",ctx))
    roots={};docs={d["id"]:d for d in ds}
    for d in ds:
        try:root=admission(d,trusted_tenant,trusted_context)
        except AdmissionError as e:out["admissions"][d["id"]]={"status":e.status,"reason":e.reason};continue
        roots[d["id"]]=root;out["admissions"][d["id"]]={"status":"ADMITTED","sha256":d["sha256"]}
        out["findings"].extend(structural(d,root,ctx))
    if pair is not None:out["findings"].append(compare(pair,docs,roots,ctx))
    out["aggregate"]=aggregate(expected,out["findings"])
    return out
def cli():
    p=argparse.ArgumentParser(description="Synthetic technical prototype only")
    p.add_argument("manifest",type=Path);p.add_argument("--tenant",required=True);p.add_argument("--context",required=True)
    a=p.parse_args()
    try:
        with a.manifest.open("rb") as f:raw=f.read(MAX_MANIFEST+1)
        if len(raw)>MAX_MANIFEST:raise ValueError("manifest limit")
        def no_duplicates(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate JSON key")
                d[k]=v
            return d
        def reject_constant(value):raise ValueError("non-finite JSON constant")
        man=json.loads(raw,object_pairs_hook=no_duplicates,parse_constant=reject_constant)
        res=evaluate(man,trusted_tenant=a.tenant,trusted_context=a.context)
        print(json.dumps(res,ensure_ascii=True,indent=2))
    except (ValueError,OSError,RecursionError,UnicodeError) as e:
        print(json.dumps({"certification":"NOT_CERTIFIED","aggregate":{"status":"INCOMPLETE"},"reason":"INPUT_REJECTED"}));return 2
    return 0
if __name__=="__main__":sys.exit(cli())
