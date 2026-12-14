import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const base = new URL('../../custom-addons/edu_gvnn/static/src/fields/', import.meta.url);
const utils = readFileSync(new URL('session_time_range_utils.js', base), 'utf8');
const { parseClock, formatClock, rangeMinutes } = await import(`data:text/javascript;base64,${Buffer.from(utils).toString('base64')}`);
const source = readFileSync(new URL('session_time_range.js', base), 'utf8')
    .replace(/^import .*;\s*$/gm, '').replaceAll('export class ', 'class ');
const ctx = vm.createContext({
    Component: class { constructor(props) { this.props = props; } },
    useState: x => x, Dialog: class {}, standardFieldProps: {},
    registry: { category: () => ({ add() {} }) },
    _t: (s, n) => s.replace('%s', n), parseClock, formatClock, rangeMinutes,
});
vm.runInContext(source + '\nglobalThis.Editor = SessionTimeEditor;', ctx);
let writes = [], closed = 0;
const data = { time_start: 19, time_end: 19.5 };
const record = { data, async update(values) { writes.push({...values}); Object.assign(data, values); } };
const editor = () => { const c = new ctx.Editor({ record, close: () => closed++ }); c.setup(); return c; };
let c = editor(); c.state.start = '08:00'; c.state.end = '08:30';
assert.equal(writes.length, 0, 'Drafts never write to the record');
assert.equal(c.duration, '30 phút');
c.props.close(); assert.equal(writes.length, 0, 'Cancel does not update either endpoint');
c = editor(); c.state.start = '08:00'; c.state.end = '08:30'; await c.apply();
assert.deepEqual(writes, [{ time_start: 8, time_end: 8.5 }], 'Apply writes the pair atomically');
c = editor(); c.state.end = '08:99'; await c.apply(); assert.ok(c.state.error); assert.equal(writes.length, 1);
c.state.end = ''; await c.apply(); assert.equal(writes.length, 1);
for (const flag of ['paid', 'week_locked']) {
    data[flag] = true; c = editor(); await c.apply(); assert.equal(writes.length, 1); assert.ok(c.state.error); data[flag] = false;
}
c = editor(); c.state.start = '23:30'; c.state.end = '00:00';
assert.equal(c.duration, '30 phút · +1 ngày'); await c.apply();
assert.deepEqual(writes[1], {time_start: 23.5, time_end: 0});
c = editor(); c.state.start = '2000'; c.state.end = '2030';
assert.equal(c.duration, '30 phút'); await c.apply();
assert.deepEqual(writes[2], {time_start: 20, time_end: 20.5});
c = editor(); record.update = async () => { throw new Error('network'); };
const beforeClose = closed; await c.apply(); assert.ok(c.state.error); assert.equal(closed, beforeClose); assert.equal(c.state.saving, false);
console.log('PASS: vertical editor drafts, cancel, atomic pair, validation, locks, midnight and failed update');
