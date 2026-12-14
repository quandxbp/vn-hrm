/** @odoo-module **/
import { Component, onWillStart, onMounted, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatMonetary } from "@web/views/fields/formatters";

const LABELS = { attention: "Cần thu tiền", all: "Tất cả", out: "Hết học phí", low: "Gần hết", healthy: "Còn học phí", unknown: "Chưa đủ dữ liệu", stopped: "Ngưng học" };
const normalize = (text) => text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();

export class TuitionDashboard extends Component {
    static template = "edu_gvnn.TuitionDashboard";
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.labels = LABELS;
        this.filters = ["attention", "all", "out", "low", "healthy", "unknown", "stopped"];
        this.state = useState({ data: null, loading: false, opening: false, error: "", scope: "studying", filter: "attention", search: "", page: 0, updated: "" });
        this.alive = true;
        onWillStart(() => this.load());
        onMounted(() => { this.timer = setInterval(() => {
            if (!document.hidden && !this.state.opening) this.load(true);
        }, 60000); });
        onWillUnmount(() => { this.alive = false; clearInterval(this.timer); });
    }
    async load(silent = false) {
        if (this.state.loading || this.state.opening) return;
        this.state.loading = true;
        const scope = this.state.scope;
        try {
            const data = await this.orm.call("edu.tuition.tracker", "get_dashboard_data", [scope]);
            if (!this.alive) return;
            this.state.data = data;
            this.state.error = "";
            this.state.updated = new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
            this.state.page = Math.min(this.state.page, Math.max(0, Math.ceil(this.filteredRows.length / 20) - 1));
        } catch (error) {
            if (!this.alive) return;
            this.state.error = "Chưa cập nhật được dữ liệu. Hãy thử lại.";
            if (silent) this.notification.add(this.state.error, { type: "warning" });
        } finally { if (this.alive) this.state.loading = false; }
    }
    money(value) { return value === null ? "—" : formatMonetary(value || 0, { currencyId: this.state.data.currency_id }); }
    statusCount(key) {
        const data = this.state.data;
        return key === "all" ? data.student_count : key === "attention" ? data.counts.out + data.counts.low : data.counts[key];
    }
    setFilter(key) { this.state.filter = key; this.state.page = 0; }
    search(event) { this.state.search = event.target.value; this.state.page = 0; }
    async scopeChanged(event) { this.state.scope = event.target.value; this.state.page = 0; await this.load(); }
    get filteredRows() {
        const query = normalize(this.state.search.trim());
        const rank = { out: 0, low: 1, unknown: 2, healthy: 3, stopped: 4 };
        return (this.state.data?.rows || []).filter((row) =>
            (this.state.filter === "all" || (this.state.filter === "attention" ? ["out", "low"].includes(row.status) : row.status === this.state.filter)) &&
            (!query || normalize(`${row.code} ${row.name}`).includes(query))
        ).sort((a, b) => rank[a.status] - rank[b.status] || (a.balance || 0) - (b.balance || 0) || a.name.localeCompare(b.name));
    }
    get rows() { return this.filteredRows.slice(this.state.page * 20, (this.state.page + 1) * 20); }
    get maxTrend() { return Math.max(1, ...this.state.data.trend.flatMap((day) => [day.received, day.learned])); }
    barHeight(value) { return `height:${value ? Math.max(3, value / this.maxTrend * 100) : 0}%`; }
    get ringStyle() {
        const counts = this.state.data.counts;
        const total = this.state.data.student_count || 1;
        let offset = 0;
        const colors = { out: "#dc657b", low: "#dfac4d", healthy: "#4a9e87", unknown: "#a7afbd", stopped: "#d6dbe3" };
        return "background:conic-gradient(" + Object.keys(colors).map((key) => {
            const from = offset; offset += counts[key] / total * 100;
            return `${colors[key]} ${from}% ${offset}%`;
        }).join(",") + ")";
    }
    async open(method, args) {
        if (this.state.opening || this.state.loading) return;
        this.state.opening = true;
        let modal = false;
        try {
            const target = await this.orm.call("edu.tuition.tracker", method, args);
            modal = target.target === "new";
            await this.action.doAction(target, { onClose: () => { this.state.opening = false; if (this.alive) this.load(); } });
        } catch (error) { this.state.opening = false; throw error; }
        finally { if (!modal) this.state.opening = false; }
    }
    payment(id) { return this.open("dashboard_open_payment", [id]); }
    details(id) { return this.open("dashboard_open_details", [id]); }
    report(mode) { return this.open("dashboard_open_report", [mode]); }
}
registry.category("actions").add("edu_gvnn.tuition_dashboard", TuitionDashboard);
