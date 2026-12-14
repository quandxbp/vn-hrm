/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatMonetary } from "@web/views/fields/formatters";

const REPORT = "edu.report.finance";
const SERIES = [
    { key: "income", label: "Thu học phí", color: "income" },
    { key: "revenue", label: "Tiền đã học", color: "revenue" },
    { key: "total_cost", label: "Tổng chi phí", color: "cost" },
];

export class FinanceDashboard extends Component {
    static template = "edu_gvnn.FinanceDashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.series = SERIES;
        this.state = useState({ data: null, busy: false, error: "" });
        onWillStart(() => this.load());
    }

    async run(operation, message) {
        if (this.state.busy) return;
        this.state.busy = true;
        this.state.error = "";
        try {
            await operation();
        } catch (error) {
            this.state.error = error.data?.message || message;
        } finally {
            this.state.busy = false;
        }
    }

    load(year = this.state.data?.year || false, month = this.state.data?.month || 0) {
        return this.run(async () => {
            this.state.data = await this.orm.call(REPORT, "get_finance_dashboard", [year, month]);
        }, "Chưa tải được báo cáo tài chính.");
    }

    changeYear(event) {
        return this.load(Number(event.target.value), this.state.data.month);
    }

    changeMonth(event) {
        return this.selectMonth(Number(event.target.value));
    }

    selectMonth(month) {
        return this.load(this.state.data.year, month);
    }

    details(month = this.state.data.month, analysis = false) {
        return this.run(async () => {
            const result = await this.orm.call(REPORT, "open_finance_dashboard_details",
                [this.state.data.year, month, analysis]);
            await this.action.doAction(result);
        }, "Chưa mở được chi tiết báo cáo.");
    }

    money(value) {
        return value === null || value === undefined ? "—"
            : formatMonetary(value, { currencyId: this.state.data.currency_id });
    }

    get rows() {
        const { month, months } = this.state.data;
        return months.filter(row => row.has_data && (!month || row.month === month));
    }

    get chartMax() {
        return Math.max(1, ...this.state.data.months.flatMap(row => this.series.map(item => row[item.key] || 0)));
    }

    barHeight(value) {
        return `height: ${Math.max(0, (value || 0) / this.chartMax * 100)}%`;
    }

    chartLabel(row) {
        return [`Tháng ${row.month}`, ...this.series.map(item => `${item.label} ${this.money(row[item.key])}`)].join(", ");
    }
}

registry.category("actions").add("edu_gvnn.finance_dashboard", FinanceDashboard);
