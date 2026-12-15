// Research-only supplemental probe, not product evaluator.
import fs from "node:fs";
function supplemental(policy){
 const cases=[];const ck=(family,id,expected,actual)=>cases.push({family,id,expected,actual,match:JSON.stringify(expected)===JSON.stringify(actual)});
 const token=s=>typeof s==="string"&&s.length>0&&!/[\p{Cc}\p{Cf}\p{Cs}]/u.test(s)&&!/^\p{White_Space}|\p{White_Space}$/u.test(s);
 for(const [id,value,expected] of [["NBSP edge","\u00a0X",false],["ideographic space edge","X\u3000",false],["zero-width space","X\u200bY",false],["BOM/format","\ufeffX",false],["lone surrogate","\ud800",false],["interior literal space","X Y",true],["composed","Café",true],["decomposed","Cafe\u0301",true]])ck("REG-KEY-001",id,expected,token(value));
 ck("REG-KEY-001","no Unicode normalization",false,"Café"==="Cafe\u0301");
 const pre=x=>x.invalid?"FAIL":x.conflict?"REQUIRES_REVIEW":x.incompatible?"UNSUPPORTED":x.missing?"UNKNOWN":"ELIGIBLE_NOT_PASS";
 for(const [id,x,expected] of [["invalid overrides other states",{invalid:true,conflict:true,incompatible:true,missing:true},"FAIL"],["conflict plus incompatibility",{conflict:true,incompatible:true},"REQUIRES_REVIEW"],["conflict plus missing",{conflict:true,missing:true},"REQUIRES_REVIEW"],["incompatibility plus missing",{incompatible:true,missing:true},"UNSUPPORTED"],["missing only",{missing:true},"UNKNOWN"],["no blocker",{},"ELIGIBLE_NOT_PASS"]])ck("REG-MONEY-001",id,expected,pre(x));
 const key=x=>JSON.stringify([x.assertion,x.revision,x.subject,x.context]);
 const good=x=>x&&token(x.assertion)&&Number.isInteger(x.revision)&&x.revision>=0&&token(x.subject)&&token(x.context);
 const valid=x=>good(x)&&(x.app==="APPLIES"?["PASS","FAIL","UNKNOWN","UNSUPPORTED","REQUIRES_REVIEW"].includes(x.verdict):x.app==="DOES_NOT_APPLY"?x.verdict==="NOT_APPLICABLE":x.app==="UNDETERMINED"&&x.verdict==="UNKNOWN");
 const aggregate=(expected,findings)=>{
  const config=Array.isArray(expected)&&expected.length>0&&expected.every(good)&&new Set(expected.map(key)).size===expected.length;
  const ids=new Set(config?expected.map(key):[]),allowed=Array.isArray(findings)?findings:[];
  const coverage=config&&Array.isArray(findings)&&allowed.every(x=>valid(x)&&ids.has(key(x)))&&expected.every(x=>allowed.filter(y=>good(y)&&key(y)===key(x)).length===1);
  const relevant=config?allowed.filter(x=>valid(x)&&ids.has(key(x))):[];
  const status=relevant.some(x=>x.app==="APPLIES"&&x.verdict==="FAIL")?"FAIL":!coverage||relevant.some(x=>x.app==="UNDETERMINED"||["UNKNOWN","UNSUPPORTED","REQUIRES_REVIEW"].includes(x.verdict))?"INCOMPLETE":relevant.some(x=>x.app==="APPLIES")?"PASS":"NO_APPLICABLE_CHECKS";
  return {status,coverage_complete:coverage,findings_retained:allowed.length};
 };
 const a={assertion:"a",revision:2,subject:"s",context:"c"},b={...a,assertion:"b"};
 const pass={...a,app:"APPLIES",verdict:"PASS"},na={...a,app:"DOES_NOT_APPLY",verdict:"NOT_APPLICABLE"},fail={...pass,verdict:"FAIL"};
 const exp=(status,coverage_complete,findings_retained)=>({status,coverage_complete,findings_retained});
 for(const [id,e,fs,x] of [
 ["empty configuration",[],[],exp("INCOMPLETE",false,0)],["missing configuration",null,[],exp("INCOMPLETE",false,0)],
 ["duplicate configured tuple",[a,a],[pass],exp("INCOMPLETE",false,1)],["wrong configured revision",[a],[{...pass,revision:1}],exp("INCOMPLETE",false,1)],
 ["wrong subject",[a],[{...pass,subject:"other"}],exp("INCOMPLETE",false,1)],["wrong context",[a],[{...pass,context:"other"}],exp("INCOMPLETE",false,1)],
 ["unexpected result",[a],[pass,{...pass,assertion:"b"}],exp("INCOMPLETE",false,2)],
 ["duplicate cannot cover missing",[a,b],[pass,pass],exp("INCOMPLETE",false,2)],
 ["fail plus missing",[a,b],[fail],exp("FAIL",false,1)],["fail plus abstention",[a,b],[fail,{...b,app:"UNDETERMINED",verdict:"UNKNOWN"}],exp("FAIL",true,2)],
 ["unexpected fail retained but not configured failure",[a],[pass,{...fail,assertion:"b"}],exp("INCOMPLETE",false,2)],
 ["complete no applicable checks",[a],[na],exp("NO_APPLICABLE_CHECKS",true,1)],["complete pass",[a],[pass],exp("PASS",true,1)],
 ["complete unknown",[a],[{...pass,verdict:"UNKNOWN"}],exp("INCOMPLETE",true,1)],
 ["malformed applicable result",[a],[{...pass,verdict:"NOT_APPLICABLE"}],exp("INCOMPLETE",false,1)]
 ])ck("REG-GRAPH-001",id,x,aggregate(e,fs));
 const occ=x=>JSON.stringify([x.tenant,x.hash,x.schemeVersion,x.locator]);
 const context=x=>JSON.stringify([x.tenant,x.period,x.datasetPair,x.contract]);
 const x={tenant:"A",hash:"synthetic-hash",schemeVersion:"1",locator:"/invoice[1]",period:"2026-01",datasetPair:"P1",contract:"1.2"};
 ck("REG-IDENTITY-001","locator version not silently merged",false,occ(x)===occ({...x,schemeVersion:"2"}));
 ck("REG-IDENTITY-001","different dataset pair separate context",false,context(x)===context({...x,datasetPair:"P2"}));
 ck("REG-IDENTITY-001","different period separate context",false,context(x)===context({...x,period:"2026-02"}));
 ck("REG-IDENTITY-001","different contract separate context",false,context(x)===context({...x,contract:"1.1"}));
 return {status:cases.every(c=>c.match)?"SUPPLEMENTAL_REFERENCE_MODEL_PASS":"SUPPLEMENTAL_REFERENCE_MODEL_FAIL",policy:policy.id,total:cases.length,matched:cases.filter(c=>c.match).length,cases,limitations:"Coordinator research model only; no product or independently frozen gold, no legal proof."};
}
const policy=JSON.parse(fs.readFileSync(new URL("../../design/LOCAL_CONTRACT_V1_2.json",import.meta.url),"utf8"));
const result=supplemental(policy);console.log(JSON.stringify(result,null,2));if(result.total!==result.matched)process.exitCode=1;
