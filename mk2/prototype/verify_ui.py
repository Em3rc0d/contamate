import json, tempfile, hashlib, sys, tkinter as tk
from pathlib import Path
from unittest.mock import patch
import demo_ui as ui
import engine

rows=[]
def test(name,condition):
    rows.append({"id":name,"matched":bool(condition)})
root=tk.Tk()
try:
    app=ui.Demo(root);root.update()
    expected={
        "Diferencia exacta":("FAIL","0.001",9),
        "Importes iguales":("PASS","0.000",9),
        "Moneda ausente":("INCOMPLETE","No calculada",9),
        "Monedas distintas":("INCOMPLETE","No calculada",9),
        "Total duplicado":("FAIL","No calculada",9),
        "Identificador ausente":("FAIL","No calculada",4),
        "Relación sin confirmar":("INCOMPLETE","No calculada",9),
        "Versión no soportada":("INCOMPLETE","No calculada",5),
    }
    for name,(status,delta,n) in expected.items():
        app.preset.set(name);app.load_preset();root.update()
        test(name+"_stale",app.result is None and app.status.get()=="Sin evaluar" and app.export_button.instate(["disabled"]))
        app.run_button.invoke();root.update()
        test(name+"_evaluate",(app.status.get(),app.delta.get(),len(app.tree.get_children()))==(status,delta,n))
        ref=engine.evaluate(app.manifest,trusted_tenant=ui.TENANT,trusted_context=ui.CONTEXT)
        test(name+"_direct_parity",ref==app.result)
    app.preset.set("Diferencia exacta");app.load_preset();app.run_button.invoke();root.update()
    test("selected_evidence","SHA-256:" in app.detail.get("1.0","end") and "Diferencia exacta: 0.001" in app.detail.get("1.0","end") and "Consolidated.decimal_equality" in app.detail.get("1.0","end"))
    app.tree.selection_set("0");app.select_finding();root.update()
    test("other_finding","PD-STRUCT-001" in app.detail.get("1.0","end") and "línea 120" in app.detail.get("1.0","end"))
    test("xml_hashes",all(d["sha256"]==hashlib.sha256(d["xml"].encode()).hexdigest() and d["sha256"] in app.xml.get("1.0","end") for d in app.manifest["documents"]))
    test("read_only_views",all(w.cget("state")=="disabled" for w in (app.xml,app.raw,app.detail)))
    with tempfile.TemporaryDirectory() as t:
        path=Path(t)/"export.json"
        with patch.object(ui.filedialog,"asksaveasfilename",return_value=str(path)):app.export_button.invoke()
        test("json_export",json.loads(path.read_text(encoding="utf8"))==app.result)
    app.vars["amount_a"].set("100.00");root.update()
    test("edit_invalidates",app.result is None and len(app.tree.get_children())==0 and app.export_button.instate(["disabled"]))
    app.run_button.invoke();root.update()
    test("edited_amount",app.status.get()=="PASS" and app.delta.get()=="0.00")
    app.vars["amount_a"].set("1e2");app.run_button.invoke();root.update()
    test("invalid_decimal",app.status.get()=="FAIL" and app.result["findings"][-1]["reason"]=="VALUE_INVALID")
    app.vars["amount_a"].set("<real>");app.run_button.invoke();root.update()
    test("reject_non_numeric",app.result is None and app.export_button.instate(["disabled"]))
    app.vars["amount_a"].set("1"*65);app.run_button.invoke();root.update()
    test("reject_oversize",app.result is None)
    app.preset.set("Identificador ausente");app.load_preset();app.run_button.invoke();root.update()
    test("single_document",len(app.manifest["documents"])==1 and app.manifest["pair"] is None)
    # Measure actual mapped geometry, not a screenshot or manual visual review.
    app.preset.set("Diferencia exacta");app.load_preset();app.run_button.invoke()
    for geometry in ("1180x750","960x680"):
        root.geometry(geometry);root.update()
        w,h=root.winfo_width(),root.winfo_height()
        boxes={}
        for name,widget in (("run",app.run_button),("export",app.export_button),("table",app.tree),("tabs",app.tabs)):
            x=widget.winfo_rootx()-root.winfo_rootx();y=widget.winfo_rooty()-root.winfo_rooty()
            boxes[name]=[x,y,widget.winfo_width(),widget.winfo_height()]
        test("layout_"+geometry,all(x>=0 and y>=0 and x+ww<=w and y+hh<=h and ww>0 and hh>0 for x,y,ww,hh in boxes.values()))
        print(json.dumps({"geometry":geometry,"actual":[w,h],"boxes":boxes}))
finally:root.destroy()
out={"status":"PASS" if all(r["matched"] for r in rows) else "FAIL","total":len(rows),"matched":sum(r["matched"] for r in rows),"rows":rows,"python":sys.version.split()[0],"tk":tk.TkVersion,"limits":"Actual Tk widgets on Windows; programmatic interactions and geometry checks, not manual user acceptance or screenshot review."}
Path("ui-receipt.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(out,ensure_ascii=True));sys.exit(out["status"]!="PASS")
