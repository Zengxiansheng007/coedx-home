'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require(process.env.EX02_PLAYWRIGHT);
const {observeStep} = require(process.env.EX02_OBSERVER);
const {bindChromePage} = require(path.join(process.env.EX02_CHROME, 'chrome_page.cjs'));
const {runChromeStep} = require(path.join(process.env.EX02_CHROME, 'chrome_step.cjs'));
const {withFieldReadback, factsFromReadback} = require('../scripts/field_readback.cjs');

const output = [];
const title = {id:'title', area:'新建', target:'标题', areaSelector:'form', selector:'#input',
  expected:'样例', wait:'字段显示', timeoutMs:100};
const titleInput = '<input id="input" placeholder="请输入" value="样例">';
// Include browser cold start in the host observer budget. The field's own
// readiness deadline and every negative verdict remain independent.
const observerMs = 3000;
const verify = {control:{selector:'#input', value:'样例', timeoutMs:observerMs}};

async function scenario(browser, page, id, body, fields, spec, status) {
  await page.setContent('<form aria-label="新建">' + body + '</form>');
  for (const strategy of ['explore','explore-chrome']) {
    const observer = withFieldReadback(observeStep, strategy, () => fields);
    let readback;
    let receipt;
    if (strategy === 'explore') {
      readback = await observer(page, spec, async () => {});
    } else {
      const selected = await page.evaluate(() => ({url:location.href, timeOrigin:performance.timeOrigin}));
      // The fixture has no MCP action. Only use Chrome's real same-document, independent observer.
      const bound = await bindChromePage(browser, {pageId:0,...selected}, observer);
      if (id === 'label') {
        // Synthetic transport only. Neither target ownership nor value is taken from this action fixture.
        const step = {step_id:'label',action:'read',verify:spec,target:{selector:'#input',role:'textbox',name:'标题'}};
        const call = async tool => {
          assert.equal(tool,'take_snapshot');
          const line = (await page.locator('#input').ariaSnapshot()).split('\n')[0].replace(/^- /,'').replace(/":.*/, '"');
          return {ref:'offline-only',text:'uid=local '+line};
        };
        const row = await runChromeStep({bound,step,call,tools:['take_snapshot']});
        assert.equal(row.status,'passed',JSON.stringify(row));
        receipt = {step,row,binding:bound.binding};
        readback = row.readback;
      } else {
        const armed = await bound.begin(spec);
        readback = await armed.finish();
      }
      assert.equal(bound.binding.targetId, readback.field_facts[0].tab);
    }
    const facts = factsFromReadback(readback);
    if (id === 'same-row') {
      assert.equal(readback.status, 'passed');
      assert.equal(readback.control.label, null);
      assert.equal(facts[0].label, null);
      assert.equal(facts[0].field, '标题');
      assert.ok(facts[0].row && facts[0].row === facts[0].field_row);
      assert.equal(facts[0].controls, 1);
      assert.equal(facts[0].value, '样例');
    }
    output.push({id,strategy,fields,spec,readback,facts,status,receipt});
  }
}

async function main() {
  const browser = await chromium.launch({headless:true, executablePath:process.env.EX02_BROWSER || undefined});
  try {
    const page = await browser.newPage({offline:true,serviceWorkers:'block'});
    await page.route('**/*', route => route.abort());
    await scenario(browser,page,'same-row',
      '<table><tr><th>标题</th><td>'+titleInput+'</td></tr></table>', [title],verify,'passed');
    const row = inner => '<table><tr><th>标题</th><td>'+inner+'</td></tr></table>';
    for (const [name, body, status] of [
      ['label','<label for="input">标题</label>'+titleInput,'passed'],
      ['placeholder',titleInput,'unreadable'],
      ['ambiguous',row(titleInput+'<input>'),'unreadable'],
      ['other-row','<table><tr><th>标题</th></tr><tr><th>副标题</th><td>'+titleInput+'</td></tr></table>','unreadable'],
      ['hidden',row(titleInput).replace('<th>','<th style="opacity:0">'),'unreadable'],
      ['conflict',row(titleInput.replace('id=', 'aria-label="副标题" id=')),'unreadable'],
      ['wrong-value',row(titleInput.replace('样例','错误值')),'mismatch'],
      ['disabled',row(titleInput.replace('id=', 'disabled id=')),'not-ready'],
      ['unknown',row(titleInput),'unreadable'],
      ['loading',row(titleInput),'not-ready'],
      ['other-area',row(titleInput),'unreadable'],
    ]) {
      const field = {...title, ...(name==='unknown' && {selector:'['}),
        ...(name==='loading' && {readySelector:'#ready'}), ...(name==='other-area' && {area:'无关区域'})};
      await scenario(browser,page,name,body,[field],verify,status);
    }
    const msg = '第一行\n第二行';
    for (const value of [msg,'第一行第二行']) {
      await scenario(browser,page,'body-'+(value===msg?'exact':'wrong'),
        '<label for="msg">正文</label><textarea id="msg">'+value+'</textarea>',
        [{...title,id:'body',target:'正文',selector:'#msg',expected:msg}],
        {control:{selector:'#msg',value:msg,timeoutMs:observerMs}}, value===msg?'passed':'mismatch');
    }
    const selection = [{...title,id:'who',target:'借阅人',selector:'#who',read:'text',expected:'甲'},
                 {...title,id:'count',target:'已选人数',selector:'#count',read:'number',expected:1}];
    for (const [name, count, status] of [['exact','1','passed'],['wrong','2','mismatch'],['gap','未知','unreadable']]) {
      await scenario(browser,page,'selection-'+name,
        '<output id="who" aria-label="借阅人">甲</output><output id="count" aria-label="已选人数">'+count+'</output>',
        selection,{visible:{selector:'#who',text:'甲',timeoutMs:observerMs}},status);
    }
    process.stdout.write(JSON.stringify(output));
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode=1; });
