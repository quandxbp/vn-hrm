// Run against the actual Odoo 17 input_field_hook.js (path in argv[2]).
// Minimal OWL lifecycle adapter; no browser or provider calls.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const utils = readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/fields/session_time_range_utils.js', import.meta.url), 'utf8');
const { parseClock, formatClock } = await import(`data:text/javascript;base64,${Buffer.from(utils).toString('base64')}`);
const effects = [], refs = {}, listeners = {};
const updates = [];
const invalid = new Set();
let activeComponent;
const data = { time_start: 19, time_end: 19.5 };
const bus = { trigger(name, detail) { for (const fn of listeners[name] || []) fn({ detail }); } };
const record = {
    data, model: { bus }, get isValid() { return invalid.size === 0; },
    isFieldInvalid: (name) => invalid.has(name),
    setInvalidField: (name) => invalid.add(name),
    resetFieldValidity: (name) => invalid.delete(name),
    async update(values) { updates.push(values); Object.assign(data, values); render(); },
};
function render() { for (const fn of effects) fn(); }
function inputRef(name) {
    const handlers = {};
    return refs[name] = { el: {
        value: '', addEventListener: (type, fn) => { handlers[type] = fn; },
        removeEventListener() {},
        async emit(type, extra = {}) { await handlers[type]?.({ target: this, ...extra }); },
    } };
}
const context = vm.createContext({
    getActiveHotkey: (event) => event.key.toLowerCase(),
    useComponent: () => activeComponent,
    useRef: () => inputRef(activeComponent.props.name === 'time_start' ? 'start' : 'end'),
    useEffect(fn, dependencies) {
        if (dependencies) fn(...dependencies());
        else effects.push(fn);
    },
    useBus(_bus, name, fn) { (listeners[name] ||= []).push(fn); },
});
const hook = readFileSync(process.argv[2], 'utf8')
    .replace(/^import .*;\s*$/gm, '')
    .replace('export function useInputField', 'function useInputField');
vm.runInContext(hook, context);
// Use the production widget setup, not an independently implemented pair of hooks.
const widget = readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/fields/session_time_range.js', import.meta.url), 'utf8')
    .replace(/^import .*;\s*$/gm, '')
    .replaceAll('export class ', 'class ');
Object.assign(context, {
    Component: class { constructor(props) { this.props = props; } },
    standardFieldProps: {}, parseClock, formatClock,
    Dialog: class {},
    registry: { category: () => ({ add() {} }) },
});
vm.runInContext(widget + '\nglobalThis.Endpoint = SessionTimeInput;', context);
for (const name of ['time_start', 'time_end']) {
    activeComponent = new context.Endpoint({ record, name });
    activeComponent.setup();
}
render();
const start = refs.start.el, end = refs.end.el;
assert.equal(start.value, '19:00');
start.value = '08:00';
await start.emit('input');
await start.emit('change');
end.value = '08:30';
await end.emit('input');
await end.emit('change');
assert.equal(data.time_start, 8, 'End input must not overwrite start');
assert.equal(data.time_end, 8.5);
assert.equal(start.value, '08:00');
assert.equal(end.value, '08:30');
start.value = '08:';
await start.emit('input');
render();
assert.equal(start.value, '08:', 'Renders must preserve partial input');
assert.equal(data.time_start, 8, 'Typing must not commit an incomplete clock');
start.value = '08:00 PM';
await start.emit('input');
end.value = '08:30 PM';
await end.emit('input');
await start.emit('change');
assert.equal(data.time_start, 20);
assert.equal(start.value, '20:00');
assert.equal(end.value, '08:30 PM', 'Start onchange must not overwrite the dirty endpoint');
await end.emit('change');
assert.equal(data.time_end, 20.5);
assert.equal(end.value, '20:30');
// Immediate Save without blur must collect both endpoints.
for (const [el, text] of [[start, '21:00'], [end, '21:30']]) {
    el.value = text;
    await el.emit('input');
}
const proms = [];
bus.trigger('NEED_LOCAL_CHANGES', { proms });
await Promise.all(proms);
assert.equal(data.time_start, 21);
assert.equal(data.time_end, 21.5);
end.value = '08:99 PM';
await end.emit('input');
await end.emit('change');
assert.equal(data.time_end, 21.5);
assert.ok(invalid.has('time_end'));
assert.ok(updates.every((value) => Object.keys(value).length === 1));
const template = readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/fields/session_time_range.xml', import.meta.url), 'utf8');
assert.ok(!template.includes('type="time"'));
console.log('PASS: actual Odoo hook/widget; partial editing, AM/PM pair, dirty sibling, save before blur, invalid input');
