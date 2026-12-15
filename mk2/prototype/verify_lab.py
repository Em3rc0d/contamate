import copy,json,sys,tempfile,time,tkinter as tk
from pathlib import Path
from unittest.mock import patch
import engine,expansion,nested,lab_model as m,lab_ui as ui,demo_ui as legacy
rows=[]
def test(id,ok):rows.append({"id":id,"matched":bool(ok)})
def direct(p,man):
    kw={"trusted_tenant":m.TENANT,"trusted_context":m.CONTEXT}
    if p["profile"]=="base":return engine.evaluate(man,**kw)
    if p["profile"]=="expanded":return expansion.evaluate(man,**kw)
    return nested.evaluate(man,sum_lines=p["sum_lines"],**kw)
root=tk.Tk()
try:
    app=ui.Lab(root);root.update()
    test("catalog_26",len(app.catalog)==26)
    for name,want in zip(ui.PRESETS,["PASS","FAIL","FAIL","INCOMPLETE","FAIL","FAIL"]):
        app.load(ui.preset(name));root.update()
        test(name+"_stale",app.result is None and app.save_button.instate(["disabled"]))
        app.run_button.invoke();root.update()
        test(name+"_status",app.status.get()==want)
        test(name+"_parity",app.result==direct(app.values(),app.manifest))
        test(name+"_render",len(app.tree.get_children())==len(app.result["findings"]))
    for profile,count in [("base",4),("expanded",16),("nested",31)]:
        p=m.defaults();p["profile"]=profile;app.load(p);app.run_button.invoke();root.update()
        test(profile+"_profile",app.result["aggregate"]["expected"]==count and app.result==direct(p,app.manifest))
    app.sum.set(False);app.run_button.invoke();root.update()
    test("sum_opt_out",not any(f["rule"]=="E-LOCAL-SUM-001" for f in app.result["findings"]) and app.result["aggregate"]["expected"]==30)
    app.load(m.defaults());app.run_button.invoke();root.update()
    ed=app.editors[0]
    ed.line_vars["amount"].set("1");ed.add_button.invoke();root.update()
    test("add_invalidates",len(ed.lines)==3 and app.result is None and app.save_button.instate(["disabled"]))
    app.run_button.invoke();root.update();test("add_changes_sum",app.status.get()=="FAIL")
    ed.tree.selection_set("2");ed.select();ed.line_vars["amount"].set("0");ed.update_button.invoke();root.update()
    app.run_button.invoke();root.update();test("update_line",ed.lines[2]["amount"]=="0" and app.status.get()=="PASS")
    ed.tree.selection_set("2");ed.remove_button.invoke();root.update();test("remove_line",len(ed.lines)==2 and app.result is None)
    app.load(ui.preset(ui.PRESETS[1]));app.run_button.invoke();root.update()
    a=copy.deepcopy(app.result);app.filter.set("Incidencias");app.render();root.update()
    test("filter_not_recompute",app.result==a and len(app.tree.get_children())==1)
    test("sum_evidence","Diferencia exacta: 0.010" in app.detail.get("1.0","end") and "LOCAL_SYNTHETIC_ASSERTION_ONLY" in app.detail.get("1.0","end"))
    test("source_catalog","DOC-038" in app.knowledge.get("1.0","end"))
    test("xml_hashes",all(d["sha256"] in app.xml.get("1.0","end") for d in app.manifest["documents"]))
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"case.json"
        with patch.object(ui.filedialog,"asksaveasfilename",return_value=str(path)):app.save_button.invoke()
        p,man,r=m.read_bundle(path);test("save_replay",r==a and p==app.values())
        app.load(m.defaults())
        with patch.object(ui.filedialog,"askopenfilename",return_value=str(path)):app.open_button.invoke()
        test("open_restores",app.values()==p and app.result==a)
        b=json.loads(path.read_text(encoding="utf8"));b["payload"]["report"]["aggregate"]["status"]="PASS";b["sha256"]=m.digest(b["payload"]);path.write_text(json.dumps(b),encoding="utf8")
        try:m.read_bundle(path)
        except ValueError:test("rehash_tampered_report",True)
        else:test("rehash_tampered_report",False)
        v=dict(zip(legacy.FIELDS,legacy.PRESETS["Diferencia exacta"]));lm,lr=legacy.run_case(v);path.write_text(json.dumps(legacy.make_bundle(v,lm,lr)),encoding="utf8")
        test("legacy_still_replays",legacy.read_bundle(path)[2]==lr)
        try:m.read_bundle(path)
        except ValueError as ex:test("legacy_not_silently_migrated","Abrir-ContaMate.pyw" in str(ex))
        else:test("legacy_not_silently_migrated",False)
    app.load(ui.preset(ui.PRESETS[5]));app.run_button.invoke();root.update()
    test("pair_mode",len(app.manifest["documents"])==2 and app.docs.tab(1,"state")=="normal")
    app.load(m.defaults());app.run_button.invoke();root.update()
    for geom in ("1280x800","1050x740"):
        root.geometry(geom);root.update_idletasks();time.sleep(0.25);root.update();w,h=root.winfo_width(),root.winfo_height()
        boxes=[]
        for widget in (app.run_button,app.save_button,app.open_button,app.tree,app.tabs,app.editors[0].add_button,app.editors[0].remove_button):
            x=widget.winfo_rootx()-root.winfo_rootx();y=widget.winfo_rooty()-root.winfo_rooty();boxes.append((x,y,widget.winfo_width(),widget.winfo_height()))
        test("geometry_"+geom,(w,h)==tuple(map(int,geom.split("x"))) and all(x>=0 and y>=0 and x+ww<=w and y+hh<=h and ww>0 and hh>0 for x,y,ww,hh in boxes));print(geom,"actual",w,h,boxes)
finally:root.destroy()
out={"status":"PASS" if all(r["matched"] for r in rows) else "FAIL","checks":len(rows),"matched":sum(r["matched"] for r in rows),"rows":rows,"limitations":"Actual Tk widget tests on Windows, not manual visual/user acceptance. Same coordinator; no independent certification."}
Path("lab-receipt.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(out,ensure_ascii=True));sys.exit(out["status"]!="PASS")
