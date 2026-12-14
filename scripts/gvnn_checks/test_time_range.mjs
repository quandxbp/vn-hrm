import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const source = readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/fields/session_time_range_utils.js', import.meta.url), 'utf8');
const { formatClock, parseClock, rangeMinutes } = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
for (const [clock, value] of [['00:00',0],['20:30',20.5],['21:15',21.25],['23:59',23+59/60]]) {
    assert.equal(parseClock(clock), value);
    assert.equal(formatClock(value), clock);
}
for (const clock of ['24:00','12:60','-1:30','20.5','abc','0:00 PM','13:00 PM','20:00 AM','08:','08:3']) assert.throws(() => parseClock(clock));
for (const [clock, expected] of [['08:00 PM',20],['08:30 PM',20.5],['12:00 AM',0],
    ['12:00 PM',12],[' 8:30 pm ',20.5],['8:00',8],['08:00 AM',8]]) {
    assert.equal(parseClock(clock),expected);
}
assert.equal(rangeMinutes(parseClock('08:00 PM'),parseClock('08:30 PM')),30);
assert.equal(formatClock(parseClock('08:30 PM')), '20:30');
assert.equal(parseClock(''), 0);
for (const [input, expected] of [['2030','20:30'], [' 0830 ','08:30'],
    ['830','08:30'], ['0000','00:00'], ['2359','23:59'], ['100','01:00']]) {
    assert.equal(formatClock(parseClock(input)), expected);
}
for (const input of ['2400', '2360', '9999', '12345', '20 30', '30']) {
    assert.throws(() => parseClock(input));
}
assert.equal(rangeMinutes(20.5,21), 30);
assert.equal(rangeMinutes(23.5,0.25), 45);
assert.equal(rangeMinutes(0,0.5), 30);
assert.equal(rangeMinutes(21,21), 0);
assert.equal(formatClock(20+29.999999/60), '20:30');
console.log('PASS: clock parsing, round-trip, midnight, overnight duration and float rounding');
