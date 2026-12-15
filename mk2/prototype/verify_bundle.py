import copy,json,tempfile,tkinter as tk,sys
from pathlib import Path
from unittest.mock import patch
import demo_ui as ui
rows=[]
def test(name,ok):rows.append({"id":name,"matched":bool(ok)})
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/"case.json"
    def save(b):p.write_text(json.dumps(b,ensure_ascii=False),encoding="utf8")
    def rejected(name,b,reason,rehash=False):
        if rehash:b["sha256"]=ui.digest(b["payload"])
        save(b)
        try:ui.read_bundle(p)
        except (ValueError,TypeError,RecursionError) as e:test(name,reason in str(e))
        else:test(name,False)
    for name,v in ui.PRESETS.items():
        vals=dict(zip(ui.FIELDS,v));m,r=ui.run_case(vals);b=ui.make_bundle(vals,m,r);save(b)
        test(name,ui.read_bundle(p)==(vals,m,r))
    vals=dict(zip(ui.FIELDS,ui.PRESETS["Diferencia exacta"]));m,r=ui.run_case(vals);base=ui.make_bundle(vals,m,r)
    b=copy.deepcopy(base);b["payload"]["report"]["aggregate"]["status"]="PASS";rejected("tamper_digest",b,"SHA-256")
    b=copy.deepcopy(base);b["payload"]["report"]["aggregate"]["status"]="PASS";rejected("tamper_rehash_report",b,"nueva ejecución",True)
    b=copy.deepcopy(base);b["payload"]["manifest"]["documents"][0]["xml"]="<Invoice/>";rejected("foreign_xml_rehashed",b,"generador sintético",True)
    b=copy.deepcopy(base);b["payload"]["runtime"]["engine_version"]="9.0";rejected("wrong_version",b,"Versión",True)
    b=copy.deepcopy(base);b["payload"]["rule_references"]={};rejected("wrong_references",b,"Versión",True)
    b=copy.deepcopy(base);b["payload"]["parameters"]["amount_a"]="<x>";rejected("foreign_parameter",b,"numéricos",True)
    b=copy.deepcopy(base);b["payload"]["certification"]="CERTIFIED";rejected("false_certification",b,"alcance",True)
    for name,raw in [("oversize",b"x"*(ui.MAX_BUNDLE+1)),("duplicate",b'{"payload":{},"payload":{}}'),("nan",b'{"x":NaN}')]:
        p.write_bytes(raw)
        try:ui.read_bundle(p)
        except ValueError:test(name,True)
        else:test(name,False)
    root=tk.Tk()
    try:
        app=ui.Demo(root);root.update()
        save(base)
        app.vars["amount_a"].set("1")
        with patch.object(ui.filedialog,"askopenfilename",return_value=str(p)):app.import_button.invoke()
        root.update()
        test("gui_import",app.values()==vals and app.result==r and app.delta.get()=="0.001")
        old=copy.deepcopy(app.result);p.write_text("{}",encoding="utf8")
        with patch.object(ui.filedialog,"askopenfilename",return_value=str(p)),patch.object(ui.messagebox,"showerror") as err:app.import_button.invoke()
        test("gui_rejection_preserves_state",err.called and app.result==old)
        root.geometry("960x680");root.update()
        x=app.import_button.winfo_rootx()-root.winfo_rootx();y=app.import_button.winfo_rooty()-root.winfo_rooty()
        test("import_button_geometry",x>=0 and y>=0 and x+app.import_button.winfo_width()<=root.winfo_width() and y+app.import_button.winfo_height()<=root.winfo_height())
    finally:root.destroy()
out={"status":"PASS" if all(x["matched"] for x in rows) else "FAIL","total":len(rows),"matched":sum(x["matched"] for x in rows),"rows":rows,"limitations":"Same engine/runtime exact replay, synthetic generator only; hash detects inconsistency but is not a signature. No manual UX or security certification."}
Path("bundle-receipt.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(out,ensure_ascii=True));sys.exit(out["status"]!="PASS")
