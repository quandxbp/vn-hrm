import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../../custom-addons/vnpt_hrm_dashboard/static/src/components/hrm_dashboard.js", import.meta.url), "utf8")
    .replace(/^import .*;\r?$/gm, "")
    .replace("export class OwlGvnnDashboard", "class OwlGvnnDashboard");
const plain = (value) => JSON.parse(JSON.stringify(value));

function fixture(manager = false, weeks = [{ id: 105 }]) {
    const state = { today: "2026-11-15", reads: [], actions: [], notifications: [] };
    let Dashboard;
    vm.runInNewContext(source, {
        Component: class {}, DashboardChart: class {},
        registry: { category: () => ({ add: (_key, component) => { Dashboard = component; } }) },
        luxon: { DateTime: { now: () => ({ toISODate: () => state.today }) } },
    });
    state.dashboard = Object.create(Dashboard.prototype);
    Object.assign(state.dashboard, {
        state: { data: { is_manager: manager, week: { id: 104 } }, quickOpening: false },
        orm: { searchRead: async (...args) => { state.reads.push(plain(args)); return weeks; } },
        actionService: { doAction: async (...args) => { state.actions.push(plain(args)); } },
        notification: { add: (...args) => state.notifications.push(args) },
    });
    return state;
}

test("staff has four shortcuts; only managers get payroll", () => {
    assert.deepEqual(plain(fixture().dashboard.quickLinks.map((l) => l.key)), ["session", "video", "student", "tuition"]);
    assert.deepEqual(plain(fixture(true).dashboard.quickLinks.map((l) => l.key)), ["session", "video", "student", "tuition", "payroll"]);
});

test("schedule and video use their own action and the current-week search facet", async () => {
    for (const key of ["session", "video"]) {
        const f = fixture();
        const link = f.dashboard.quickLinks.find((l) => l.key === key);
        await f.dashboard.openQuickLink(link);
        assert.equal(f.reads[0][0], "edu.week");
        assert.deepEqual(f.reads[0][1], [["date_from", "<=", f.today], ["date_to", ">=", f.today]]);
        assert.equal(f.actions[0][0], key === "video" ? "edu_gvnn.action_edu_session_video" : "edu_gvnn.action_edu_session");
        assert.deepEqual(f.actions[0][1].additionalContext, {
            search_default_week_id: 105, default_week_id: 105,
            search_default_group_week: 0, search_default_group_date: 1,
        });
        assert.equal(f.dashboard.state.quickOpening, false);
    }
});

test("a page kept open across the week boundary resolves today's week again", async () => {
    const f = fixture(false, [{ id: 106 }]);
    f.today = "2026-11-16";
    await f.dashboard.openQuickLink(f.dashboard.quickLinks[0]);
    assert.equal(f.reads[0][1][0][2], "2026-11-16");
    assert.equal(f.actions[0][1].additionalContext.search_default_week_id, 106);
});

test("missing current week warns without creating or navigating to an old week", async () => {
    const f = fixture(false, []);
    await f.dashboard.openQuickLink(f.dashboard.quickLinks[0]);
    assert.equal(f.actions.length, 0);
    assert.equal(f.notifications.length, 1);
    assert.equal(f.dashboard.state.quickOpening, false);
});

test("non-weekly shortcuts retain native action defaults and require no lookup", async () => {
    for (const key of ["student", "tuition", "payroll"]) {
        const f = fixture(true);
        const link = f.dashboard.quickLinks.find((l) => l.key === key);
        await f.dashboard.openQuickLink(link);
        assert.equal(f.reads.length, 0);
        assert.deepEqual(f.actions, [[link.xmlid]]);
        if (key === "payroll") {
            assert.equal(f.actions[0][0], "edu_gvnn.action_edu_payroll_dashboard");
        }
    }
});

test("double clicking does not open two actions", async () => {
    const f = fixture();
    let resolve;
    f.dashboard.orm.searchRead = () => new Promise((done) => { resolve = done; });
    const link = f.dashboard.quickLinks[0];
    const first = f.dashboard.openQuickLink(link);
    await f.dashboard.openQuickLink(link);
    resolve([{ id: 105 }]);
    await first;
    assert.equal(f.actions.length, 1);
});

test("lookup errors release the loading state so the user can retry", async () => {
    const f = fixture();
    f.dashboard.orm.searchRead = async () => { throw new Error("lookup failed"); };
    await assert.rejects(() => f.dashboard.openQuickLink(f.dashboard.quickLinks[0]), /lookup failed/);
    assert.equal(f.dashboard.state.quickOpening, false);
});
