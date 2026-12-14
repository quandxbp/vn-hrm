/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { usePopover } from "@web/core/popover/popover_hook";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { useInputField } from "@web/views/fields/input_field_hook";
import { formatClock, parseClock, rangeMinutes } from "./session_time_range_utils";

// Older Odoo 17 hooks always use component.props.name and ignore fieldName.
// Give each endpoint its own component so both hook versions target the right field.
export class SessionTimeInput extends Component {
    static template = "edu_gvnn.SessionTimeInput";
    static props = { record: Object, name: String, label: String, title: String };

    setup() {
        useInputField({
            getValue: () => {
                const data = this.props.record.data;
                return data.time_start || data.time_end ? formatClock(data[this.props.name]) : "";
            },
            parse: parseClock,
        });
    }
}

export class SessionTimeEditor extends Component {
    static template = "edu_gvnn.SessionTimeEditor";
    static props = { record: Object, close: Function };

    setup() {
        const data = this.props.record.data;
        const hasTime = data.time_start || data.time_end;
        this.state = useState({
            start: hasTime ? formatClock(data.time_start) : "",
            end: hasTime ? formatClock(data.time_end) : "",
            error: "", saving: false,
        });
    }

    get duration() {
        try {
            if (!this.state.start.trim() || !this.state.end.trim()) return "—";
            const start = parseClock(this.state.start), end = parseClock(this.state.end);
            return _t("%s phút", rangeMinutes(start, end)) + (end < start ? " · +1 ngày" : "");
        } catch { return "—"; }
    }

    async apply() {
        if (this.state.saving) return;
        this.state.error = "";
        let start, end;
        try {
            if (!this.state.start.trim() || !this.state.end.trim()) throw new Error();
            start = parseClock(this.state.start);
            end = parseClock(this.state.end);
        } catch {
            this.state.error = _t("Nhập đủ hai giờ theo dạng HH:mm, ví dụ 08:00 và 08:30.");
            return;
        }
        if (this.props.record.data.paid || this.props.record.data.week_locked) {
            this.state.error = _t("Buổi học đã khóa, không thể chỉnh thời gian.");
            return;
        }
        this.state.saving = true;
        try {
            await this.props.record.update({ time_start: start, time_end: end });
            this.props.close();
        } catch {
            this.state.error = _t("Chưa cập nhật được thời gian. Vui lòng thử lại.");
        } finally { this.state.saving = false; }
    }
}

export class SessionTimeDialog extends Component {
    static template = "edu_gvnn.SessionTimeDialog";
    static components = { Dialog, SessionTimeEditor };
    static props = { record: Object, close: Function };
}

export class SessionTimeRange extends Component {
    static template = "edu_gvnn.SessionTimeRange";
    static props = { ...standardFieldProps };
    static components = { SessionTimeInput };

    setup() {
        this.ui = useService("ui");
        this.dialog = useService("dialog");
        this.popover = usePopover(SessionTimeEditor, { position: "bottom-start" });
    }
    get verticalEditor() { return ["list", "tree"].includes(this.env.config?.viewType); }
    openEditor(event) {
        if (this.readonly) return;
        if (this.ui.isSmall) {
            this.dialog.add(SessionTimeDialog, { record: this.props.record });
        } else {
            this.popover.open(event.currentTarget, {
                record: this.props.record, close: () => this.popover.close(),
            });
        }
    }
    get start() { return this.props.record.data.time_start || 0; }
    get end() { return this.props.record.data.time_end || 0; }
    get hasTime() { return Boolean(this.start || this.end); }
    get readonly() { return this.props.readonly || this.props.record.data.paid || this.props.record.data.week_locked; }
    get startText() { return this.hasTime ? formatClock(this.start) : "--:--"; }
    get endText() { return this.hasTime ? formatClock(this.end) : "--:--"; }
    get nextDay() { return this.hasTime && this.end < this.start; }
    get durationText() { return _t("%s phút", rangeMinutes(this.start, this.end)); }
}

registry.category("fields").add("edu_session_time_range", {
    component: SessionTimeRange,
    supportedTypes: ["float"],
    fieldDependencies: [{ name: "time_end", type: "float" }, { name: "paid", type: "boolean" }],
    isEmpty: () => false,
});
