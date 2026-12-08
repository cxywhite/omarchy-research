const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const root = __dirname;
const original = fs.readFileSync(path.join(root, 'source-snapshots', 'MenuModel.js'), 'utf8');
const context = vm.createContext({});
vm.runInContext(original, context, {timeout: 1000});
const base = context.parseMenuJsonc(fs.readFileSync(path.join(root, 'source-snapshots', 'omarchy-menu.jsonc'), 'utf8'));
const before = context.mergeMenuSources(base, [], 'Go');
const agents = [['cline','Cline'],['aider','Aider'],['mini','mini-SWE-agent']];
const extensions = {};
for (const [name, label] of agents) {
  const id = `setup.default.agent.${name}`;
  assert.equal(before.items[id], undefined);
  extensions[id] = {label, aliases:[`lab-${name}`], action:`omarchy-default-agent ${name}`, checked:`[[ "$(omarchy-default-agent)" == "${name}" ]]`};
}
const additions = context.parseMenuJsonc(JSON.stringify(extensions));
const after = context.mergeMenuSources(base, additions, 'Go');
const rows = [];
for (const [name, label] of agents) {
  const id = `setup.default.agent.${name}`;
  const entry = after.items[id];
  assert.equal(entry.parent, 'setup.default.agent');
  assert.equal(entry.kind, 'action');
  assert.equal(entry.action, `omarchy-default-agent ${name}`);
  assert.equal(context.resolveRoute(after.items, after.itemOrder, `lab-${name}`), id);
  assert.equal(context.matchesQuery(entry, name, true), true);
  assert.equal(context.labelFor(entry, {[id]:true}, {}), label+' ✓');
  rows.push({agent:name, present_before:false, present_after:true, route_resolved:true, search_matched:true, checked_label_verified:true, action:entry.action});
}
const twice = context.mergeMenuSources(after.itemOrder.map(id=>after.items[id]), additions, 'Go');
assert.equal(twice.itemOrder.length, after.itemOrder.length);
assert.equal(new Set(twice.itemOrder).size, twice.itemOrder.length);
for (const id of before.itemOrder) {
  for (const key of ['label','parent','action','checked','kind']) assert.equal(after.items[id][key], before.items[id][key]);
}
console.log(JSON.stringify({environment:'Windows Node.js executing the unchanged Omarchy MenuModel.js snapshot', original_rows:before.itemOrder.length, extended_rows:after.itemOrder.length, added_rows:3, existing_entries_preserved:true, repeated_merge_idempotent:true, cases:rows, user_extension:extensions}, null, 2));
