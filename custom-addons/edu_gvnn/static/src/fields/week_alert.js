/** @odoo-module **/
import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

class AlertPriority extends Component {
    static template = "edu_gvnn.AlertPriority";
    static props = { ...standardFieldProps };
    get priority() {
        return {
            red_now: { label: "Liên hệ ngay", tone: "urgent", icon: "fa-exclamation-circle" },
            red: { label: "Ưu tiên cao", tone: "high", icon: "fa-flag" },
            yellow: { label: "Cần theo dõi", tone: "follow", icon: "fa-clock-o" },
            ok: { label: "Ổn định", tone: "ok", icon: "fa-check-circle" },
        }[this.props.record.data[this.props.name]] || { label: "Chưa xác định", tone: "unknown", icon: "fa-question-circle" };
    }
}

class AlertReason extends Component {
    static template = "edu_gvnn.AlertReason";
    static props = { ...standardFieldProps };
    get reasons() {
        const data = this.props.record.data;
        const reasons = [];
        if (data.absent_3w) reasons.push({ key: "absence", label: `${data.absent_streak || 0} tuần chưa có giờ học`, icon: "fa-calendar-times-o", tone: "warning" });
        else if (data.absent) reasons.push({ key: "absence", label: "Chưa ghi nhận giờ học tuần này", icon: "fa-calendar-o", tone: "muted" });
        if (data.fee_warning === "out") reasons.push({ key: "fee", label: "Hết học phí", icon: "fa-credit-card", tone: "danger" });
        if (data.fee_warning === "low") reasons.push({ key: "fee", label: "Gần hết học phí", icon: "fa-credit-card", tone: "warning" });
        if (data.suggest_stop) reasons.push({ key: "stop", label: "Đề xuất ngưng học", icon: "fa-user-times", tone: "muted" });
        if (data.warning_sessions > 0) reasons.push({ key: "sessions", label: `${data.warning_sessions} buổi cần kiểm tra`, icon: "fa-flag-o", tone: "warning" });
        return reasons;
    }
}

registry.category("fields").add("edu_alert_priority", { component: AlertPriority, supportedTypes: ["selection"] });
registry.category("fields").add("edu_alert_reason", {
    component: AlertReason, supportedTypes: ["char"],
    fieldDependencies: () => [
        { name: "absent", type: "boolean" }, { name: "absent_3w", type: "boolean" },
        { name: "absent_streak", type: "integer" }, { name: "fee_warning", type: "selection" },
        { name: "suggest_stop", type: "boolean" }, { name: "warning_sessions", type: "integer" },
    ],
});
