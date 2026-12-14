import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const source = readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/views/session_list.js', import.meta.url), 'utf8');
const controller = source.slice(source.indexOf('class SessionListController'), source.indexOf('class SessionListRenderer'));
const ctx = vm.createContext({ListController: class {}, Dropdown: {}, SessionMenuViewButton: {}, SelectCreateDialog: {}, useService() {}});
vm.runInContext(controller + '\nglobalThis.Controller = SessionListController;', ctx);
const view = new ctx.Controller();
let dialog, filters, removed = [];
view.studentDialog = {add(component, props) { dialog = props; }};
view.studentOrm = {async read(model, ids, fields, options) {
    assert.equal(model, 'edu.student');
    assert.equal(options.context.active_test, false);
    return ids.map(id => ({id, display_name: `Student ${id}`}));
}};
view.env = {searchModel: {
    query: [{searchItemId: 1}, {searchItemId: 2}],
    getSearchItems(predicate) { return [{id: 1, groupId: 11, studentPickerFilter: true}, {id: 2, groupId: 12}].filter(predicate); },
    deactivateGroup(id) { removed.push(id); },
    createNewFilters(value) { filters = value; },
}};
view.selectStudents();
assert.equal(dialog.resModel, 'edu.student');
assert.equal(dialog.noCreate, true);
assert.equal(dialog.multiSelect, true);
await dialog.onSelected([4, 5]);
assert.deepEqual(JSON.parse(filters[0].domain), [['attendee_ids.student_id', 'in', [4, 5]]]);
assert.equal(filters[0].description, 'Học viên: Student 4, Student 5');
assert.deepEqual(removed, [11], 'Replace only the previous student picker; keep week/teacher filters');
filters = null;
await dialog.onSelected([]);
assert.equal(filters, null, 'Empty selection must not change the current search');
console.log('PASS: student picker, multiple selections, filter replacement, other filters preserved, empty selection');
