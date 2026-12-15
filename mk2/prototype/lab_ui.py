"""Unified local Tk laboratory, using the three unchanged verifier profiles."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
import json,copy
import lab_model as m
from demo_ui import display_difference
PRESETS=("Suma exacta","Diferencia de líneas","Falta Item","Moneda incompatible","Proveedor duplicado","Comparación de documentos")
def preset(name):
    p=m.defaults();d=p["documents"][0]
    if name==PRESETS[1]:d["header"]="149.99"
    elif name==PRESETS[2]:d["lines"][1]["fault"]="Sin Item"
    elif name==PRESETS[3]:d["lines"][1]["currency"]="SYN-B"
    elif name==PRESETS[4]:d["supplier"]="Duplicado"
    elif name==PRESETS[5]:p["mode"]=m.MODES[1];p["documents"][1]["payable"]="150.001"
    return p
class DocEditor:
    def __init__(self,parent,changed):
        self.changed=changed;self.loading=False;self.lines=[];self.frame=ttk.Frame(parent,padding=8)
        self.vars={k:tk.StringVar() for k in ("payable","header","currency","supplier","customer")}
        for i,(key,label,opts) in enumerate([("payable","Pagadero",None),("header","Total de líneas",None),("currency","Moneda",m.CURRENCIES),("supplier","Proveedor",m.ROLES),("customer","Cliente",m.ROLES)]):
            ttk.Label(self.frame,text=label).grid(row=i,column=0,sticky="w",pady=1)
            w=ttk.Combobox(self.frame,textvariable=self.vars[key],values=opts,state="readonly",width=17) if opts else ttk.Entry(self.frame,textvariable=self.vars[key],width=17)
            w.grid(row=i,column=1,sticky="ew",pady=1)
            self.vars[key].trace_add("write",lambda *_:self.notify())
        self.frame.columnconfigure(1,weight=1);self.frame.rowconfigure(6,weight=1)
        ttk.Label(self.frame,text="Líneas · hasta 32",style="Section.TLabel").grid(row=5,column=0,columnspan=2,sticky="w",pady=(9,4))
        box=ttk.Frame(self.frame);box.grid(row=6,column=0,columnspan=2,sticky="nsew");box.rowconfigure(0,weight=1);box.columnconfigure(0,weight=1)
        self.tree=ttk.Treeview(box,columns=("amount","currency","fault"),show="headings",height=3,selectmode="browse")
        for c,t,w in [("amount","Importe",100),("currency","Moneda",68),("fault","Alteración",112)]:
            self.tree.heading(c,text=t);self.tree.column(c,width=w,minwidth=50)
        self.tree.grid(row=0,column=0,sticky="nsew");sb=ttk.Scrollbar(box,command=self.tree.yview);sb.grid(row=0,column=1,sticky="ns");self.tree.configure(yscrollcommand=sb.set)
        self.tree.bind("<<TreeviewSelect>>",self.select)
        self.line_vars={k:tk.StringVar() for k in ("amount","currency","fault")}
        self.line_vars["amount"].set("0");self.line_vars["currency"].set("SYN-A");self.line_vars["fault"].set("Normal")
        for i,(k,label,opts) in enumerate([("amount","Importe",None),("currency","Moneda",m.CURRENCIES),("fault","Alteración",m.FAULTS)],7):
            ttk.Label(self.frame,text=label).grid(row=i,column=0,sticky="w",pady=1)
            w=ttk.Combobox(self.frame,textvariable=self.line_vars[k],values=opts,state="readonly",width=17) if opts else ttk.Entry(self.frame,textvariable=self.line_vars[k],width=17)
            w.grid(row=i,column=1,sticky="ew",pady=1)
        buttons=ttk.Frame(self.frame);buttons.grid(row=10,column=0,columnspan=2,sticky="ew",pady=(4,0))
        self.add_button=ttk.Button(buttons,text="Añadir",command=self.add);self.add_button.pack(side="left",expand=True,fill="x")
        self.update_button=ttk.Button(buttons,text="Actualizar",command=self.update);self.update_button.pack(side="left",expand=True,fill="x",padx=3)
        self.remove_button=ttk.Button(buttons,text="Quitar",command=self.remove);self.remove_button.pack(side="left",expand=True,fill="x")
        ttk.Label(self.frame,text="Aplica cambios con Añadir o Actualizar.",style="Muted.TLabel",wraplength=280).grid(row=11,column=0,columnspan=2,sticky="w",pady=(4,0))
    def notify(self):
        if not self.loading:self.changed()
    def get(self):return {**{k:v.get() for k,v in self.vars.items()},"lines":copy.deepcopy(self.lines)}
    def load(self,d):
        self.loading=True
        try:
            for k,v in self.vars.items():v.set(d[k])
            self.lines=copy.deepcopy(d["lines"]);self.refresh()
        finally:self.loading=False
    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i,l in enumerate(self.lines):self.tree.insert("","end",iid=str(i),values=(l["amount"],l["currency"],l["fault"]))
    def select(self,*_):
        if self.tree.selection():
            l=self.lines[int(self.tree.selection()[0])]
            for k,v in self.line_vars.items():v.set(l[k])
    def line(self):
        l={k:v.get() for k,v in self.line_vars.items()};m.valid_amount(l["amount"])
        if l["currency"] not in m.CURRENCIES or l["fault"] not in m.FAULTS:raise ValueError("Línea inválida.")
        return l
    def add(self):
        try:
            if len(self.lines)>=32:raise ValueError("Máximo 32 líneas.")
            self.lines.append(self.line());self.refresh();self.notify()
        except ValueError as e:messagebox.showerror("Línea",str(e),parent=self.frame)
    def update(self):
        if not self.tree.selection():return
        try:
            i=int(self.tree.selection()[0]);self.lines[i]=self.line();self.refresh();self.tree.selection_set(str(i));self.notify()
        except ValueError as e:messagebox.showerror("Línea",str(e),parent=self.frame)
    def remove(self):
        if self.tree.selection():self.lines.pop(int(self.tree.selection()[0]));self.refresh();self.notify()
class Lab:
    def __init__(self,root):
        self.root=root;root.title("ContaMate | Laboratorio técnico unificado");root.geometry("1280x800");root.minsize(1050,740);root.configure(bg="#edf1f6")
        self.loading=True;self.result=None;self.manifest=None;self.catalog=m.rules()
        self.profile=tk.StringVar(value=list(m.PROFILES)[2]);self.mode=tk.StringVar(value=m.MODES[0]);self.mapping=tk.StringVar(value=m.MAPPINGS[0]);self.sum=tk.BooleanVar(value=True)
        self.preset=tk.StringVar(value=PRESETS[0]);self.filter=tk.StringVar(value="Todos");self.status=tk.StringVar(value="Sin evaluar");self.coverage=tk.StringVar(value="—");self.counts=tk.StringVar(value="—");self.info=tk.StringVar(value="")
        style=ttk.Style(root);style.theme_use("clam");style.configure(".",font=("Segoe UI",10));style.configure("TButton",padding=(5,3));style.configure("TFrame",background="#ffffff");style.configure("TLabel",background="#ffffff",foreground="#24364a");style.configure("Section.TLabel",font=("Segoe UI",11,"bold"));style.configure("Muted.TLabel",foreground="#526478");style.configure("Primary.TButton",background="#145dbf",foreground="white",font=("Segoe UI",10,"bold"),padding=(10,7));style.configure("Treeview",rowheight=27,font=("Segoe UI",10));style.configure("Treeview.Heading",font=("Segoe UI",9,"bold"))
        self.build()
        for v in (self.profile,self.mode,self.mapping,self.sum):v.trace_add("write",lambda *_:self.changed())
        self.loading=False;self.load(preset(PRESETS[0]));self.evaluate()
    def build(self):
        top=tk.Frame(self.root,bg="#152a43",padx=16,pady=10);top.pack(fill="x")
        tk.Label(top,text="ContaMate  /  Laboratorio de reglas",bg="#152a43",fg="white",font=("Segoe UI",17,"bold")).pack(side="left")
        tk.Label(top,text="LAB "+m.VERSION+"  ·  LOCAL",bg="#152a43",fg="#dae7f5").pack(side="right")
        tk.Label(self.root,text="DATOS SINTÉTICOS · Resultados experimentales. No certifica UBL, contabilidad ni SUNAT.",anchor="w",bg="#fff2d8",fg="#67470a",padx=16,pady=7).pack(fill="x")
        body=ttk.Frame(self.root,padding=10);body.pack(fill="both",expand=True);body.columnconfigure(1,weight=1);body.rowconfigure(0,weight=1)
        left=ttk.Frame(body,padding=(0,0,10,0),width=335);left.grid(row=0,column=0,sticky="ns");left.columnconfigure(1,weight=1);left.rowconfigure(5,weight=1)
        for i,(title,var,choices) in enumerate([("Escenario",self.preset,PRESETS),("Perfil",self.profile,list(m.PROFILES)),("Modo",self.mode,m.MODES),("Relación",self.mapping,m.MAPPINGS)]):
            ttk.Label(left,text=title).grid(row=i,column=0,sticky="w",pady=1)
            w=ttk.Combobox(left,textvariable=var,values=choices,state="readonly",width=23);w.grid(row=i,column=1,sticky="ew",pady=1)
            if i==0:w.bind("<<ComboboxSelected>>",lambda _:self.load(preset(self.preset.get())))
        self.sum_box=ttk.Checkbutton(left,text="Activar suma local de líneas",variable=self.sum);self.sum_box.grid(row=4,column=0,columnspan=2,sticky="w",pady=3)
        self.docs=ttk.Notebook(left);self.docs.grid(row=5,column=0,columnspan=2,sticky="nsew",pady=(4,4))
        self.editors=[DocEditor(self.docs,self.changed) for _ in range(2)]
        for ed,name in zip(self.editors,("Documento A","Documento B")):self.docs.add(ed.frame,text=name)
        self.run_button=ttk.Button(left,text="Ejecutar verificación",style="Primary.TButton",command=self.evaluate);self.run_button.grid(row=6,column=0,columnspan=2,sticky="ew",pady=4)
        self.save_button=ttk.Button(left,text="Guardar caso",command=self.save);self.save_button.grid(row=7,column=0,sticky="ew",padx=(0,3))
        self.open_button=ttk.Button(left,text="Abrir caso",command=self.open);self.open_button.grid(row=7,column=1,sticky="ew")
        right=ttk.Frame(body);right.grid(row=0,column=1,sticky="nsew");right.columnconfigure(0,weight=1);right.rowconfigure(3,weight=3);right.rowconfigure(4,weight=2)
        metrics=ttk.Frame(right);metrics.grid(row=0,column=0,sticky="ew",pady=(0,7))
        for i,(label,var) in enumerate([("Resultado",self.status),("Cobertura",self.coverage),("Hallazgos por estado",self.counts)]):
            metrics.columnconfigure(i,weight=1)
            cell=tk.Frame(metrics,bg="#eef3f9",padx=9,pady=6);cell.grid(row=0,column=i,sticky="nsew",padx=(0,4))
            tk.Label(cell,text=label,anchor="w",bg="#eef3f9",fg="#526478").pack(fill="x")
            lbl=tk.Label(cell,textvariable=var,anchor="w",bg="#eef3f9",fg="#18283c",font=("Segoe UI",13,"bold"),wraplength=240,justify="left");lbl.pack(fill="x")
            if i==0:self.status_label=lbl
        ttk.Label(right,textvariable=self.info,style="Muted.TLabel",wraplength=700).grid(row=1,column=0,sticky="ew",pady=(0,4))
        tools=ttk.Frame(right);tools.grid(row=2,column=0,sticky="ew")
        ttk.Label(tools,text="Hallazgos",style="Section.TLabel").pack(side="left")
        w=ttk.Combobox(tools,textvariable=self.filter,values=("Todos","Incidencias","PASS","FAIL","UNKNOWN","UNSUPPORTED","REQUIRES_REVIEW","NOT_APPLICABLE"),state="readonly",width=20);w.pack(side="right");w.bind("<<ComboboxSelected>>",lambda _:self.render())
        self.tree=self.table(right,3,("subject","rule","verdict","reason"),("Sujeto","Regla","Estado","Motivo"),(130,220,125,170))
        for v,c in [("PASS","#14663e"),("FAIL","#ad2525"),("UNKNOWN","#805719"),("UNSUPPORTED","#805719"),("REQUIRES_REVIEW","#805719"),("NOT_APPLICABLE","#526478")]:self.tree.tag_configure(v,foreground=c)
        self.tree.bind("<<TreeviewSelect>>",self.detail_selected)
        self.tabs=ttk.Notebook(right);self.tabs.grid(row=4,column=0,sticky="nsew",pady=(7,0))
        self.detail=self.text_tab("Evidencia");self.xml=self.text_tab("XML sintético");self.raw=self.text_tab("Informe JSON");self.knowledge=self.text_tab("Catálogo (26)")
        self.text(self.knowledge,"\n\n".join(f"{k} · {v['title']}\n"+json.dumps(v,ensure_ascii=False,indent=2) for k,v in self.catalog.items()))
    def table(self,parent,row,cols,titles,widths):
        f=ttk.Frame(parent);f.grid(row=row,column=0,sticky="nsew");f.columnconfigure(0,weight=1);f.rowconfigure(0,weight=1)
        tree=ttk.Treeview(f,columns=cols,show="headings",height=8,selectmode="browse")
        for k,t,w in zip(cols,titles,widths):tree.heading(k,text=t);tree.column(k,width=w,minwidth=60)
        tree.grid(row=0,column=0,sticky="nsew");y=ttk.Scrollbar(f,command=tree.yview);y.grid(row=0,column=1,sticky="ns");x=ttk.Scrollbar(f,orient="horizontal",command=tree.xview);x.grid(row=1,column=0,sticky="ew");tree.configure(yscrollcommand=y.set,xscrollcommand=x.set);return tree
    def text_tab(self,name):
        f=ttk.Frame(self.tabs);self.tabs.add(f,text=name);f.columnconfigure(0,weight=1);f.rowconfigure(0,weight=1)
        t=tk.Text(f,wrap="word",font=("Consolas",10),height=6,padx=8,pady=6,state="disabled",bg="#f8fafc");t.grid(row=0,column=0,sticky="nsew")
        s=ttk.Scrollbar(f,command=t.yview);s.grid(row=0,column=1,sticky="ns");t.configure(yscrollcommand=s.set);return t
    @staticmethod
    def text(t,s):t.configure(state="normal");t.delete("1.0","end");t.insert("1.0",s);t.configure(state="disabled")
    def values(self):return {"profile":m.PROFILES[self.profile.get()],"mode":self.mode.get(),"mapping":self.mapping.get(),"sum_lines":self.sum.get(),"documents":[ed.get() for ed in self.editors]}
    def load(self,p):
        self.loading=True
        try:
            self.profile.set(next(k for k,v in m.PROFILES.items() if v==p["profile"]));self.mode.set(p["mode"]);self.mapping.set(p["mapping"]);self.sum.set(p["sum_lines"])
            for ed,d in zip(self.editors,p["documents"]):ed.load(d)
        finally:self.loading=False
        self.changed()
    def changed(self):
        if self.loading:return
        single=self.mode.get()==m.MODES[0]
        if single:self.docs.select(0)
        self.docs.tab(1,state="disabled" if single else "normal")
        self.sum_box.configure(state="normal" if m.PROFILES[self.profile.get()]=="nested" else "disabled")
        self.result=None;self.manifest=None;self.status.set("Sin evaluar");self.status_label.configure(fg="#18283c");self.coverage.set("—");self.counts.set("—");self.info.set("Caso modificado. Ejecuta para actualizar los resultados.")
        self.tree.delete(*self.tree.get_children());self.text(self.detail,"Sin hallazgo vigente.");self.text(self.xml,"Sin XML vigente.");self.text(self.raw,"Sin informe vigente.");self.save_button.configure(state="disabled")
    def evaluate(self):
        self.changed()
        try:self.manifest,self.result=m.evaluate(self.values())
        except (ValueError,TypeError,OSError) as e:self.info.set(str(e));return
        r=self.result;a=r["aggregate"];self.status.set(a["status"]);self.status_label.configure(fg={"PASS":"#14663e","FAIL":"#ad2525"}.get(a["status"],"#805719"))
        self.coverage.set(str(a["findings"])+"/"+str(a["expected"])+("+" if a.get("expected_is_lower_bound") else "")+(" · completa" if a["coverage_complete"] else " · parcial"))
        from collections import Counter
        c=Counter(v["verdict"] for v in r["findings"]);self.counts.set(f"{c['PASS']} PASS · {c['FAIL']} FAIL · {len(r['findings'])-c['PASS']-c['FAIL']} otros")
        self.info.set(" · ".join(f"{k}: {v['status']}" for k,v in r["admissions"].items())+"  |  "+r.get("profile","Básico")+"  |  Cobertura de reglas seleccionadas")
        self.text(self.xml,"\n\n".join(d["id"]+" · SHA-256 "+d["sha256"]+"\n"+d["xml"] for d in self.manifest["documents"]))
        self.text(self.raw,json.dumps(r,ensure_ascii=False,indent=2));self.render();self.save_button.configure(state="normal")
    def render(self):
        self.tree.delete(*self.tree.get_children());self.text(self.detail,"Selecciona un hallazgo.")
        if self.result is None:return
        for i,f in enumerate(self.result["findings"]):
            v=f["verdict"];flt=self.filter.get()
            if flt!="Todos" and (v in ("PASS","NOT_APPLICABLE") if flt=="Incidencias" else v!=flt):continue
            subject=f["subject"]
            if subject.startswith("["):
                d,route,loc=json.loads(subject);subject=d+" · "+(loc.split("/")[-1].split("}")[-1] if loc else route.split("/")[-1].split(":")[-1]+" (?)")
            self.tree.insert("","end",iid=str(i),values=(subject,self.catalog[f["rule"]]["title"],v,f["reason"]),tags=(v,))
        ids=self.tree.get_children()
        if ids:
            first=next((i for i in ids if self.result["findings"][int(i)]["verdict"]=="FAIL"),ids[0]);self.tree.selection_set(first);self.tree.see(first);self.detail_selected()
    def detail_selected(self,*_):
        if self.result is None or not self.tree.selection():return
        f=self.result["findings"][int(self.tree.selection()[0])];r=self.catalog[f["rule"]]
        lines=[r["title"]+" · "+f["rule"],f["verdict"]+" · "+f["reason"],"Sujeto: "+f["subject"],"Autoridad: "+r["authority"]]
        if "difference" in f:lines.append("Diferencia exacta: "+display_difference(f["difference"]))
        if "line_sum" in f:lines.append("Suma: "+display_difference(f["line_sum"])+" · Declarado: "+display_difference(f["header_total"]))
        lines.extend(["","Referencia de regla (no certificada)",json.dumps(r,ensure_ascii=False,indent=2),"","Evidencia y resultado original",json.dumps(f,ensure_ascii=False,indent=2)])
        self.text(self.detail,"\n".join(lines))
    def save(self):
        if self.result is None:return
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension=".json",filetypes=[("Caso JSON","*.json")],initialfile="contamate-lab-case.json")
        if not path:return
        try:
            data=json.dumps(m.make_bundle(self.values(),self.manifest,self.result),ensure_ascii=False,indent=2).encode("utf8")
            if len(data)>m.MAX_BUNDLE:raise ValueError("Paquete excede el límite.")
            Path(path).write_bytes(data);self.info.set("Caso reproducible guardado · hash no es firma.")
        except (ValueError,OSError,TypeError) as e:messagebox.showerror("Guardar",str(e),parent=self.root)
    def open(self):
        path=filedialog.askopenfilename(parent=self.root,filetypes=[("Caso JSON","*.json")])
        if not path:return
        try:p,_,_=m.read_bundle(path)
        except (ValueError,OSError,TypeError,RecursionError) as e:messagebox.showerror("Caso rechazado",str(e),parent=self.root);return
        self.load(p);self.evaluate();self.info.set("Caso reproducido con el mismo resultado.")
def main():
    root=tk.Tk();Lab(root);root.mainloop()
if __name__=="__main__":main()
