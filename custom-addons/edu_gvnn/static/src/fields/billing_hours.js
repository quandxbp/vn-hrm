/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { usePopover } from "@web/core/popover/popover_hook";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { FloatField, floatField } from "@web/views/fields/float/float_field";
import { formatMonetary } from "@web/views/fields/formatters";

const reasonFieldFor = (hoursField) => hoursField === "student_hours"
    ? "student_hours_adjustment_reason"
    : "billing_adjustment_reason";

const editorTitleFor = (hoursField) => hoursField === "student_hours"
    ? _t("Điều chỉnh giờ học viên")
    : _t("Điều chỉnh giờ giáo viên");

class BillingHoursEditor extends Component {
    static template = "edu_gvnn.BillingHoursEditor";
    static props = { record: Object, hoursField: String, draft: Boolean, showAmount: Boolean, close: Function };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            hours: String(this.props.record.data[this.props.hoursField] || 0).replace(".", ","),
            reason: "", error: "", saving: false,
        });
    }

    get title() {
        return editorTitleFor(this.props.hoursField);
    }

    get student() {
        return this.props.hoursField === "student_hours";
    }

    get factorLabel() {
        return this.student ? _t("Hệ số giờ học viên") : _t("Hệ số giờ giáo viên");
    }

    get reasonLabel() {
        return this.student ? _t("Lý do sửa Giờ học viên") : _t("Lý do điều chỉnh");
    }

    get forecastLabel() {
        if (this.student) return _t("Học phí dự kiến mỗi học viên có mặt");
        return this.props.record.data.state === "planned"
            ? _t("Tiền dự kiến khi xác nhận đã dạy") : _t("Tiền trả giáo viên dự kiến");
    }

    get parsedHours() {
        const input = this.state.hours.trim();
        const hours = Number(input.replace(",", "."));
        return /^(?:\d+(?:[.,]\d+)?|[.,]\d+)$/.test(input) && Number.isFinite(hours) ? hours : null;
    }

    get previewAmount() {
        const data = this.props.record.data;
        const hours = this.parsedHours;
        if (hours === null) return "—";
        return formatMonetary(hours * (data[this.props.hoursField + "_preview_rate"] || 0), {
            currencyId: data.currency_id?.[0],
        });
    }

    async save() {
        if (this.state.saving) return;
        const hours = this.parsedHours;
        const reason = this.state.reason.trim();
        const { record, hoursField } = this.props;
        if (hours === null) {
            this.state.error = _t("Nhập số giờ không âm, ví dụ 0,5.");
            return;
        }
        if (hours === Number(record.data[hoursField] || 0)) {
            this.props.close();
            return;
        }
        if (record.data.paid || record.data.week_locked) {
            this.state.error = _t("Buổi học đã khóa, không thể điều chỉnh giờ.");
            return;
        }
        const values = { [hoursField]: hours };
        if (reason) {
            values[reasonFieldFor(hoursField)] = reason;
        }
        this.state.saving = true;
        this.state.error = "";
        try {
            if (await record.isDirty()) {
                // Preserve edits already in the inline row and let the list save them together.
                await record.update(values);
            } else {
                await this.orm.write(record.resModel, [record.resId], values, { context: record.context });
                try {
                    await record.load();
                } catch {
                    this.notification.add(_t("Đã lưu thay đổi. Tải lại danh sách để xem số liệu mới."), { type: "warning" });
                }
            }
            this.props.close();
        } catch (error) {
            this.state.error = error.data?.message || _t("Chưa lưu được thay đổi số giờ.");
        } finally {
            this.state.saving = false;
        }
    }
}

class BillingHoursField extends FloatField {
    static template = "edu_gvnn.BillingHoursField";
    static props = { ...FloatField.props, amountField: { type: String, optional: true },
        baseField: { type: String, optional: true }, hoursEditor: { type: Boolean, optional: true } };

    setup() {
        super.setup();
        this.popover = usePopover(BillingHoursEditor, { position: "bottom-start" });
    }

    get showHoursEditor() {
        return this.props.hoursEditor && !this.props.record.isNew;
    }

    get editorTitle() {
        return editorTitleFor(this.props.name);
    }

    get locked() {
        return this.props.record.data.paid || this.props.record.data.week_locked;
    }

    async openHoursEditor(event) {
        if (this.locked) return;
        const anchor = event.currentTarget;
        const record = this.props.record;
        const draft = await record.isDirty();
        if (!anchor.isConnected || this.locked) return;
        this.popover.open(anchor, {
            record,
            hoursField: this.props.name,
            draft,
            showAmount: Boolean(this.props.amountField),
            close: () => this.popover.close(),
        });
    }

    get adjusted() {
        const data = this.props.record.data;
        return this.props.baseField && Math.abs(Number(data[this.props.name] || 0) -
            Number(data[this.props.baseField] || 0)) >= 0.00005;
    }

    get baselineTitle() {
        if (!this.props.baseField) return "";
        const data = this.props.record.data;
        const value = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 4 })
            .format(Number(data[this.props.baseField] || 0));
        const reason = data[reasonFieldFor(this.props.name)];
        return `Ban đầu: ${value}${reason ? ` · ${reason}` : ""}`;
    }

    get amountText() {
        const amount = this.props.record.data[this.props.amountField];
        return amount === undefined ? "" : formatMonetary(Number(amount || 0), {
            currencyId: this.props.record.data.currency_id?.[0],
        });
    }

    get amountLabel() {
        return this.props.amountField === "teacher_amount"
            ? _t("Tiền trả giáo viên của buổi học")
            : _t("Tiền thu mỗi học viên có mặt");
    }
}

registry.category("fields").add("edu_billing_hours", {
    ...floatField,
    component: BillingHoursField,
    extractProps: (info) => ({ ...floatField.extractProps(info), amountField: info.options.amount_field,
        baseField: info.options.base_field, hoursEditor: Boolean(info.options.hours_editor || info.options.teacher_editor) }),
    fieldDependencies: ({ options }) => {
        const { amount_field: amountField, base_field: baseField } = options;
        const hoursField = baseField?.replace(/_base$/, "");
        return [
            ...(amountField ? [{ name: amountField, type: "monetary" },
                { name: "currency_id", type: "many2one", relation: "res.currency" }] : []),
            ...(amountField && (options.hours_editor || options.teacher_editor)
                ? [{ name: hoursField + "_preview_rate", type: "monetary" }] : []),
            ...(baseField ? [{ name: baseField, type: "float" },
                { name: reasonFieldFor(hoursField), type: "text" }] : []),
        ];
    },
});
