'use strict';

// The approved host owns dispatch. This module only reads the page and verifies observations.
const fs = require('node:fs');
const path = require('node:path');
const {randomUUID, createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const {withFieldReadback, factsFromReadback} = require('./field_readback.cjs');

const digest = bytes => createHash('sha256').update(bytes).digest('hex');

function verify(request, python) {
  const entry = path.join(__dirname,'ui_test_suite.py');
  return JSON.parse(execFileSync(python,['-B','-X','utf8',entry,'case-verify','-'], {
    input: JSON.stringify(request), encoding:'utf8', windowsHide:true, timeout:60000
  }));
}

function bindCaseStep({project, planFile, caseId, stepId, branchId, strategy, fields,
                       observeStep, python='python', objectId, runId, attemptId, values={}}) {
  const root = fs.realpathSync(project);
  const file = fs.realpathSync(path.resolve(root,planFile));
  const relative = path.relative(root,file);
  if (path.isAbsolute(planFile) || path.isAbsolute(relative) || relative.split(path.sep).includes('..'))
    throw Error('E_CASE_PLAN_PATH');
  const raw = fs.readFileSync(file);
  const configured = process.env.UI_TEST_CASE_ADAPTER;
  if (!configured || fs.realpathSync(configured) !== fs.realpathSync(path.join(__dirname,'..')))
    throw Error('E_CASE_ADAPTER_REQUIRED');
  const prepared = JSON.parse(raw);
  const plan = prepared.plan ?? prepared;
  if (plan.schema_version !== 'case-plan.v1' || plan.gaps?.length !== 0 ||
      strategy !== plan.strategy || !branchId || !plan.selection.includes(caseId))
    throw Error('E_CASE_PLAN_IDENTITY');
  function checkSources() {
    if (!raw.equals(fs.readFileSync(file))) throw Error('E_CASE_PLAN_CHANGED');
    for (const key of ['markdown','agent']) {
      if (digest(fs.readFileSync(plan.originals[key])) !== plan.sources[key])
        throw Error('E_CASE_SOURCE_CHANGED');
    }
  }
  checkSources();
  const selected = plan.cases.find(c=>c.id===caseId)?.steps.filter(s=>s.id===stepId);
  if (selected?.length !== 1 || !Array.isArray(fields) || fields.length !== selected[0].checks.length)
    throw Error('E_CASE_CHECKS');
  if (![runId,attemptId].every(x=>typeof x === 'string' && x.trim())) throw Error('E_CASE_ATTEMPT');
  const selection = {case_id:caseId,step_id:stepId};
  const inputs = structuredClone(values);
  const {checks,values:used} = verify({plan,prepare_step:selection,values:inputs},python);
  const targets = checks.map(check => {
    const matches = fields.filter(f=>f.id===check.id);
    if (matches.length !== 1) throw Error('E_CASE_CHECKS');
    return {...matches[0], ...check};
  });
  const binding = {case_id:caseId, branch_id:branchId, plan_file:planFile};
  if (Object.keys(used).length) binding.values = used;
  if (objectId != null) binding.object_id = objectId;
  const metadata = {result_checks:structuredClone(checks),case_plan_sha256:plan.plan_sha256,case_binding:binding};
  const observe = withFieldReadback(observeStep, strategy, ()=>targets);
  async function readback(page, spec, action, options) {
    checkSources();
    const result = await observe(page,spec,action,options);
    const identity = {...selection,run_id:runId,attempt_id:attemptId,case_plan_sha256:plan.plan_sha256};
    const rawFacts = factsFromReadback(result).map(f=>({...f,...identity}));
    const bytes = Buffer.from(JSON.stringify(rawFacts));
    const name = 'case-facts-' + randomUUID() + '.json';
    fs.writeFileSync(path.join(root,name),bytes,{flag:'wx'});
    const sha256 = digest(bytes);
    const facts = rawFacts.map((fact,i)=>({...fact, evidence:fact.evidence &&
      {file:name,sha256,pointer:'/'+i+'/value'}}));
    const rows = verify({plan,rows:[{...selection,facts}],values:inputs},python);
    const verified = rows.find(row=>row.case_id===caseId && row.step_id===stepId);
    if (!verified || verified.strategy !== strategy || verified.version !== plan.version)
      throw Error('E_CASE_READBACK_IDENTITY');
    if (verified.status !== 'passed' && result.status === 'passed')
      result.status = verified.status === 'mismatch' ? 'failed' : 'blocked';
    return {...result, results:verified.results, field_facts:facts};
  }
  return {metadata, readback};
}

module.exports = {bindCaseStep};
