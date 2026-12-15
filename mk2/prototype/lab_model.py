"""Unified synthetic lab model. Never computes or overrides a verdict."""
import hashlib,json,platform
from pathlib import Path
from xml.parsers import expat
from xml.sax.saxutils import escape
import engine,expansion,nested,demo_ui as legacy
VERSION="0.1.0"
FORMAT="contamate.synthetic.lab.v1"
MAX_BUNDLE=8*1024*1024
PROFILES={"Básico (5)":"base","Ampliado (17)":"expanded","Anidado (25/26)":"nested"}
CURRENCIES=("SYN-A","SYN-B","Ausente")
FAULTS=("Normal","Sin ID","Sin importe","Sin Item","Importe duplicado")
ROLES=("Normal","Ausente","Duplicado","Sin identificación")
MODES=("Un documento","Dos documentos")
MAPPINGS=("Explícita","Ausente","Conflictiva")
TENANT,CONTEXT="SYN-T","SYN-C"
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def doc():
    return {"payable":"150.00","header":"150.00","currency":"SYN-A","supplier":"Normal","customer":"Normal","lines":[{"amount":"100.001","currency":"SYN-A","fault":"Normal"},{"amount":"49.999","currency":"SYN-A","fault":"Normal"}]}
def defaults():
    return {"profile":"nested","mode":MODES[0],"mapping":MAPPINGS[0],"sum_lines":True,"documents":[doc(),doc()]}
def valid_amount(s,absent=False):
    if absent and s=="":return
    if type(s) is not str or len(s)>64 or any(c not in "0123456789+-.eE, \t" for c in s):raise ValueError("Importe: solo caracteres numéricos sintéticos, hasta 64.")
def validate(p):
    if not isinstance(p,dict) or set(p)!={"profile","mode","mapping","sum_lines","documents"} or p["profile"] not in PROFILES.values() or p["mode"] not in MODES or p["mapping"] not in MAPPINGS or type(p["sum_lines"]) is not bool:raise ValueError("Configuración inválida.")
    ds=p["documents"]
    if not isinstance(ds,list) or len(ds)!=2:raise ValueError("Se requieren dos configuraciones de documento.")
    for d in ds:
        if not isinstance(d,dict) or set(d)!={"payable","header","currency","supplier","customer","lines"}:raise ValueError("Documento inválido.")
        valid_amount(d["payable"]);valid_amount(d["header"],True)
        if d["currency"] not in CURRENCIES or d["supplier"] not in ROLES or d["customer"] not in ROLES:raise ValueError("Moneda o participante inválido.")
        if not isinstance(d["lines"],list) or len(d["lines"])>32:raise ValueError("Máximo 32 líneas por documento.")
        for l in d["lines"]:
            if not isinstance(l,dict) or set(l)!={"amount","currency","fault"}:raise ValueError("Línea inválida.")
            valid_amount(l["amount"])
            if l["currency"] not in CURRENCIES or l["fault"] not in FAULTS:raise ValueError("Moneda o alteración inválida.")
def amount(tag,value,currency):
    attr="" if currency=="Ausente" else ' currencyID="'+currency+'"'
    return f"<b:{tag}{attr}>{escape(value)}</b:{tag}>"
def role(name,mode):
    if mode=="Ausente":return ""
    identity="" if mode=="Sin identificación" else "<a:PartyIdentification><b:ID>SYN-PARTY</b:ID></a:PartyIdentification>"
    v=f"<a:{name}><a:Party>{identity}</a:Party></a:{name}>"
    return v*2 if mode=="Duplicado" else v
def xml(d,i):
    nodes=[f'<Invoice xmlns="{engine.INV}" xmlns:b="{engine.CBC}" xmlns:a="{engine.CAC}">',
           f"<b:ID>SYN-LAB-{i}</b:ID>","<b:IssueDate>2026-02-03</b:IssueDate>",
           role("AccountingSupplierParty",d["supplier"]),role("AccountingCustomerParty",d["customer"]),
           "<a:LegalMonetaryTotal>"]
    if d["header"]!="":nodes.append(amount("LineExtensionAmount",d["header"],d["currency"]))
    nodes.extend([amount("PayableAmount",d["payable"],d["currency"]),"</a:LegalMonetaryTotal>"])
    for j,l in enumerate(d["lines"],1):
        nodes.append("<a:InvoiceLine>")
        if l["fault"]!="Sin ID":nodes.append(f"<b:ID>{j}</b:ID>")
        if l["fault"]!="Sin importe":nodes.append(amount("LineExtensionAmount",l["amount"],l["currency"])*(2 if l["fault"]=="Importe duplicado" else 1))
        if l["fault"]!="Sin Item":nodes.append("<a:Item/>")
        nodes.append("</a:InvoiceLine>")
    nodes.append("</Invoice>")
    return "\n".join(x for x in nodes if x)
def manifest(p):
    validate(p);ds=[]
    for i,d in enumerate(p["documents"][:1 if p["mode"]==MODES[0] else 2]):
        s=xml(d,i+1);ds.append({"id":"AB"[i],"side":"LR"[i],"tenant":TENANT,"context_id":CONTEXT,"source_pin":engine.PIN,"xml":s,"sha256":engine.sha(s.encode())})
    pair=None if len(ds)==1 else {"left":"A","right":"B","subject_mapping":{"Explícita":"SYN-M","Ausente":None,"Conflictiva":"CONFLICT"}[p["mapping"]]}
    return {"synthetic":True,"tenant":TENANT,"context_id":CONTEXT,"period":"2026-02","contract_revision":"1.2","documents":ds,"pair":pair}
def evaluate(p):
    m=manifest(p);kw={"trusted_tenant":TENANT,"trusted_context":CONTEXT}
    if p["profile"]=="base":r=engine.evaluate(m,**kw)
    elif p["profile"]=="expanded":r=expansion.evaluate(m,**kw)
    else:r=nested.evaluate(m,sum_lines=p["sum_lines"],**kw)
    return m,r
def rules():
    result={k:{"title":v,"source":legacy.RULE_SOURCES[k],"authority":"SELECTED_XSD_CARDINALITY" if k!="PD-MONEY-001" else "LOCAL_SYNTHETIC_ASSERTION_ONLY"} for k,v in legacy.RULE_NAMES.items()}
    for r in expansion.catalog()+nested.catalog()["rules"]:
        result[r["id"]]={"title":r["child_ref"].split(":")[1]+" · "+r["parent_type"],"source":r["source"],"bounds":r["cardinality"],"authority":"SELECTED_XSD_CARDINALITY"}
    r=nested.catalog()["arithmetic"]
    result[r["id"]]={"title":"Suma exacta de líneas","source":r["source_refs"],"authority":r["authority"],"condition":r["condition"]}
    return result
def runtime():
    return {"lab":VERSION,"engine":engine.VERSION,"expanded":expansion.VERSION,"nested":nested.VERSION,"python":platform.python_version(),"expat":expat.EXPAT_VERSION,"catalogs":[expansion.CATALOG_SHA,nested.CATALOG_SHA],"modules":{**{m.__name__:hashlib.sha256(Path(m.__file__).read_text(encoding="utf8").encode()).hexdigest() for m in (engine,expansion,nested,legacy)},"lab_model":hashlib.sha256(Path(__file__).read_text(encoding="utf8").encode()).hexdigest()}}
def make_bundle(p,m,r):
    actual_m,actual_r=evaluate(p)
    if canonical(actual_m)!=canonical(m) or canonical(actual_r)!=canonical(r):raise ValueError("Evaluación desactualizada.")
    payload={"format":FORMAT,"certification":"NOT_CERTIFIED","parameters":p,"manifest":m,"report":r,"runtime":runtime(),"rules":rules()}
    return {"payload":payload,"sha256":digest(payload)}
def read_bundle(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BUNDLE+1)
    if len(raw)>MAX_BUNDLE:raise ValueError("Paquete demasiado grande.")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("Clave duplicada.")
            d[k]=v
        return d
    def invalid(x):raise ValueError("Constante inválida.")
    b=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
    if not isinstance(b,dict) or set(b)!={"payload","sha256"} or not isinstance(b["payload"],dict):raise ValueError("Paquete inválido.")
    p=b["payload"]
    if p.get("format")!=FORMAT:raise ValueError("Formato anterior u otro formato. Usa Abrir-ContaMate.pyw para los casos v1 anteriores.")
    if set(p)!={"format","certification","parameters","manifest","report","runtime","rules"} or p["certification"]!="NOT_CERTIFIED" or digest(p)!=b["sha256"]:raise ValueError("Integridad o alcance inválido.")
    if p["runtime"]!=runtime() or p["rules"]!=rules():raise ValueError("Versión o catálogo incompatible.")
    m,r=evaluate(p["parameters"])
    if canonical(m)!=canonical(p["manifest"]) or canonical(r)!=canonical(p["report"]):raise ValueError("El caso no coincide con una nueva ejecución sintética.")
    return p["parameters"],m,r
