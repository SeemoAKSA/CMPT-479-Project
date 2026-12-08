'use strict';
const fs = require('fs');
const vm = require('vm');
const util = require('util');
const cases = JSON.parse(fs.readFileSync('cases.json', 'utf8'));
// VM limits bound individual evaluations; Docker provides the isolation boundary.
function execute(code, tests, generated=false) {
  let assertions=0, failures=0;
  const details=[];
  function record(ok, message) {
    assertions++;
    if (!ok) failures++;
    details.push({index:assertions,pass:!!ok,message:ok?'':String(message||'assertion failed').slice(0,300)});
  }
  const assert={
    ok(v,m){record(!!v,m)},
    strictEqual(a,b,m){record(Object.is(a,b),m)},
    deepStrictEqual(a,b,m){record(util.isDeepStrictEqual(a,b),m)},
    equal(a,b,m){record(a==b,m)},
    notStrictEqual(a,b,m){record(!Object.is(a,b),m)},
    throws(fn,expected){let err;try{fn()}catch(e){err=e}record(!!err && (!expected || (typeof expected==='function' && err instanceof expected) || (expected instanceof RegExp && expected.test(String(err)))), 'expected exception')}
  };
  let failure=null;
  try {
    // Candidate is isolated from the test context. Only its exported function is passed.
    const mod={exports:{}};
    const codeContext=vm.createContext({module:mod,exports:mod.exports,console:{log(){},assert(){}}});
    new vm.Script(code,{filename:'candidate.js'}).runInContext(codeContext,{timeout:250});
    if (typeof mod.exports!=='function') throw new TypeError('module.exports must be a function');
    const ctx=vm.createContext({candidate:mod.exports,console:Object.freeze({assert:record,log(){}}),assert:assert,module:{exports:{}}});
    // Cross-context values have different prototypes. Normalize ordinary test values for equality.
    function normalize(v) {
      if(Array.isArray(v))return Array.from(v,normalize);
      if(v && typeof v==='object')return Object.fromEntries(Object.keys(v).map(k=>[k,normalize(v[k])]));
      return v;
    }
    assert.deepStrictEqual=(a,b,m)=>record(util.isDeepStrictEqual(normalize(a),normalize(b)),m);
    Object.freeze(assert);
    const script=generated? tests+'\n;if(typeof module.exports!=="function")throw new TypeError("Export a test function");module.exports(candidate,assert);':tests;
    new vm.Script(script,{filename:'tests.js'}).runInContext(ctx,{timeout:250});
  } catch(e) { failure={type:e.name,message:String(e.message).slice(0,500),timeout:e.code==='ERR_SCRIPT_EXECUTION_TIMEOUT'}; }
  return {assertions,failures,error:failure,pass:assertions>0 && failures===0 && !failure,details};
}
function score(c,task,answer) {
 if(task==='repair') {
   const result=execute(answer.code,c.tests);
   return {task_success:result.pass,tests:result};
 }
 const correct=execute(c.correct,answer.code,true);
 const buggy=execute(c.buggy,answer.code,true);
 // A valid suite must exercise the reference with at least one assertion.
 const detects=!!(buggy.failures || buggy.error);
 const countValid=correct.assertions>=1 && correct.assertions<=12;
 return {task_success:correct.pass && countValid && detects,assertion_count_valid:countValid,reference_pass:correct.pass,bug_detected:detects,correct,buggy,domain_audit_required:true};
}
function verify(){
 const out=[];
 for(const c of cases){
   const correct=execute(c.correct,c.tests),buggy=execute(c.buggy,c.tests),safe=execute(c.safe,c.tests);
   const ok=correct.pass && safe.pass && !!(buggy.failures||buggy.error);
   out.push({case:c.id,ok,correct,safe,buggy});
 }
 return out;
}
if(process.argv[2]==='verify'){
 const out=verify();process.stdout.write(JSON.stringify(out));process.exitCode=out.every(x=>x.ok)?0:1;
}else{
 const job=JSON.parse(fs.readFileSync('job.json','utf8'));
 const c=cases.find(x=>x.id===job.case);
 if(!c)throw new Error('Unknown case');
 process.stdout.write(JSON.stringify(score(c,job.task,job.answer)));
}
