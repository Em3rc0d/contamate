// Isolated research probe. No ContaMate runtime dependencies.
function finiteProbe(){
 const groups={};const check=(g,b)=>{const x=groups[g]??={checked:0,matched:0};x.checked++;x.matched+=Number(b)};
 const values=[];for(let c=-10;c<=10;c++)for(let s=0;s<=3;s++)values.push({c:BigInt(c),s});
 const pow=n=>10n**BigInt(n);
 for(const a of values)for(const b of values){const k=Math.max(a.s,b.s),D=a.c*pow(k-a.s)-b.c*pow(k-b.s);
 const cross=a.c*pow(b.s)-b.c*pow(a.s);
 check("MATH-001_scaled_equality",(D===0n)===(cross===0n));
 check("MATH-002_difference_sign",(D>0n)===(cross>0n)&&(D<0n)===(cross<0n));
 const kr=Math.max(a.s,b.s)+1;const expanded=a.c*pow(kr-a.s)-b.c*pow(kr-b.s);check("MATH-003_scale_invariance",expanded===D*10n);
 }
 const states=["PRESENT","ABSENT","AMBIGUOUS","INVALID","UNSUPPORTED"];
 const elig=(a,b)=>!["INVALID","AMBIGUOUS","UNSUPPORTED","ABSENT"].some(x=>a===x||b===x);
 for(const a of states)for(const b of states)check("MATH-004_presence_guard",elig(a,b)===(a==="PRESENT"&&b==="PRESENT"));
 // One result per configured subject unless missing. These are finite abstract outcome vectors, not parser/runtime tests.
 const choices=["MISSING","PASS","FAIL","UNKNOWN","UNSUPPORTED","REQUIRES_REVIEW","NOT_APPLICABLE","UNDETERMINED"];
 function walk(n,arr=[]){if(arr.length<n){for(const x of choices)walk(n,[...arr,x]);return}
 const complete=!arr.includes("MISSING"),fail=arr.includes("FAIL"),unresolved=arr.some(x=>["UNKNOWN","UNSUPPORTED","REQUIRES_REVIEW","UNDETERMINED"].includes(x));
 const result=fail?"FAIL":!complete||unresolved?"INCOMPLETE":arr.every(x=>x==="NOT_APPLICABLE")?"NO_APPLICABLE_CHECKS":"PASS";
 const expectedPass=arr.every(x=>["PASS","NOT_APPLICABLE"].includes(x))&&arr.includes("PASS");
 check("MATH-005_nonvacuous_pass",(result==="PASS")===expectedPass);
 check("MATH-006_failure_preservation",(result==="FAIL")===fail);
 }
 for(let n=1;n<=3;n++)walk(n);
 // Empty configuration is a separate policy case, not part of the nonempty vectors.
 const emptyResult="INCOMPLETE";check("MATH-005_nonvacuous_pass",emptyResult!=="PASS");
 const totals=Object.values(groups).reduce((a,x)=>({checked:a.checked+x.checked,matched:a.matched+x.matched}),{checked:0,matched:0});
 return {status:totals.checked===totals.matched?"FINITE_RESEARCH_PROBES_PASS":"FAIL",arithmetic_representations:values.length,ordered_arithmetic_pairs:values.length**2,abstract_outcome_vectors:8+64+512,groups,totals,limitations:["Coordinator-authored finite checks, not universal machine-checked proofs or independent gold labels.","Equality/sign compare two algebraic expressions; no parser, fiscal interpretation, actual records or runtime behavior.","Aggregate vectors assume unique configured IDs except missing; stale/duplicate/versioned coverage is a separate proof obligation.","Small finite domains deliberately chosen for discovery, not coverage of accounting inputs."]};
}
const result=finiteProbe();console.log(JSON.stringify(result,null,2));if(result.status!=="FINITE_RESEARCH_PROBES_PASS")process.exitCode=1;
