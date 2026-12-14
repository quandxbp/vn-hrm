/** @odoo-module */

import { registry } from "@web/core/registry";
import { loadBundle } from "@web/core/assets";
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, useState } from "@odoo/owl";
import { DashboardChart } from "./chart/dashboard_chart";

const { DateTime } = luxon;

const PRIORITY_LABELS = {
    red_now: "Đỏ - liên hệ ngay",
    red: "Đỏ",
    yellow: "Vàng",
};
const PRIORITY_TONES = { red_now: "danger", red: "danger", yellow: "warning" };
const FEE_LABELS = { out: "Hết học phí", low: "Gần hết học phí" };
const money = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });

export class OwlGvnnDashboard extends Component {
    static template = "vnpt_hrm_dashboard.Dashboard";
    static components = { DashboardChart };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.notification = useService("notification");
        this.state = useState({ data: null, quickOpening: false });
        onWillStart(async () => {
            const [data] = await Promise.all([
                this.orm.call("edu.dashboard", "get_data", []),
                loadBundle("web.chartjs_lib"),
            ]);
            this.state.data = data;
        });
    }

    // ---- Hiển thị -----------------------------------------------------

    money(value) {
        return money.format(value || 0) + " đ";
    }

    priorityLabel(key) {
        return PRIORITY_LABELS[key] || key;
    }

    priorityTone(key) {
        return PRIORITY_TONES[key] || "muted";
    }

    feeLabel(key) {
        return FEE_LABELS[key] || "";
    }

    get greeting() {
        const hour = new Date().getHours();
        if (hour < 11) {
            return "Chào buổi sáng";
        }
        if (hour < 13) {
            return "Chào buổi trưa";
        }
        return hour < 18 ? "Chào buổi chiều" : "Chào buổi tối";
    }

    get firstName() {
        const name = this.state.data?.user_name;
        return name ? name.trim().split(/\s+/).pop() : "";
    }

    get todayLabel() {
        return DateTime.now().setLocale("vi").toFormat("cccc, dd/MM/yyyy");
    }

    get kpis() {
        const { data } = this.state;
        const kpis = [
            {
                key: "studying",
                label: "Học viên đang học",
                value: data.studying,
                icon: "fa-graduation-cap",
                tone: "primary",
                onClick: () => this.openAction("edu_gvnn.action_edu_student"),
            },
        ];
        if (data.finance) {
            const f = data.finance;
            kpis.push(
                {
                    key: "income",
                    label: `Tiền thu năm ${f.year}`,
                    value: this.money(f.income),
                    icon: "fa-money",
                    tone: "success",
                    onClick: () => this.openFinance("income"),
                },
                {
                    key: "cost",
                    label: `Tổng chi năm ${f.year}`,
                    value: this.money(f.cost),
                    icon: "fa-credit-card",
                    tone: "warning",
                    onClick: () => this.openFinance("cost"),
                },
                {
                    key: "flow",
                    label: "Dòng tiền sau chi",
                    value: this.money(f.cash_flow),
                    icon: "fa-line-chart",
                    tone: f.cash_flow >= 0 ? "info" : "danger",
                    onClick: () => this.openFinance("flow"),
                },
                {
                    key: "balance",
                    label: "Số dư học phí",
                    value: this.money(f.balance),
                    icon: "fa-bank",
                    tone: "primary",
                    onClick: () => this.openStudentBalances(),
                }
            );
        }
        return kpis;
    }

    get alertItems() {
        const a = this.state.data.alerts;
        const item = (key, label, count, icon, tone, filter) => ({
            key,
            label,
            count,
            icon,
            tone,
            onClick: () => this.openAlerts(label, filter),
        });
        return [
            item("red", "Ưu tiên đỏ", a.red, "fa-exclamation-circle", "danger", [["priority", "in", ["red_now", "red"]]]),
            item("absent", "Nghỉ trong tuần", a.absent, "fa-user-times", "warning", [["absent", "=", true]]),
            item("absent_3w", "Nghỉ nhiều tuần liên tiếp", a.absent_3w, "fa-calendar-times-o", "danger", [["absent_3w", "=", true]]),
            item("fee_out", "Hết học phí", a.fee_out, "fa-battery-empty", "danger", [["fee_warning", "=", "out"]]),
            item("fee_low", "Gần hết học phí", a.fee_low, "fa-battery-quarter", "warning", [["fee_warning", "=", "low"]]),
            item("suggest_stop", "Đề xuất ngưng học", a.suggest_stop, "fa-stop-circle-o", "info", [["suggest_stop", "=", true]]),
        ];
    }

    get quickLinks() {
        const links = [
            { key: "session", label: "Lịch tuần này", icon: "fa-calendar-check-o", xmlid: "edu_gvnn.action_edu_session", weekly: true },
            { key: "video", label: "Video buổi học", icon: "fa-video-camera", xmlid: "edu_gvnn.action_edu_session_video", weekly: true },
            { key: "student", label: "Học viên", icon: "fa-users", xmlid: "edu_gvnn.action_edu_student" },
            { key: "tuition", label: "Theo dõi học phí", icon: "fa-area-chart", xmlid: "edu_gvnn.action_edu_tuition_dashboard" },
        ];
        if (this.state.data.is_manager) {
            links.push(
                { key: "payroll", label: "Kỳ lương", icon: "fa-calculator", xmlid: "edu_gvnn.action_edu_payroll_dashboard" }
            );
        }
        return links;
    }

    get monthChart() {
        const months = this.state.data.finance?.months || [];
        return {
            labels: months.map((m) => m.label),
            datasets: [
                { label: "Tiền thu", values: months.map((m) => m.income), tone: "primary" },
                { label: "Tổng chi", values: months.map((m) => m.cost), tone: "warning" },
                { label: "Dòng tiền", values: months.map((m) => m.flow), tone: "success" },
            ],
        };
    }

    get hasMonthData() {
        return this.monthChart.datasets.some((ds) => ds.values.some((v) => v));
    }

    get yearChart() {
        const years = this.state.data.finance?.years || [];
        return {
            labels: years.map((y) => y.label),
            datasets: [
                { label: "Tiền thu", values: years.map((y) => y.income), tone: "primary" },
                { label: "Tổng chi", values: years.map((y) => y.cost), tone: "warning" },
                { label: "Dòng tiền", values: years.map((y) => y.flow), tone: "success" },
            ],
        };
    }

    get hasYearData() {
        return this.yearChart.datasets.some((ds) => ds.values.some((v) => v));
    }

    get alertChart() {
        const a = this.state.data.alerts;
        const rows = [
            ["Nghỉ trong tuần", a.absent, "warning"],
            ["Nghỉ nhiều tuần", a.absent_3w, "danger"],
            ["Hết học phí", a.fee_out, "danger"],
            ["Gần hết học phí", a.fee_low, "warning"],
            ["Đề xuất ngưng học", a.suggest_stop, "info"],
            ["Buổi có cảnh báo", a.session_warnings, "muted"],
        ];
        return {
            labels: rows.map((r) => r[0]),
            values: rows.map((r) => r[1]),
            tones: rows.map((r) => r[2]),
            hasData: rows.some((r) => r[1]),
        };
    }

    // ---- Hành động ----------------------------------------------------

    openAction(xmlid) {
        return this.actionService.doAction(xmlid);
    }

    async openQuickLink(link) {
        if (this.state.quickOpening) return;
        this.state.quickOpening = link.key;
        try {
            if (!link.weekly) return await this.openAction(link.xmlid);
            // Resolve today's week on each click, even if this dashboard stayed
            // open across a week boundary. Do not create or fall back to an old week.
            const today = DateTime.now().toISODate();
            const weeks = await this.orm.searchRead("edu.week", [
                ["date_from", "<=", today], ["date_to", ">=", today],
            ], ["name"], { limit: 1, order: "number desc" });
            if (!weeks.length) {
                this.notification.add("Chưa có tuần học cho hôm nay. Hãy tạo tuần trong menu Lịch học.", { type: "warning" });
                return;
            }
            return await this.actionService.doAction(link.xmlid, { additionalContext: {
                search_default_week_id: weeks[0].id,
                default_week_id: weeks[0].id,
                search_default_group_week: 0,
                search_default_group_date: 1,
            } });
        } finally {
            this.state.quickOpening = false;
        }
    }

    openFinance(kind) {
        if (!this.state.data.finance) {
            return;
        }
        const year = this.state.data.finance.year;
        const sources = {
            income: ["income"],
            cost: ["salary", "expense"],
            flow: ["income", "history", "refund", "salary", "historical_operations", "expense"],
        };
        const labels = { income: "Tiền thu", cost: "Tổng chi", flow: "Dòng tiền sau chi" };
        return this.actionService.doAction({
            name: `${labels[kind]} năm ${year}`,
            type: "ir.actions.act_window",
            res_model: "edu.report.finance",
            views: [[false, "pivot"], [false, "graph"]],
            domain: [["date", ">=", `${year}-01-01`], ["date", "<", `${year + 1}-01-01`],
                ["source", "in", sources[kind]]],
            context: { pivot_measures: [kind === "income" ? "income" : kind === "cost" ? "total_cost" : "cash_flow"] },
            target: "current",
        });
    }

    openStudentBalances() {
        return this.actionService.doAction({
            name: "Số dư học phí — Học viên đang học",
            type: "ir.actions.act_window",
            res_model: "edu.student",
            views: [[false, "list"], [false, "form"]],
            domain: [["state", "=", "studying"]],
            target: "current",
        });
    }

    openStudent(studentId) {
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "edu.student",
            res_id: studentId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openAlerts(name, filter) {
        const week = this.state.data.week;
        if (!week) { return; }
        return this.actionService.doAction({
            name: `${name} - ${week.name}`,
            type: "ir.actions.act_window",
            res_model: "edu.week.alert",
            views: [[false, "list"]],
            domain: [["week_id", "=", week.id], ...filter],
            target: "current",
        });
    }

    openSessionWarnings() {
        const week = this.state.data.week;
        if (!week) { return; }
        return this.actionService.doAction({
            name: `Buổi có cảnh báo - ${week.name}`,
            type: "ir.actions.act_window",
            res_model: "edu.session",
            views: [[false, "list"], [false, "form"]],
            domain: [["week_id", "=", week.id], ["state", "=", "done"], ["warning", "!=", "ok"]],
            target: "current",
        });
    }
}

registry.category("actions").add("owl.vnpt_hrm_dashboard", OwlGvnnDashboard);
