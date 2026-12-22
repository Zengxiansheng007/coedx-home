'use strict';

// Runs in the already bound page. Read identity, location and value in one DOM snapshot.
function inspect(targets, {areaSelector, area, target, read, readySelector, state, controlLabel}) {
  const visible = node => {
    if (!node?.getClientRects().length || getComputedStyle(node).visibility !== 'visible') return false;
    for (let p=node; p; p=p.parentElement) {
      if (p.hidden || p.getAttribute('aria-hidden') === 'true' || getComputedStyle(p).opacity === '0') return false;
    }
    return node.getBoundingClientRect().width > 0 && node.getBoundingClientRect().height > 0;
  };
  const path = node => {
    const parts = [];
    for (let p=node; p?.parentElement; p=p.parentElement)
      parts.unshift(p.localName + ':nth-child(' + (1+Array.prototype.indexOf.call(p.parentElement.children,p)) + ')');
    return parts.join('>');
  };
  const label = node => {
    const ref = node.getAttribute('aria-labelledby')?.trim();
    if (ref) {
      const names = ref.split(/\s+/).map(id => node.ownerDocument.getElementById(id));
      return names.every(visible) ? names.map(n => n.innerText.trim()).join(' ') : null;
    }
    const aria = node.getAttribute('aria-label')?.trim();
    if (aria) return aria;
    const native = Array.from(node.labels || []).filter(visible).map(l => l.innerText.trim());
    return native.filter(Boolean).join(' ') || null;
  };
  const regions = Array.from(document.querySelectorAll(areaSelector)).filter(visible);
  // A styled checkbox may paint its glyph on the label while retaining the click surface.
  function exposed(node) {
    if (visible(node)) return true;
    if (read !== 'checked' || node.type !== 'checkbox' || node.getAttribute('aria-hidden') === 'true') return false;
    const rect = node.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0 && visible(node.parentElement) &&
      document.elementFromPoint(rect.x + rect.width/2, rect.y + rect.height/2) === node;
  }
  const found = targets.filter(exposed);
  if (regions.length !== 1 || found.length !== 1)
    return {controls:found.length,gap:'区域或目标不可见或不唯一'};
  const [region] = regions, [node] = found;
  const evidence = {region:path(region), node:path(node)};
  const headings = Array.from(region.querySelectorAll('h1,h2,h3,[role=heading]')).filter(visible);
  const observedArea = label(region) || region.querySelector(':scope > legend')?.innerText?.trim() ||
    (headings.length === 1 ? headings[0].innerText.trim() : null);
  if (!region.contains(node) || observedArea !== area)
    return {controls:0,area:observedArea,evidence,gap:'区域不符'};
  const rowSelector = 'tr,[role=row],li,[role=listitem]';
  const row = node.closest(rowSelector);
  const fieldNodes = row && region.contains(row) ? Array.from(row.querySelectorAll(
    'th,td,[role=rowheader],[role=cell],label')).filter(n =>
      visible(n) && n.closest(rowSelector) === row && !n.contains(node) && n.innerText.trim() === target) : [];
  const field = fieldNodes.length === 1 && fieldNodes[0];
  const candidates = 'input,textarea,select,output,[contenteditable=true],[role=textbox],[role=combobox],[role=spinbutton]';
  // Only an explicit, unique class or id can identify a read-only text counter by selector.
  const bySelector = read === 'text' && /^[.#][a-zA-Z_][a-zA-Z0-9_-]*$/.test(target) &&
    node.matches(target) && region.querySelectorAll(target).length === 1;
  const accessible = label(node);
  if (controlLabel != null) {
    evidence.controlLabel = accessible;
    if (!field || !controlLabel || accessible !== controlLabel)
      return {controls:0,area:observedArea,evidence,gap:'控件名称或所属行不符'};
  }
  const name = controlLabel == null ? accessible : null;
  let matches = bySelector ? [node] : Array.from(region.querySelectorAll(candidates)).filter(n => exposed(n) && label(n) === target);
  if (!name && field && !bySelector) {
    const peers = Array.from(region.querySelectorAll('th,td,[role=rowheader],[role=cell],label'))
      .filter(n => visible(n) && n.closest(rowSelector) && n.innerText.trim() === target);
    matches = peers.length === 1 ? Array.from(row.querySelectorAll(candidates))
      .filter(n => exposed(n) && n.closest(rowSelector) === row) : [];
  }
  const fact = {area:observedArea, controls:matches.length, label:name, evidence};
  if (bySelector && !name) fact.text_selector = target;
  if (field) {
    fact.row = path(row);
    fact.field_row = path(field.closest(rowSelector));
    fact.field = field.innerText.trim();
    Object.assign(evidence,{row:fact.row, field:path(field)});
  }
  if (matches.length !== 1 || matches[0] !== node || (name ? name !== target : !field && !bySelector))
    return {...fact, controls:matches.includes(node) ? matches.length : 0,gap:'字段归属或唯一性不足'};
  const readyNodes = readySelector ? Array.from(region.querySelectorAll(readySelector)).filter(visible) : [node];
  const enabled = !node.matches(':disabled,[aria-disabled=true]');
  fact.ready = readyNodes.length === 1 && !node.closest('[aria-busy=true]') &&
    (state === 'visible' || (state === 'disabled' ? !enabled : enabled));
  Object.assign(evidence,{enabled,ready:readyNodes.length === 1 ? path(readyNodes[0]) : null});
  if (!fact.ready || node.type === 'password') return fact;
  if (read === 'value' && typeof node.value === 'string') fact.value = node.value;
  if (read === 'text') fact.value = node.innerText;
  if (read === 'checked' && ['checkbox','radio'].includes(node.type)) fact.value = node.checked;
  if (read === 'number') {
    const raw = (node.value ?? node.innerText).trim();
    if (/^-?\d+$/.test(raw) && Number.isSafeInteger(Number(raw))) fact.value = Number(raw);
  }
  return fact;
}

async function tab(page) {
  const session = await page.context().newCDPSession(page);
  try { return (await session.send('Target.getTargetInfo')).targetInfo.targetId; }
  finally { await session.detach(); }
}

async function collect(page, field) {
  const {id,selector,areaSelector,target,area,read='value',state='enabled',readySelector,timeoutMs=1000} = field;
  const until = Date.now() + timeoutMs;
  const proof = {selector,areaSelector,read,state,readySelector};
  try {
    for (;;) {
      const fact = await page.locator(selector).evaluateAll(inspect,
        {areaSelector,target,area,read,state,readySelector,controlLabel:field.controlLabel});
      if (fact.ready !== false || Date.now() >= until)
        return {...fact,id,evidence:{...proof,...fact.evidence}};
      await new Promise(done => setTimeout(done,Math.min(50,until-Date.now())));
    }
  } catch {
    return {id,evidence:proof,gap:'字段读取不可用'};
  }
}

function compare(actual, expected, how='equal') {
  if (typeof actual !== typeof expected) return false;
  if (how === 'contains') return typeof actual === 'string' && actual.includes(expected);
  if (how === 'at-least') return actual >= expected;
  if (how === 'at-most') return actual <= expected;
  return actual === expected;
}

function withFieldReadback(observeStep, strategy, fieldsOf) {
  if (!['explore','explore-chrome'].includes(strategy)) throw new Error('Unknown strategy');
  return async (page, spec, action, options) => {
    const fields = fieldsOf(spec);
    if (!fields?.length) return observeStep(page, spec, action, options);
    if (!Array.isArray(fields) || new Set(fields.map(f => f.id)).size !== fields.length ||
        fields.some(f => ![f.id,f.area,f.target,f.areaSelector,f.selector,f.wait].every(k => typeof k==='string' && k.trim())
          || !Object.hasOwn(f,'expected') || !['equal','contains','at-least','at-most'].includes(f.compare ?? 'equal')
          || !['enabled','disabled','visible'].includes(f.state ?? 'enabled')
          || !['value','number','text','checked'].includes(f.read ?? 'value')
          || (f.timeoutMs != null && (!Number.isInteger(f.timeoutMs) || f.timeoutMs<1 || f.timeoutMs>60000))))
      throw new Error('Invalid field readback');
    const chrome = strategy === 'explore-chrome';
    const initial = chrome && await tab(page);
    const result = await observeStep(page, spec, action, options);
    const facts = await Promise.all(fields.map(f => collect(options?.scope ?? page,f)));
    const current = chrome && await tab(page);
    if (chrome && (!current || current !== initial)) throw new Error('E_CHROME_PAGE_CHANGED');
    for (const fact of facts) {
      fact.strategy = strategy;
      if (chrome) Object.assign(fact,{initial_tab:initial,tab:current,readback:'independent'});
    }
    const gap = facts.find(f => !f.ready || f.controls !== 1 || !Object.hasOwn(f,'value'));
    const mismatch = facts.find((f,i) => f.ready && Object.hasOwn(f,'value') &&
      !compare(f.value,fields[i].expected,fields[i].compare));
    let status = result.status;
    let reason;
    if (mismatch) {
      status = 'failed';
      reason = mismatch.id + ' 已读到不符值';
    } else if (gap) {
      if (status !== 'failed' || result.control_result?.actual?.value == null) status = 'blocked';
      reason = gap.id + ' ' + (gap.ready === false ? '尚未就绪' : gap.gap || '无法读取');
    } else if (status === 'blocked' && result.control?.gap && result.control_result?.status === 'passed'
               && !spec.response && !spec.visible && spec.control?.label === undefined
               && fields.some((f,i) => f.selector === spec.control.selector && facts[i].row &&
                 facts[i].value === result.control_result.actual.value)) {
      status = 'passed';
      reason = '已从同一可见行唯一定位并独立读值';
    }
    // Chrome records a whitelist of observation objects; keep the evidence with the matching object.
    const key = result.control ? 'control' : 'page_result';
    return {...result,status,field_facts:facts,[key]:{...result[key],field_facts:facts},
      actual_result:reason ? result.actual_result+'。'+reason : result.actual_result};
  };
}

function factsFromReadback(readback, legacy) {
  const facts = readback.field_facts ?? readback.control?.field_facts ?? readback.page_result?.field_facts;
  if (facts) {
    if (readback.binding && facts.some(f => f.strategy === 'explore-chrome' && f.tab !== readback.binding.targetId))
      throw new Error('E_CHROME_PAGE_CHANGED');
    return facts;
  }
  if (!legacy || readback.verification_actor !== 'playwright') return [];
  // Preserve actual legacy reads for diagnosis. No inference from selector, placeholder or planned label.
  const control = readback.control;
  const value = readback.control_result?.actual?.value ?? readback.page_result?.actual;
  if (!control && value === undefined) return [];
  return [{id:legacy.id,strategy:legacy.strategy,label:control?.label ?? null,value,
    area:control?.container?.name,gap:control?.gap ?? readback.reason ?? '缺独立归属证据',
    evidence:{selector:control?.selector ?? readback.page_result?.selector,legacy:true}}];
}
module.exports = {withFieldReadback, factsFromReadback};
