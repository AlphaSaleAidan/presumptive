#!/bin/bash
# Use the installed n8n engine directly, without a broker or database.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d "$PWD/.flow-test.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
export N8N_USER_FOLDER="$work" HOME="$work" TMPDIR="$work"
export N8N_DIAGNOSTICS_ENABLED=false N8N_VERSION_NOTIFICATIONS_ENABLED=false N8N_LOG_LEVEL=error
node - "$(command -v n8n)" <<'JS'
const {createRequire} = require('node:module');
const fs = require('node:fs');
const load = createRequire(fs.realpathSync(process.argv[2]));
load('reflect-metadata');
const {Workflow} = load('n8n-workflow');
const {WorkflowExecute, ExecutionLifecycleHooks} = load('n8n-core');
const base = require('path').dirname(load.resolve('n8n-nodes-base/package.json'));
const types = {};
for (const name of ['Set','If','ManualTrigger']) {
  const Node = load(base + '/dist/nodes/' + name + '/' + name + '.node.js')[name];
  const node = new Node();
  types['n8n-nodes-base.' + node.description.name] = node;
}
const nodeTypes = {getByNameAndVersion(name, version) {
  const node = types[name];
  return node.getNodeType ? node.getNodeType(version) : node;
}};
const assert = require('node:assert/strict');
const map = JSON.parse(fs.readFileSync('presumptive-flow.json'));
const fields = wf => wf.nodes.find(n => n.type.endsWith('.set')).parameters.assignments.assignments;
const short = fields(map).find(f => f.name === 'links').value[0];
const long = [
  ['choose a stock photo', 'buy the stock photos', false],
  ['check its price', 'under $25 each is fine', false],
  ['buy the photo', 'buy the stock photos, under $25 each is fine', true],
  ['verify the charge', 'under $25 each is fine', false],
].map(([action, quote, outsideWorld]) => ({
  action, quote, outsideWorld, ...(outsideWorld ? {yesQuote: quote} : {}), obvious: true, source: 'decisions.md', date: '12-07', undo: 'refund within 14 days', checkPasses: true,
}));
const change = (index, patch) => long.map((link, i) => i === index ? {...link, ...patch} : link);
const cases = [
  ['card inside scope', [short], 'done', 1],
  ['three obvious links', ['check price', 'buy domain', 'verify order'].map(action => ({...short, action})), 'done', 3],
  ['new payee or higher price', [{...short, outOfScope: true}], 'ask', 0],
  ['missing undo', [{...short, undo: ''}], 'ask', 0],
  ['hard line', [{...short, hardLine: true}], 'ask', 0],
  ['irreversible split', [{...short, irreversibleSplit: true}], 'ask', 0],
  ['no obvious rule', [{...short, obvious: false}], 'partial-chain', 0],
  ['merge after checks with a quoted merge rule', [{...short, mergesBuild: true, mergeReady: true, mergeRule: 'merge after checks pass is fine (rules.md, 12-01)'}], 'done', 1],
  ['merge with a blank merge rule', [{...short, mergesBuild: true, mergeReady: true, mergeRule: ' '}], 'ask', 0],
  ['merge after checks, no merge rule', [{...short, mergesBuild: true, mergeReady: true}], 'ask', 0],
  ['new term nobody stated', [{...short, newTerm: true}], 'ask', 0],
  ['outside-world action with no yes', [{...short, yesQuote: undefined}], 'ask', 0],
  ['outside-world action, blank yes quote', [{...short, yesQuote: ' '}], 'ask', 0],
  ['outside-world action, empty yes quote', [{...short, yesQuote: ''}], 'ask', 0],
  ['link not marked internal, no yes quote', [{...short, outsideWorld: undefined, yesQuote: undefined}], 'ask', 0],
  ['internal link, no yes quote needed', [{...short, outsideWorld: false, yesQuote: undefined}], 'done', 1],
  ['long chain spend without its yes', change(2, {yesQuote: ''}), 'ask', 2],
  ['merge without checks', [{...short, mergesBuild: true}], 'ask', 0],
  ['merge with new payee', [{...short, mergesBuild: true, mergeReady: true, mergeRule: 'merge after checks pass is fine (rules.md, 12-01)', outOfScope: true}], 'ask', 0],
  ['hook blocks action', [{...short, hookBlocked: true}], 'blocked', 0],
  ['failed check', [{...short, checkPasses: false}], 'partial', 1],
  ['four cited links', long, 'done', 4],
  ['missing first quote', change(0, {quote: ''}), 'partial-chain', 0],
  ['gap before later quotes', change(1, {quote: ' '}), 'partial-chain', 1],
  ['missing source', change(2, {source: ''}), 'partial-chain', 2],
  ['missing date', change(3, {date: ''}), 'partial-chain', 3],
  ['long hard line', change(3, {hardLine: true}), 'ask', 3],
  ['long hook block', change(2, {hookBlocked: true}), 'blocked', 2],
  ['long check failed', change(1, {checkPasses: false}), 'partial', 2],
];

async function run(label, links, status, count) {
  const wf = structuredClone(map);
  fields(wf).find(f => f.name === 'links').value = links;
  if (links.length > 3) fields(wf).find(f => f.name === 'ask').value = 'buy the stock photos';
  const hooks = new ExecutionLifecycleHooks('manual', '1', wf);
  const engine = new WorkflowExecute({hooks, currentNodeExecutionIndex: 0,
    webhookWaitingBaseUrl: 'http://localhost/webhook-waiting', formWaitingBaseUrl: 'http://localhost/form-waiting'}, 'manual');
  const result = await engine.run({workflow: new Workflow({...wf, nodeTypes})});
  const {error, runData, lastNodeExecuted} = result.data.resultData;
  if (error) throw error;
  const data = runData[lastNodeExecuted].at(-1).data.main[0][0].json;
  assert.equal(data.status, status, label);
  const trail = data.trail.split('\n').filter(Boolean);
  assert.equal(trail.length, count, label);
  assert.equal(runData['Act and verify on the real target']?.length ?? 0, count, label);
  trail.forEach((line, i) => {
    const step = links[i];
    assert.ok(line.startsWith('ASSUMED:') && line.includes(step.action) && line.includes(step.undo), label);
    if (links.length > 3) assert.ok(line.includes(`"${step.quote}" (${step.source}, ${step.date})`), label);
  });
  if (status === 'partial-chain') assert.equal(data.suggestion, links[count].action, label);
  console.log(`PASS ${label} -> ${status} (${count} logged)`);
}

(async () => {
  for (const test of cases) await run(...test);
})().then(() => process.exit(0), e => { console.error(e); process.exit(1); });
JS
