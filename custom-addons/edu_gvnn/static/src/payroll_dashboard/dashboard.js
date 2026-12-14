/** @odoo-module **/
import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatMonetary } from "@web/views/fields/formatters";

const normalize = (value) => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();

export class PayrollDashboard extends Component {
    static template = "edu_gvnn.PayrollDashboard";
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.months = Array.from({ length: 12 }, (_, i) => i + 1);
        this.state = useState({ data: null, year: 0, month: 0, loading: false, opening: false, error: "", search: "", filter: "all", updated: "" });
        this.alive = true;
        onWillStart(() => this.load());
        onWillUnmount(() => { this.alive = false; });
    }
    async load(year = this.state.year || false, month = this.state.month || false) {
        if (this.state.loading || this.state.opening) return;
        this.state.loading = true;
        try {
            const data = await this.orm.call("edu.payroll.period", "get_salary_dashboard", [year, month]);
            if (!this.alive) return;
            Object.assign(this.state, { data, year: data.year, month: data.month, error: "",
                updated: new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }) });
        } catch (error) {
            if (this.alive) this.state.error = error.data?.message || "Chưa tải được thống kê lương. Hãy thử cập nhật lại.";
        } finally { if (this.alive) this.state.loading = false; }
    }
    changeMonth(event) { return this.load(this.state.year, Number(event.target.value)); }
    changeYear(event) {
        const year = Number(event.target.value);
        if (!Number.isInteger(year) || year < 1900 || year > 2100) {
            event.target.value = this.state.year;
            this.notification.add("Năm phải từ 1900 đến 2100.", { type: "warning" });
            return;
        }
        return this.load(year, this.state.month);
    }
    navigate(offset) {
        const date = new Date(this.state.year, this.state.month - 1 + offset, 1);
        if (date.getFullYear() >= 1900 && date.getFullYear() <= 2100) return this.load(date.getFullYear(), date.getMonth() + 1);
    }
    money(value) { return formatMonetary(value || 0, { currencyId: this.state.data.currency_id }); }
    hours(value) { return new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 }).format(value || 0); }
    get rows() {
        const query = normalize(this.state.search.trim());
        return this.state.data.teachers.filter((row) => (!query || normalize(row.name).includes(query)) &&
            (this.state.filter === "all" || (this.state.filter === "earned" ? row.count > 0 : row.missing_rate > 0)));
    }
    get trendMax() { return Math.max(1, ...this.state.data.trend.map((row) => row.amount)); }
    get weekMax() { return Math.max(1, ...this.state.data.weekly.map((row) => row.amount)); }
    trendHeight(value) { return `height:${value ? Math.max(3, value / this.trendMax * 100) : 0}%`; }
    weekWidth(value) { return `width:${value ? Math.max(2, value / this.weekMax * 100) : 0}%`; }
    async open(method, args) {
        if (this.state.loading || this.state.opening) return;
        this.state.opening = true;
        let modal = false;
        try {
            const target = await this.orm.call("edu.payroll.period", method, args);
            modal = target.target === "new";
            await this.action.doAction(target, { onClose: () => { this.state.opening = false; if (this.alive) this.load(); } });
        } catch (error) { this.state.opening = false; throw error; }
        finally { if (!modal) this.state.opening = false; }
    }
    details(id) { return this.open("open_salary_teacher", [this.state.year, this.state.month, id]); }
    exportExcel() { return this.open("export_salary_dashboard", [this.state.year, this.state.month]); }
    missingRate() { return this.open("open_salary_sessions", [this.state.year, this.state.month, true]); }
    openPeriod() {
        if (this.state.loading || this.state.opening) return;
        const id = this.state.data.period_id;
        return this.action.doAction(id ? { type: "ir.actions.act_window", name: "Kỳ lương giáo viên", res_model: "edu.payroll.period",
            res_id: id, views: [[false, "form"]], target: "current" } : "edu_gvnn.action_edu_payroll_period");
    }
}
registry.category("actions").add("edu_gvnn.payroll_dashboard", PayrollDashboard);
