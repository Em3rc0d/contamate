import json,subprocess,sys,tempfile,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
def run(name,raw,expected_exit,expected_status):
 with tempfile.TemporaryDirectory() as t:
  f=Path(t)/"case.json";f.write_bytes(raw)
  r=subprocess.run([sys.executable,str(p/"engine.py"),str(f),"--tenant","SYN-T","--context","SYN-C"],capture_output=True,text=True,timeout=15)
  x=json.loads(r.stdout)
  return {"case":name,"exit":r.returncode,"status":x["aggregate"]["status"],"matched":r.returncode==expected_exit and x["aggregate"]["status"]==expected_status}
raw=(p/"demo.json").read_bytes()
results=[run("demo",raw,0,"FAIL"),run("duplicate_json_key",b'{"synthetic":true,"synthetic":false}',2,"INCOMPLETE"),run("nan_json",b'{"x":NaN}',2,"INCOMPLETE"),run("malformed_json",b'{',2,"INCOMPLETE")]
r=subprocess.run([sys.executable,str(p/"engine.py"),str(p/"demo.json"),"--tenant","SYN-T","--context","SYN-C"],capture_output=True,text=True,timeout=15)
x=json.loads(r.stdout);(p/"demo-result-v011.json").write_text(json.dumps(x,indent=2)+"\n",encoding="utf8")
old=json.loads((p/"demo-result.json").read_text(encoding="utf8"));old["prototype_version"]="0.1.1"
results.append({"case":"demo_semantic_replay","matched":old==x})
# Seal tampering: operate on a disposable workspace, not original evidence.
import shutil
with tempfile.TemporaryDirectory() as t:
 t=Path(t)
 for f in ("verify.py","fixture_oracle.py","engine.py","evaluation.json","evaluation-seal.json"):shutil.copyfile(p/f,t/f)
 cases=json.loads((t/"evaluation.json").read_bytes());cases[0]["expected"]["verdict"]="FAIL"
 tampered=json.dumps(cases,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
 (t/"evaluation.json").write_bytes(tampered)
 seal=json.loads((t/"evaluation-seal.json").read_text(encoding="utf8"));seal["sha256"]=hashlib.sha256(tampered).hexdigest();(t/"evaluation-seal.json").write_text(json.dumps(seal),encoding="utf8")
 r=subprocess.run([sys.executable,str(t/"verify.py")],capture_output=True,text=True,timeout=15)
 results.append({"case":"recomputed_tampered_seal","matched":r.returncode!=0 and "pinned evaluation seal mismatch" in r.stderr})
r=subprocess.run([sys.executable,"-O",str(p/"verify.py")],capture_output=True,text=True,timeout=15)
results.append({"case":"optimized_verifier_rejected","matched":r.returncode!=0 and "without -O" in r.stderr})
out={"status":"PASS" if all(x["matched"] for x in results) else "FAIL","total":len(results),"matched":sum(x["matched"] for x in results),"rows":results}
(p/"operational-receipt.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8");print(json.dumps(out));sys.exit(out["status"]!="PASS")
