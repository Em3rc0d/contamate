# Research only. No third-party packages and no ContaMate imports.
import json, re, random, itertools, decimal, fractions, datetime, sys
from pathlib import Path
from fractions import Fraction
from decimal import Decimal
MAX_RAW=40
MAX_DIGITS=38
MAX_SCALE=18
WHITE={9,10,11,12,13,32,133,160,5760,*range(8192,8203),8232,8233,8239,8287,12288}
PAT=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z",re.ASCII)
groups={}
failures=[]
def check(g,label,ok):
    d=groups.setdefault(g,{"checked":0,"matched":0});d["checked"]+=1;d["matched"]+=int(bool(ok))
    if not ok:failures.append({"group":g,"case":label})
def parse(s):
    if not isinstance(s,str):return "INVALID",None
    if len(s)>MAX_RAW:return "UNSUPPORTED",None
    if any(ord(c) in WHITE for c in s):return "UNSUPPORTED",None
    if not PAT.fullmatch(s):return "INVALID",None
    t=s.lstrip("+-");a,sep,b=t.partition("."); digits=a+b
    if len(digits)>MAX_DIGITS or len(b)>MAX_SCALE:return "UNSUPPORTED",None
    return "VALID",(-1 if s.startswith("-") else 1)*int(digits),len(b)
def classify(s):
    p=parse(s);return p[0]
def aligned(a,b):
    ca,sa=a;cb,sb=b;k=max(sa,sb)
    return ca*10**(k-sa)-cb*10**(k-sb)
def sign(x):return (x>0)-(x<0)
def oracle(a,b):return Fraction(a[0],10**a[1])-Fraction(b[0],10**b[1])
def render(c,s):
    x=str(abs(c)).zfill(s+1)
    return ("-" if c<0 else "")+(x if s==0 else x[:-s]+"."+x[-s:])
lex=[
 ("zero","0","VALID"),("signed zero","-0.00","VALID"),("plus","+1","VALID"),
 ("leading dot",".5","VALID"),("trailing dot","5.","VALID"),("leading zeros","0001","VALID"),
 ("38 digits","9"*38,"VALID"),("39 digits","9"*39,"UNSUPPORTED"),
 ("scale18","0."+"1"*18,"VALID"),("scale19","0."+"1"*19,"UNSUPPORTED"),
 ("40 chars","+9"+"9"*18+"."+"9"*19,"UNSUPPORTED"),
 ("exact 40 chars","+"+"9"*20+"."+"9"*18,"VALID"),
 ("raw beyond cap","9"*41,"UNSUPPORTED"),("huge raw","9"*10000,"UNSUPPORTED"),
 ("zero padding counts","0"*39,"UNSUPPORTED"),("exponent","1e2","INVALID"),("empty","","INVALID"),
 ("sign only","+","INVALID"),("dot only",".","INVALID"),("comma","1,00","INVALID"),
 ("NaN","NaN","INVALID"),("Infinity","Infinity","INVALID"),("unicode digits","１２","INVALID"),
 ("XML edge space"," 1","UNSUPPORTED"),("NBSP","1\u00a0","UNSUPPORTED"),
 ("format char","\u200b1","INVALID"),("newline","1\n","UNSUPPORTED"),("null",None,"INVALID"),
 ("numeric type",1,"INVALID"),("two dots","1.2.3","INVALID"),("minus dot","-.5","VALID")]
for name,s,expect in lex:
    p=parse(s);check("bounded_lexical",name,p[0]==expect)
    if p[0]=="VALID":check("lexical_fraction_oracle",name,Fraction(p[1],10**p[2])==Fraction(Decimal(s)))
def date(s):
    if not isinstance(s,str):return "INVALID"
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",s,re.ASCII):return "UNSUPPORTED"
    try:datetime.date.fromisoformat(s);return "VALID"
    except ValueError:return "INVALID"
for s,exp in [("0001-01-01","VALID"),("9999-12-31","VALID"),("0000-01-01","INVALID"),("2000-02-29","VALID"),("1900-02-29","INVALID"),("2026-02-29","INVALID"),("2024-02-29","VALID"),("2026-13-01","INVALID"),("2026-04-31","INVALID"),("2026-01-01Z","UNSUPPORTED"),("2026-01-01+05:00","UNSUPPORTED"),("2026-1-1","UNSUPPORTED"),(None,"INVALID")]:
    check("bounded_date",repr(s),date(s)==exp)
small=list(itertools.product(range(-10,11),range(4)))
pairs=list(itertools.product(small,repeat=2))
rng=random.Random(20261215)
def sample():
    s=rng.randrange(19);digits=rng.randrange(1,39);c=rng.randrange(10**(digits-1),10**digits)
    return (c*(-1 if rng.randrange(2) else 1),s)
limit=10**38-1
boundary=[(0,0),(0,18),(1,0),(10**18,18),(limit,0),(-limit,0),(limit,18),(-limit,18)]
large_pairs=list(itertools.product(boundary,repeat=2))+[(sample(),sample()) for _ in range(2048)]
for group,seq in [("fraction_small",pairs),("fraction_boundary_seeded",large_pairs)]:
    for a,b in seq:
        d=aligned(a,b);q=oracle(a,b);k=max(a[1],b[1])
        check(group,"exact difference",Fraction(d,10**k)==q)
        check(group,"equality and sign",sign(d)==sign(q))
        check(group,"aligned digit budget",abs(d)<10**57)
# Graph policy model: 2 private tenant nodes and one public node.
nodes=["A","B","PUBLIC"]
allowed=[("A","A"),("A","PUBLIC"),("B","B"),("B","PUBLIC"),("PUBLIC","PUBLIC")]
def reachable(edges,src,dst):
    seen={src};todo=[src]
    while todo:
        x=todo.pop()
        for a,b in edges:
            if a==x and b not in seen:seen.add(b);todo.append(b)
    return dst in seen
for mask in range(1<<len(allowed)):
    es=[e for i,e in enumerate(allowed) if mask&(1<<i)]
    for src,dst in [("A","B"),("B","A"),("PUBLIC","A"),("PUBLIC","B")]:
        check("finite_graph",str(mask)+src+dst,not reachable(es,src,dst))
# Actual mutant behaviors vs contract/reference witnesses. Not production mutation coverage.
mutants=[
 ("raw_coefficient_equality",(1==10)==(oracle((1,0),(10,1))==0)),
 ("reversed_subtraction",sign(-aligned((2,0),(1,0)))==sign(oracle((2,0),(1,0)))),
 ("one_sided_scaling",(1*10-1)==aligned((1,0),(1,0))),
 ("binary_float_equality",(float("9007199254740993")==float("9007199254740992"))==(oracle((9007199254740993,0),(9007199254740992,0))==0)),
 ("unbounded_scale",("VALID" if PAT.fullmatch("0."+"1"*19) else "INVALID")==classify("0."+"1"*19)),
 ("missing_default_zero",(0==0)==False),
 ("empty_all_pass",all([])==False),
 ("unknown_masks_fail",("INCOMPLETE" if "UNKNOWN" in ["UNKNOWN","FAIL"] else "FAIL")=="FAIL"),
 ("public_reverse_edge",not reachable([("A","PUBLIC"),("PUBLIC","B")],"A","B")),
 ("drop_tenant_key",("hash","loc")==("hash","loc") and ("A","hash","loc")==("B","hash","loc"))
]
mutation=[{"id":n,"killed":not same} for n,same in mutants]
totals={"checked":sum(v["checked"] for v in groups.values()),"matched":sum(v["matched"] for v in groups.values())}
out={"status":"PASS" if not failures and all(x["killed"] for x in mutation) else "FAIL","python":sys.version.split()[0],"seed":20261215,"bounds":{"max_raw_scalars":MAX_RAW,"max_digits_including_leading_zero":MAX_DIGITS,"max_scale":MAX_SCALE,"aligned_difference_digits_upper_bound":57},"small_pairs":len(pairs),"boundary_seeded_pairs":len(large_pairs),"graph_subsets":32,"groups":groups,"totals":totals,"mutations":mutation,"failures":failures,"limitations":["Synthetic research, not product or held-out gold.","Fraction is an independent arithmetic representation, not an independent reviewer.","Graph enumerates 3 nodes, not runtime isolation or arbitrary-size proof.","Mutants are isolated witness behaviors, not source-level product mutations.","Resource caps are candidate policy, not statutory limits."]}
print(json.dumps(out,ensure_ascii=True))
if out["status"]!="PASS":sys.exit(1)
