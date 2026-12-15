import json, pathlib, hashlib, zipfile, xml.etree.ElementTree as ET
p=pathlib.Path(__file__).resolve().parent
c=json.loads((p/"expansion_catalog.json").read_text(encoding="utf8"))
pin="60b80d76394a8a2add90723ecb8e0e2e9d826775de9749df37a72d60703f86ed"
archive=pathlib.Path.home()/"ContaMate-Research"/"MK2-A-R1-retry02"/(pin+".zip")
assert hashlib.sha256(archive.read_bytes()).hexdigest()==pin
ns={"xs":"http://www.w3.org/2001/XMLSchema"}
rows=[]
with zipfile.ZipFile(archive) as z:
 for r in c["rules"]:
  s=r["source"];b=z.read(s["member"])
  assert hashlib.sha256(b).hexdigest()==s["sha256"]
  root=ET.fromstring(b)
  path=f"xs:complexType[@name='{r['parent_type']}']/xs:sequence/xs:element[@ref='{r['child_ref']}']"
  found=root.findall(path,ns);assert len(found)==1,(r["id"],len(found))
  e=found[0];mx=e.get("maxOccurs","1");actual={"min":int(e.get("minOccurs","1")),"max":None if mx=="unbounded" else int(mx)}
  assert actual==r["cardinality"]
  rows.append({"id":r["id"],"source":s,"cardinality":actual,"status":"MATCH"})
out={"status":"PASS","archive_sha256":pin,"matched":len(rows),"rows":rows,"limitations":"Selected source declaration mapping only; no instance-level XSD validation or legal inference."}
(p/"expansion-source-receipt.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8")
print(json.dumps({"status":out["status"],"matched":len(rows)}))
