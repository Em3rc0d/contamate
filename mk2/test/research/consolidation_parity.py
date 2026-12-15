# Research parity only: executes Lean and compares typed inputs, no product code.
import json, subprocess, pathlib, os, itertools, hashlib, sys
from collections import Counter
from fractions import Fraction
p=pathlib.Path(__file__).resolve().parent
env=dict(os.environ);env["LEAN_PATH"]=str(p)
lean=p/"portable"/"lean-4.24.0-windows"/"bin"/"lean.exe"
r=subprocess.run([str(lean),"-DwarningAsError=true","--run","Parity.lean"],cwd=p,env=env,capture_output=True,text=True,encoding="utf8",errors="replace",timeout=120)
if r.returncode:print(r.stdout+r.stderr);sys.exit(1)
(p/"parity-output.csv").write_text(r.stdout,encoding="utf8")
A=(1,2,1,1);B=(2,2,1,1); keys=[[],[A],[A,B],[A,A]]
outcomes=["pass","fail","unknown","unsupported","review","notApplicable","undetermined","malformed"]
findings=list(itertools.product([A,B,(1,1,1,1),(1,2,2,1),(1,2,1,2)],outcomes))
vectors=[[]]+[[f] for f in findings]+[[f,g] for f in findings for g in findings]
def oracle(ks,fs):
    expected=set(ks)
    valid=bool(ks) and len(ks)==len(expected)
    counts=Counter(k for k,v in fs)
    coverage=valid and set(counts)==expected and all(n==1 for n in counts.values()) and all(v!="malformed" for k,v in fs)
    selected=[v for k,v in fs if k in expected and v!="malformed"]
    if valid and "fail" in selected: status="FAIL"
    elif not coverage or any(v not in ("pass","notApplicable") for v in selected):status="INCOMPLETE"
    elif "pass" in selected:status="PASS"
    else:status="NO_APPLICABLE_CHECKS"
    return status,str(coverage).lower()
counts=Counter();errors=[];observed=Counter();seen=Counter()
for line in r.stdout.splitlines():
    row=line.split(",")
    if row[0]=="D":
        a,s,b,t,d=map(int,row[1:])
        actual=Fraction(d,10**max(s,t))
        expected=Fraction(a,10**s)-Fraction(b,10**t)
        counts["arithmetic"]+=1;seen[("D",a,s,b,t)]+=1
        if actual!=expected:errors.append(line)
    elif row[0]=="A":
        i,j=map(int,row[1:3]);want=oracle(keys[i],vectors[j])
        counts["aggregation"]+=1;seen[("A",i,j)]+=1;observed[row[3]]+=1
        if tuple(row[3:])!=want:errors.append(line)
    else:errors.append("unexpected output "+line)
small=list(itertools.product(range(-10,11),range(4)))
n=10**38-1;boundary=[(0,0),(0,18),(1,0),(10**18,18),(n,0),(-n,0),(n,18),(-n,18)]
expected_seen=Counter(("D",a,s,b,t) for values in (small,boundary) for a,s in values for b,t in values)
expected_seen.update(("A",i,j) for i in range(len(keys)) for j in range(len(vectors)))
if seen!=expected_seen:errors.append("coverage mismatch")
out={"status":"PASS" if not errors else "FAIL","counts":dict(counts),"expected":{"arithmetic":7120,"aggregation":6564},"total":sum(counts.values()),"matched":sum(counts.values())-len(errors),"distinct_arithmetic_inputs":len({x for x in seen if x[0]=="D"}),"aggregation_statuses":dict(observed),"coverage_exact":seen==expected_seen,"lean_stdout_sha256":hashlib.sha256(r.stdout.encode("utf8")).hexdigest(),"errors":errors[:20],"limitations":["Typed numeric IDs and outcome tags; no lexical decoder or runtime proof.","Finite coordinator parity, no independent gold.","Lean --run evaluates code; universal proof compilation separate."]}
(p/"consolidation-parity-receipt.json").write_text(json.dumps(out,indent=2),encoding="utf8")
print(json.dumps(out))
if errors:sys.exit(1)
