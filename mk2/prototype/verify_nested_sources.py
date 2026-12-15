import json,pathlib,hashlib,zipfile,xml.etree.ElementTree as ET
p=pathlib.Path(__file__).resolve().parent
cat=json.loads((p/"nested_catalog.json").read_text(encoding="utf8"))
pin="60b80d76394a8a2add90723ecb8e0e2e9d826775de9749df37a72d60703f86ed"
a=pathlib.Path.home()/"ContaMate-Research"/"MK2-A-R1-retry02"/(pin+".zip")
assert hashlib.sha256(a.read_bytes()).hexdigest()==pin
ns={"xs":"http://www.w3.org/2001/XMLSchema"}
rules={r["candidate"]:r for r in cat["rules"]+cat["path_support"]+cat["arithmetic"]["source_refs"]}
rows=[]
with zipfile.ZipFile(a) as z:
 for r in rules.values():
  s=r["source"];b=z.read(s["member"]);assert hashlib.sha256(b).hexdigest()==s["sha256"]
  root=ET.fromstring(b);hits=root.findall(f"xs:complexType[@name='{r['parent_type']}']/xs:sequence/xs:element[@ref='{r['child_ref']}']",ns);assert len(hits)==1
  e=hits[0];mx=e.get("maxOccurs","1");actual={"min":int(e.get("minOccurs","1")),"max":None if mx=="unbounded" else int(mx)};assert actual==r["cardinality"]
  rows.append({"candidate":r["candidate"],"source":s,"cardinality":actual})
 # Establish exact declaration-to-parent-type links, not just element names.
 agg=ET.fromstring(z.read("xsd/common/UBL-CommonAggregateComponents-2.1.xsd"))
 types={}
 for name,typ in [("AccountingSupplierParty","SupplierPartyType"),("AccountingCustomerParty","CustomerPartyType"),("InvoiceLine","InvoiceLineType"),("Party","PartyType"),("PartyIdentification","PartyIdentificationType"),("LegalMonetaryTotal","MonetaryTotalType")]:
  hits=agg.findall(f"xs:element[@name='{name}']",ns);assert len(hits)==1 and hits[0].get("type").split(":")[-1]==typ
  types[name]=typ
out={"status":"PASS","matched_declarations":len(rows),"type_links":types,"rows":rows,"archive_sha256":pin,"catalog_sha256":hashlib.sha256(json.dumps(cat,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest(),"limitation":"Source declarations and type links, not full instance validation or normative authority for the sum assertion."}
(p/"nested-source-receipt.json").write_text(json.dumps(out,indent=2)+"\n",encoding="utf8");print(json.dumps({k:v for k,v in out.items() if k!="rows"}))
