/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class WeekOverview extends Component {
    static template = "edu_gvnn.WeekOverview";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
    }

    get data() { return this.props.record.data[this.props.name] || {}; }

    duration(minutes = 0) {
        const value = Math.round(minutes);
        return _t("%s giờ %s phút", Math.floor(value / 60), value % 60);
    }

    get cards() {
        const data = this.data;
        return [
            { key: "total", label: _t("Tổng buổi học"), icon: "fa-calendar", value: data.total || 0 },
            { key: "taught", label: _t("Đã dạy"), icon: "fa-check-circle", value: data.taught || 0 },
            { key: "cancelled", label: _t("Nghỉ buổi"), icon: "fa-calendar-times-o", value: data.cancelled || 0 },
            { key: "teacher_count", label: _t("Giáo viên"), icon: "fa-user-circle-o", value: data.teacher_count || 0 },
            { key: "present_students", label: _t("Lượt học viên có mặt"), icon: "fa-user-plus", value: data.present_students || 0 },
            { key: "absent_students", label: _t("Lượt học viên vắng"), icon: "fa-user-times", value: data.absent_students || 0 },
            { key: "minutes", label: _t("Thời gian đã dạy theo lịch"), icon: "fa-clock-o", value: this.duration(data.minutes) },
            { key: "missing_youtube", label: _t("Buổi thiếu YouTube"), icon: "fa-youtube-play", value: data.missing_youtube || 0 },
        ];
    }

    async openTeacher(teacherId) {
        const record = this.props.record;
        if (!record.resId) return;
        if ((await record.isDirty()) && !(await record.save())) return;
        const action = await this.orm.call("edu.week", "action_view_sessions", [[record.resId]], { teacher_id: teacherId });
        await this.action.doAction(action);
    }
}

registry.category("fields").add("edu_week_overview", {
    component: WeekOverview,
    supportedTypes: ["json"],
    isEmpty: () => false,
});
