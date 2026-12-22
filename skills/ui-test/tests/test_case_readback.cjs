const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const {bindCaseStep} = require('../scripts/case_readback.cjs');
process.env.UI_TEST_CASE_ADAPTER = path.resolve(__dirname, '..');

test('wrong source or missing fields stop before dispatch', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'case-plan-'));
  t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
  const plan = {schema_version:'case-plan.v1',gaps:[],strategy:'explore',selection:['stock'],
    cases:[{id:'stock',steps:[{id:'inspect',checks:[{id:'amount',expected:3}]}]}], sources:{}, originals:{}};
  for (const key of ['markdown','agent']) {
    const file = path.join(root,key);
    fs.writeFileSync(file,key);
    plan.originals[key] = file;
    plan.sources[key] = crypto.createHash('sha256').update(key).digest('hex');
  }
  fs.writeFileSync(path.join(root,'plan.json'),JSON.stringify({plan}));
  const bind = ()=>bindCaseStep({project:root, planFile:'plan.json', caseId:'stock',stepId:'inspect',
    branchId:'inventory',strategy:'explore',fields:[],observeStep:()=>assert.fail('dispatched')});
  assert.throws(bind,/E_CASE/);
  fs.writeFileSync(plan.originals.agent,'changed');
  assert.throws(bind,/E_CASE/);
});

test('repeated accessible controls need an exact visible row and a matching control name',
     {skip:!process.env.EX02_PLAYWRIGHT}, async t => {
  const {withFieldReadback} = require('../scripts/field_readback.cjs');
  const {chromium} = require(process.env.EX02_PLAYWRIGHT);
  const browser = await chromium.launch();
  t.after(()=>browser.close());
  const page = await browser.newPage();
  const row = title=>'<li><input type=checkbox aria-label="Select"><label>'+title+'</label></li>';
  await page.setContent('<ul aria-label="Stock">'+row('red')+row('ruby')+'</ul>');
  const field = {id:'one',area:'Stock',areaSelector:'ul',selector:'li:first-child input',
    wait:'visible',target:'red',expected:false,controlLabel:'Select',read:'checked'};
  const observe = withFieldReadback(async()=>({status:'passed'}),'explore',()=>[field]);
  const read = async()=> (await observe(page,{})).field_facts[0];
  assert.equal((await read()).value,false);
  field.controlLabel='Other';
  assert.equal((await read()).value,undefined);
  field.controlLabel='Select';
  field.target='ruby';
  assert.equal((await read()).value,undefined);
  field.target='red';
  await page.setContent('<ul aria-label="Stock">'+row('red')+row('red')+'</ul>');
  assert.equal((await read()).value,undefined);
});


test('text selector is never a label', {skip:!process.env.EX02_PLAYWRIGHT}, async t => {
  const {withFieldReadback} = require('../scripts/field_readback.cjs');
  const browser = await require(process.env.EX02_PLAYWRIGHT).chromium.launch();
  t.after(()=>browser.close());
  const page = await browser.newPage();
  await page.setContent('<main aria-label="stock"><span class="amount">7</span></main>');
  const field = {id:'amt',area:'stock',areaSelector:'main',selector:'.amount',
    wait:'visible',target:'.amount',expected:'7',read:'text'};
  const observe = withFieldReadback(async()=>({status:'passed'}),'explore',()=>[field]);
  const [fact] = (await observe(page,{})).field_facts;
  assert.equal(fact.label,null);
  assert.equal(fact.text_selector,'.amount');
  assert.equal(fact.value,'7');
});

test('bind dynamic checks before any action using the session values', t => {
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'dynamic-'));
  t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
  const plan = {schema_version:'case-plan.v1',gaps:[],strategy:'explore',selection:['stock'],version:'v1',
    cases:[{id:'stock',steps:[{id:'inspect',target:'amount',wait:'visible',
      checks:[{id:'amount',expected:'$qty',target:'amount',wait:'visible',area:'shop'}]}]}], sources:{}, originals:{}};
  for (const key of ['markdown','agent']) {
    const file = path.join(root,key);
    fs.writeFileSync(file,key);
    plan.originals[key] = file;
    plan.sources[key] = crypto.createHash('sha256').update(key).digest('hex');
  }
  plan.plan_sha256 = require('node:child_process').execFileSync('python',['-B','-X','utf8','-c',
    'import sys,json,hashlib;print(hashlib.sha256(json.dumps(json.load(sys.stdin),sort_keys=True).encode()).hexdigest())'],
    {input:JSON.stringify(plan),encoding:'utf8'}).trim();
  fs.writeFileSync(path.join(root,'plan.json'),JSON.stringify({plan}));
  const bind = values=>bindCaseStep({project:root, planFile:'plan.json', caseId:'stock',stepId:'inspect',
    runId:'r',attemptId:'t',branchId:'inventory',strategy:'explore',values,
    fields:[{id:'amount'}],observeStep:()=>assert.fail('dispatched')});
  assert.throws(()=>bind({}), /Missing dynamic value/);
  const {metadata} = bind({qty:0,unrelated:'not-used'});
  assert.equal(metadata.result_checks[0].expected,0);
  assert.deepEqual(metadata.case_binding.values,{qty:0});
});
