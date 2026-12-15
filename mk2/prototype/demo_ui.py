"""Local synthetic demo. Delegates every verdict to engine.evaluate."""
import json, hashlib, platform
from xml.parsers import expat
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from xml.sax.saxutils import escape
from pathlib import Path
import engine

UI_VERSION = "0.1.1"
TENANT, CONTEXT = "SYN-T", "SYN-C"
RULE_NAMES = {
    "PD-STRUCT-001": "Identificador de factura",
    "PD-STRUCT-002": "Fecha de emisión",
    "PD-STRUCT-003": "Total monetario",
    "PD-STRUCT-004": "Importe pagadero",
    "PD-MONEY-001": "Igualdad monetaria exacta",
}
RULE_SOURCES = {
    "PD-STRUCT-001": "DOC-038 · UBL-Invoice-2.1.xsd · línea 120",
    "PD-STRUCT-002": "DOC-038 · UBL-Invoice-2.1.xsd · línea 170",
    "PD-STRUCT-003": "DOC-038 · UBL-Invoice-2.1.xsd · línea 921",
    "PD-STRUCT-004": "DOC-038 · UBL-CommonAggregateComponents-2.1.xsd · línea 21349",
    "PD-MONEY-001": "LOCAL-CONTRACT-V1.2 · Consolidated.decimal_equality (modelo matemático, no prueba del runtime)",
}
FAULTS = ("Sin alteraciones", "Sin identificador", "Fecha duplicada", "Sin total", "Total duplicado", "Sin importe", "Versión no soportada")
CURRENCIES = ("SYN-A", "SYN-B", "Ausente")
MAPPINGS = ("Explícita", "Ausente", "Conflictiva")
MODES = ("Comparar dos documentos", "Evaluar un documento")
PRESETS = {
    "Diferencia exacta": ("100.001", "100.00", "SYN-A", "SYN-A", FAULTS[0], FAULTS[0], MAPPINGS[0], MODES[0]),
    "Importes iguales": ("45.500", "45.50", "SYN-A", "SYN-A", FAULTS[0], FAULTS[0], MAPPINGS[0], MODES[0]),
    "Moneda ausente": ("20", "20", "SYN-A", "Ausente", FAULTS[0], FAULTS[0], MAPPINGS[0], MODES[0]),
    "Monedas distintas": ("20", "20", "SYN-A", "SYN-B", FAULTS[0], FAULTS[0], MAPPINGS[0], MODES[0]),
    "Total duplicado": ("20", "20", "SYN-A", "SYN-A", FAULTS[4], FAULTS[0], MAPPINGS[0], MODES[0]),
    "Identificador ausente": ("20", "20", "SYN-A", "SYN-A", FAULTS[1], FAULTS[0], MAPPINGS[0], MODES[1]),
    "Relación sin confirmar": ("20", "20", "SYN-A", "SYN-A", FAULTS[0], FAULTS[0], MAPPINGS[1], MODES[0]),
    "Versión no soportada": ("20", "20", "SYN-A", "SYN-A", FAULTS[6], FAULTS[0], MAPPINGS[0], MODES[0]),
}
FIELDS = ("amount_a", "amount_b", "currency_a", "currency_b", "fault_a", "fault_b", "mapping", "mode")
def synthetic_xml(amount, currency, fault):
    if not isinstance(amount, str) or len(amount) > 64:
        raise ValueError("El importe admite hasta 64 caracteres de prueba.")
    # Allow only decimal-like test tokens, including invalid exponent and comma cases.
    if any(c not in "0123456789+-.eE, \t" for c in amount):
        raise ValueError("Usa únicamente caracteres numéricos de prueba.")
    if currency not in CURRENCIES or fault not in FAULTS:
        raise ValueError("Configuración sintética desconocida.")
    att = "" if currency == "Ausente" else f' currencyID="{currency}"'
    parts = [f'<Invoice xmlns="{engine.INV}" xmlns:b="{engine.CBC}" xmlns:a="{engine.CAC}">']
    if fault == FAULTS[6]: parts.append("  <b:UBLVersionID>2.3</b:UBLVersionID>")
    if fault != FAULTS[1]: parts.append("  <b:ID>SYN-DEMO</b:ID>")
    parts.append("  <b:IssueDate>2026-02-03</b:IssueDate>")
    if fault == FAULTS[2]: parts.append("  <b:IssueDate>2026-02-04</b:IssueDate>")
    if fault != FAULTS[3]:
        parts.append("  <a:LegalMonetaryTotal>")
        if fault != FAULTS[5]: parts.append(f"    <b:PayableAmount{att}>{escape(amount)}</b:PayableAmount>")
        parts.append("  </a:LegalMonetaryTotal>")
    if fault == FAULTS[4]: parts.append("  <a:LegalMonetaryTotal/>")
    parts.append("</Invoice>")
    return "\n".join(parts)

def build_manifest(values):
    if set(values) != set(FIELDS) or values["mode"] not in MODES or values["mapping"] not in MAPPINGS:
        raise ValueError("Modo o relación desconocidos.")
    docs = []
    for suffix, subject, side in (("a","A","L"),("b","B","R")):
        if suffix == "b" and values["mode"] == MODES[1]: break
        xml = synthetic_xml(values["amount_"+suffix], values["currency_"+suffix], values["fault_"+suffix])
        docs.append({"id":subject,"side":side,"tenant":TENANT,"context_id":CONTEXT,
                     "source_pin":engine.PIN,"xml":xml,"sha256":engine.sha(xml.encode("utf-8"))})
    pair = None if len(docs)==1 else {"left":"A","right":"B","subject_mapping":{MAPPINGS[0]:"SYN-M",MAPPINGS[1]:None,MAPPINGS[2]:"CONFLICT"}[values["mapping"]]}
    return {"synthetic":True,"tenant":TENANT,"context_id":CONTEXT,"period":"2026-02","contract_revision":"1.2","documents":docs,"pair":pair}

def display_difference(difference):
    if difference is None: return "No calculada"
    coef, scale = difference["coefficient"], difference["scale"]
    neg = coef.startswith("-")
    digits = coef.lstrip("-").zfill(scale+1)
    return ("-" if neg else "") + (digits[:-scale]+"."+digits[-scale:] if scale else digits)

def run_case(values):
    manifest=build_manifest(values)
    return manifest,engine.evaluate(manifest,trusted_tenant=TENANT,trusted_context=CONTEXT)

BUNDLE_FORMAT = "contamate.synthetic.case.v1"
MAX_BUNDLE = 256 * 1024
def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("utf8")
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def runtime():
    return {"engine_version":engine.VERSION,"engine_text_sha256":hashlib.sha256(Path(engine.__file__).read_text(encoding="utf8").encode("utf8")).hexdigest(),"ui_version":UI_VERSION,"python":platform.python_version(),"expat":expat.EXPAT_VERSION}
def validate_values(values):
    if not isinstance(values,dict) or set(values)!=set(FIELDS) or any(type(v) is not str for v in values.values()):
        raise ValueError("Parámetros sintéticos inválidos.")
    for suffix in ("a","b"):
        synthetic_xml(values["amount_"+suffix],values["currency_"+suffix],values["fault_"+suffix])
    if values["mode"] not in MODES or values["mapping"] not in MAPPINGS:raise ValueError("Modo o relación inválidos.")
def make_bundle(values,manifest,report):
    validate_values(values)
    if build_manifest(values)!=manifest:raise ValueError("El caso ya no coincide con la evaluación.")
    payload={"format":BUNDLE_FORMAT,"certification":"NOT_CERTIFIED","parameters":dict(values),"manifest":manifest,"report":report,"rule_references":RULE_SOURCES,"runtime":runtime()}
    return {"payload":payload,"sha256":digest(payload)}
def read_bundle(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BUNDLE+1)
    if len(raw)>MAX_BUNDLE:raise ValueError("Paquete demasiado grande.")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("Clave JSON duplicada.")
            d[k]=v
        return d
    def reject_constant(x):raise ValueError("Constante JSON inválida.")
    bundle=json.loads(raw,object_pairs_hook=unique,parse_constant=reject_constant)
    if not isinstance(bundle,dict) or set(bundle)!={"payload","sha256"}:raise ValueError("Formato desconocido.")
    p=bundle["payload"]
    if not isinstance(p,dict) or set(p)!={"format","certification","parameters","manifest","report","rule_references","runtime"}:raise ValueError("Contenido incompleto.")
    if p["format"]!=BUNDLE_FORMAT or p["certification"]!="NOT_CERTIFIED":raise ValueError("Formato o alcance incompatible.")
    if digest(p)!=bundle["sha256"]:raise ValueError("Integridad SHA-256 incorrecta.")
    validate_values(p["parameters"])
    manifest=build_manifest(p["parameters"])
    if canonical(manifest)!=canonical(p["manifest"]):raise ValueError("El XML no corresponde al generador sintético.")
    if p["runtime"]!=runtime() or p["rule_references"]!=RULE_SOURCES:raise ValueError("Versión de ejecución o referencias incompatibles.")
    report=engine.evaluate(manifest,trusted_tenant=TENANT,trusted_context=CONTEXT)
    if canonical(report)!=canonical(p["report"]):raise ValueError("El informe no coincide con la nueva ejecución.")
    return p["parameters"],manifest,report

class Demo:
    def __init__(self, root):
        self.root=root
        root.title("ContaMate | Laboratorio de verificación")
        root.geometry("1180x750")
        root.minsize(960,680)
        root.configure(bg="#f3f5f9")
        root.option_add("*Font", ("Segoe UI",10))
        self.result=None; self.manifest=None; self.loading=False
        self.vars={key:tk.StringVar(root) for key in FIELDS}
        self.preset=tk.StringVar(root,value="Diferencia exacta")
        self.status=tk.StringVar(root,value="Sin evaluar")
        self.coverage=tk.StringVar(root,value="—")
        self.delta=tk.StringVar(root,value="—")
        self.info=tk.StringVar(root,value="Configura y ejecuta un caso sintético.")
        self.style()
        self.build()
        for var in self.vars.values(): var.trace_add("write",self.changed)
        self.load_preset()
        self.evaluate()
    def style(self):
        s=ttk.Style(self.root);s.theme_use("clam")
        s.configure(".",font=("Segoe UI",10),background="#ffffff",foreground="#18283c")
        s.configure("TFrame",background="#ffffff")
        s.configure("TLabel",background="#ffffff",foreground="#18283c")
        s.configure("Muted.TLabel",foreground="#526478")
        s.configure("Section.TLabel",font=("Segoe UI",11,"bold"))
        s.configure("Primary.TButton",background="#145dbf",foreground="white",padding=(12,8),font=("Segoe UI",10,"bold"))
        s.map("Primary.TButton",background=[("active","#104b9b"),("disabled","#9caec7")])
        s.configure("TButton",padding=(8,5))
        s.configure("Treeview",rowheight=27,font=("Segoe UI",10),background="#ffffff",fieldbackground="#ffffff")
        s.configure("Treeview.Heading",font=("Segoe UI",9,"bold"),background="#e9eef5",foreground="#18283c")
        s.map("Treeview",background=[("selected","#dce9fa")],foreground=[("selected","#142c4e")])
        s.configure("TNotebook",background="#f3f5f9",borderwidth=0)
        s.configure("TNotebook.Tab",padding=(12,6))
    def build(self):
        head=tk.Frame(self.root,bg="#152a43",padx=20,pady=13);head.pack(fill="x")
        tk.Label(head,text="ContaMate / Laboratorio",bg="#152a43",fg="white",font=("Segoe UI",19,"bold")).pack(side="left")
        tk.Label(head,text=f"Motor {engine.VERSION}   ·   Demo {UI_VERSION}   ·   LOCAL",bg="#152a43",fg="#d8e6f6",font=("Segoe UI",10)).pack(side="right")
        warning=tk.Label(self.root,text="SOLO DATOS SINTÉTICOS  •  No certificado. No valida cumplimiento UBL, contable ni SUNAT.",anchor="w",bg="#fff2d8",fg="#67470a",padx=20,pady=8,font=("Segoe UI",10,"bold"));warning.pack(fill="x")
        body=tk.Frame(self.root,bg="#f3f5f9",padx=12,pady=12);body.pack(fill="both",expand=True)
        body.columnconfigure(0,minsize=340);body.columnconfigure(1,weight=1);body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,padding=12);left.grid(row=0,column=0,sticky="ns",padx=(0,10));left.columnconfigure(0,weight=1)
        right=ttk.Frame(body,padding=12);right.grid(row=0,column=1,sticky="nsew");right.columnconfigure(0,weight=1);right.rowconfigure(3,weight=1);right.rowconfigure(5,weight=1)
        ttk.Label(left,text="Caso sintético",style="Section.TLabel").pack(anchor="w")
        self.preset_box=ttk.Combobox(left,textvariable=self.preset,values=list(PRESETS),state="readonly",width=32)
        self.preset_box.pack(fill="x",pady=(5,8));self.preset_box.bind("<<ComboboxSelected>>",lambda _:self.load_preset())
        self.field(left,"Modo","mode",MODES)
        self.doc_frame(left,"Documento A","a")
        self.bframe=self.doc_frame(left,"Documento B","b")
        self.mapping_frame=self.field(left,"Relación","mapping",MAPPINGS)
        self.run_button=ttk.Button(left,text="Ejecutar verificación",style="Primary.TButton",command=self.evaluate);self.run_button.pack(fill="x",pady=(12,5))
        self.export_button=ttk.Button(left,text="Guardar caso reproducible",command=self.export);self.export_button.pack(fill="x")
        self.import_button=ttk.Button(left,text="Abrir caso guardado",command=self.import_case);self.import_button.pack(fill="x",pady=(5,0))
        ttk.Label(left,text="Solo se generan facturas ficticias. No se admite carga de documentos reales.",wraplength=268,style="Muted.TLabel").pack(anchor="w",pady=(9,0))
        ttk.Label(right,text="Resultado de verificación",style="Section.TLabel").grid(row=0,column=0,sticky="w")
        metrics=ttk.Frame(right);metrics.grid(row=1,column=0,sticky="ew",pady=(8,8))
        for i,(label,var) in enumerate((("Resultado",self.status),("Cobertura",self.coverage),("Diferencia A − B",self.delta))):
            metrics.columnconfigure(i,weight=1)
            cell=tk.Frame(metrics,bg="#eef3f9",padx=10,pady=7);cell.grid(row=0,column=i,sticky="nsew",padx=(0,6) if i<2 else (0,0))
            tk.Label(cell,text=label,bg="#eef3f9",fg="#526478",anchor="w",font=("Segoe UI",9)).pack(fill="x")
            lbl=tk.Label(cell,textvariable=var,bg="#eef3f9",fg="#18283c",anchor="w",font=("Segoe UI",14,"bold"),wraplength=170,justify="left");lbl.pack(fill="x")
            if i==0:self.status_label=lbl
        ttk.Label(right,textvariable=self.info,style="Muted.TLabel",wraplength=710).grid(row=2,column=0,sticky="ew",pady=(0,6))
        table=ttk.Frame(right);table.grid(row=3,column=0,sticky="nsew");table.columnconfigure(0,weight=1);table.rowconfigure(0,weight=1)
        self.tree=ttk.Treeview(table,columns=("subject","check","verdict","reason"),show="headings",selectmode="browse",height=9)
        for name,title,w,stretch in (("subject","Sujeto",65,False),("check","Comprobación",205,True),("verdict","Estado",132,False),("reason","Motivo",180,True)):
            self.tree.heading(name,text=title);self.tree.column(name,width=w,minwidth=55,stretch=stretch)
        self.tree.grid(row=0,column=0,sticky="nsew")
        sc=ttk.Scrollbar(table,orient="vertical",command=self.tree.yview);sc.grid(row=0,column=1,sticky="ns");self.tree.configure(yscrollcommand=sc.set)
        hs=ttk.Scrollbar(table,orient="horizontal",command=self.tree.xview);hs.grid(row=1,column=0,sticky="ew");self.tree.configure(xscrollcommand=hs.set)
        for name,color in (("PASS","#156b45"),("FAIL","#a52323"),("UNKNOWN","#825719"),("UNSUPPORTED","#825719"),("REQUIRES_REVIEW","#825719"),("NOT_APPLICABLE","#58687c")):self.tree.tag_configure(name,foreground=color)
        self.tree.bind("<<TreeviewSelect>>",self.select_finding)
        ttk.Label(right,text="Evidencia y trazabilidad",style="Section.TLabel").grid(row=4,column=0,sticky="w",pady=(10,5))
        self.tabs=ttk.Notebook(right);self.tabs.grid(row=5,column=0,sticky="nsew")
        self.detail=self.text_tab("Hallazgo seleccionado")
        self.xml=self.text_tab("XML generado")
        self.raw=self.text_tab("Informe JSON")
    def field(self,parent,label,key,options=None):
        row=ttk.Frame(parent);row.pack(fill="x",pady=2)
        row.columnconfigure(1,weight=1)
        ttk.Label(row,text=label,width=13).grid(row=0,column=0,sticky="w",padx=(0,4))
        w=ttk.Combobox(row,textvariable=self.vars[key],values=options,state="readonly",width=19) if options else ttk.Entry(row,textvariable=self.vars[key],width=19)
        w.grid(row=0,column=1,sticky="ew");return row
    def doc_frame(self,parent,title,suffix):
        f=ttk.Frame(parent);f.pack(fill="x",pady=(8,0))
        ttk.Label(f,text=title,style="Section.TLabel").pack(anchor="w")
        self.field(f,"Importe exacto","amount_"+suffix)
        self.field(f,"Moneda","currency_"+suffix,CURRENCIES)
        self.field(f,"Alteración","fault_"+suffix,FAULTS)
        return f
    def text_tab(self,name):
        frame=ttk.Frame(self.tabs);self.tabs.add(frame,text=name)
        frame.columnconfigure(0,weight=1);frame.rowconfigure(0,weight=1)
        t=tk.Text(frame,wrap="word",font=("Consolas",10),bg="#f8fafc",fg="#21344b",borderwidth=0,padx=9,pady=7,state="disabled",height=7)
        t.grid(row=0,column=0,sticky="nsew")
        sb=ttk.Scrollbar(frame,command=t.yview);sb.grid(row=0,column=1,sticky="ns");t.configure(yscrollcommand=sb.set)
        return t
    @staticmethod
    def text(widget,text):
        widget.configure(state="normal");widget.delete("1.0","end");widget.insert("1.0",text);widget.configure(state="disabled")
    def values(self):return {k:v.get() for k,v in self.vars.items()}
    def load_preset(self):
        self.loading=True
        try:
            for k,v in zip(FIELDS,PRESETS[self.preset.get()]):self.vars[k].set(v)
        finally:self.loading=False
        self.changed()
    def changed(self,*_):
        if self.loading:return
        single=self.vars["mode"].get()==MODES[1]
        for frame in (self.bframe,self.mapping_frame):
            for w in frame.winfo_children():
                for child in (w.winfo_children() if isinstance(w,ttk.Frame) else [w]):
                    if isinstance(child,ttk.Entry):child.configure(state="disabled" if single else ("readonly" if isinstance(child,ttk.Combobox) else "normal"))
        self.result=None;self.manifest=None
        self.status.set("Sin evaluar");self.coverage.set("—");self.delta.set("—");self.status_label.configure(fg="#18283c")
        self.info.set("Caso modificado. Ejecuta la verificación para actualizar el informe.")
        self.tree.delete(*self.tree.get_children());self.text(self.detail,"Sin hallazgo seleccionado.");self.text(self.raw,"Sin informe vigente.");self.text(self.xml,"Ejecuta para generar el XML.")
        self.export_button.configure(state="disabled")
    def evaluate(self):
        self.changed()
        try:self.manifest,self.result=run_case(self.values())
        except ValueError as e:self.info.set(str(e));return
        r=self.result;agg=r["aggregate"]
        self.status.set(agg["status"]);self.status_label.configure(fg={"PASS":"#156b45","FAIL":"#a52323"}.get(agg["status"],"#825719"))
        self.coverage.set(f'{agg["findings"]}/{agg["expected"]} · '+("Completa" if agg["coverage_complete"] else "Parcial"))
        money=next((x for x in r["findings"] if x["rule"]=="PD-MONEY-001"),None)
        self.delta.set(display_difference(money.get("difference") if money else None))
        admissions=" · ".join(f"{k}: {v['status']}"+(f" ({v['reason']})" if "reason" in v else "") for k,v in r["admissions"].items())
        self.info.set(admissions+(" · "+r["batch_rejection"] if "batch_rejection" in r else ""))
        for i,x in enumerate(r["findings"]):
            self.tree.insert("","end",iid=str(i),values=(x["subject"],RULE_NAMES[x["rule"]],x["verdict"],x["reason"]),tags=(x["verdict"],))
        self.text(self.xml,"\n\n".join(f"Documento {d['id']} · SHA-256 {d['sha256']}\n{d['xml']}" for d in self.manifest["documents"]))
        self.text(self.raw,json.dumps(r,ensure_ascii=False,indent=2))
        if self.tree.get_children():
            target=str(r["findings"].index(money)) if money else "0";self.tree.selection_set(target);self.tree.see(target);self.select_finding()
        else:self.text(self.detail,"No se generaron hallazgos. Revisa los estados de admisión y el informe JSON.")
        self.export_button.configure(state="normal")
    def select_finding(self,*_):
        if self.result is None or not self.tree.selection():return
        i=int(self.tree.selection()[0]);x=self.result["findings"][i]
        lines=[f"{RULE_NAMES[x['rule']]} · {x['rule']} r{x['revision']}",
               f"Sujeto: {x['subject']}   |   Estado: {x['verdict']}",
               f"Aplicabilidad: {x['applicability']}   |   Motivo: {x['reason']}",
               "", "REFERENCIA DE LA REGLA (no certificada)", RULE_SOURCES[x["rule"]]]
        if "count" in x:lines.extend(["",f"Ocurrencias observadas: {x['count']} (esperada: 1)"])
        if "difference" in x:
            lines.extend(["",f"Diferencia exacta: {display_difference(x['difference'])}",
                          f"Coeficiente: {x['difference']['coefficient']} · Escala: {x['difference']['scale']}"])
            for i,v in enumerate(x.get("projection",[])):lines.append(f"Documento {'AB'[i]}: {v['lexical']} · {v['currency']}")
        lines.extend(["","EVIDENCIA DEL DOCUMENTO"])
        for n,ev in enumerate(x.get("evidence",[]),1):
            lines.extend([f"[{n}] SHA-256: {ev['artifact_sha256']}",ev["locator"],
                          f"{ev['locator_version']} · {ev['parser_version']}",""])
        if not x.get("evidence"):lines.append("No hay observación localizada para este resultado.")
        self.text(self.detail,"\n".join(lines))
    def export(self):
        if self.result is None:return
        path=filedialog.asksaveasfilename(parent=self.root,title="Guardar informe sintético",defaultextension=".json",filetypes=[("JSON","*.json")],initialfile="contamate-synthetic-case.json")
        if not path:return
        try:Path(path).write_text(json.dumps(make_bundle(self.values(),self.manifest,self.result),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        except (OSError,ValueError) as e:messagebox.showerror("No se guardó el caso",str(e),parent=self.root)
        else:self.info.set("Caso reproducible guardado. SHA-256 no equivale a firma.")
    def import_case(self):
        path=filedialog.askopenfilename(parent=self.root,title="Abrir caso sintético",filetypes=[("JSON","*.json")])
        if not path:return
        try:values,_,_=read_bundle(path)
        except (OSError,ValueError,TypeError,RecursionError) as e:
            messagebox.showerror("Caso rechazado",str(e),parent=self.root);return
        self.loading=True
        try:
            for k,v in values.items():self.vars[k].set(v)
            self.preset.set(next((name for name,items in PRESETS.items() if dict(zip(FIELDS,items))==values),"Caso personalizado"))
        finally:self.loading=False
        self.evaluate();self.info.set("Caso reproducido: integridad y resultado coinciden.")

def main():
    root=tk.Tk();Demo(root);root.mainloop()

if __name__=="__main__":main()
