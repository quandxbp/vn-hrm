import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source = readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/views/session_list.js', import.meta.url), 'utf8');
const modelSource = source.slice(source.indexOf('export class SessionListModel'), source.indexOf('class SessionMenuViewButton')).replace('export class', 'class');
const ctx = vm.createContext({listView: {Model: class {
    async _webReadGroup() { return this.response; }
}}});
vm.runInContext(modelSource + '\nglobalThis.Model = SessionListModel;', ctx);
const model = new ctx.Model();
let queries = 0;
model.orm = {async searchRead(name, domain, fields, options) {
    queries++; assert.equal(name, 'edu.week'); assert.equal(options.limit, 1);
    assert.equal(options.order, 'date_from desc, number desc, id desc');
    return [{id: 4, date_from: '2026-11-09', number: 105}];
}};
const config = {resModel: 'edu.session', groups: {}};
model.response = {groups: [{week_id:[99,'Old']},{week_id:[4,'Newest']},{week_id:false}], length:3};
await model._webReadGroup(config, 'week_id', []);
assert.deepEqual(model.response.groups.map(g => g.__fold), [true,false,true]);
assert.equal(queries, 1);
// Persisted choices must win over defaults (same rule as actual Odoo 17 loader).
config.groups = {99:{isFolded:false},4:{isFolded:true},false:{isFolded:true}};
await model._webReadGroup(config, 'week_id', []);
assert.equal(queries,1, 'Do not requery or reset existing group choices');
assert.equal(config.groups[99].isFolded,false);
assert.equal(config.groups[4].isFolded,true);
model.response = {groups:[{teacher_id:[1,'Teacher']}],length:1};
await model._webReadGroup(config,'teacher_id',[]);
assert.equal(model.response.groups[0].__fold,undefined);
model.response = {groups:[],length:0}; await model._webReadGroup(config,'week_id',[]);
assert.equal(queries,1);
model.response = {groups:[{week_id:false}],length:1};
await model._webReadGroup({resModel:'edu.session',groups:{}},'week_id',[]);
assert.equal(model.response.groups[0].__fold,true);
assert.equal(queries,1);
console.log('PASS: newest week by date, collapsed old/unassigned weeks, preserved toggles, other grouping and empty result');
