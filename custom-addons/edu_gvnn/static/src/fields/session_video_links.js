/** @odoo-module **/
import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { usePopover } from "@web/core/popover/popover_hook";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";
import { UrlField } from "@web/views/fields/url/url_field";
import { CopyButton } from "@web/views/fields/copy_clipboard/copy_button";

class SessionVideoCopyButton extends CopyButton {
    static template = "edu_gvnn.SessionVideoCopyButton";
}

export class SessionVideoLinkEditor extends Component {
    static template = "edu_gvnn.SessionVideoLinkEditor";
    static props = { record: Object, linkField: String, canAdd: Boolean, close: Function };
    setup() {
        const data = this.props.record.data;
        this.state = useState({ rows: [
            { number: 1, value: data[this.props.linkField] || "", draft: false },
            ...(data.recording_part_ids?.records || []).map(part => ({
                number: part.data.number, value: part.data[this.props.linkField] || "", draft: false,
            })).sort((a, b) => a.number - b.number),
        ], saving: false, error: "" });
    }
    get title() { return this.props.linkField === "google_drive_url" ? "GG Drive" : "Youtube"; }
    addPart() {
        if (!this.props.canAdd || this.state.saving) return;
        this.state.rows.push({ number: Math.max(...this.state.rows.map(r => r.number)) + 1, value: "", draft: true });
    }
    removeDraft(row) {
        if (row.draft && !this.state.saving) this.state.rows.splice(this.state.rows.indexOf(row), 1);
    }
    validUrl(value) {
        try {
            const url = new URL(value);
            const hosts = this.props.linkField === "google_drive_url"
                ? ["drive.google.com", "docs.google.com"]
                : ["youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"];
            return ["https:", "http:"].includes(url.protocol) && hosts.includes(url.hostname) &&
                !url.username && !url.password && ["", "80", "443"].includes(url.port) &&
                !/[\s\u0000-\u001f\u007f]/.test(value);
        } catch { return false; }
    }
    async apply() {
        if (this.state.saving) return;
        this.state.error = "";
        const record = this.props.record;
        if (record.data.paid || record.data.week_locked) {
            this.state.error = "Buổi học đã khóa, không thể sửa link video."; return;
        }
        const parts = record.data.recording_part_ids?.records || [];
        const values = {}, commands = [];
        for (const row of this.state.rows) {
            const value = row.value.trim();
            const part = row.number === 1 ? null : parts.find(p => p.data.number === row.number);
            const original = row.number === 1 ? record.data[this.props.linkField] : part?.data[this.props.linkField];
            if (value === (original || "")) continue;
            if (value && !this.validUrl(value)) {
                this.state.error = `Phần ${row.number}: nhập link ${this.title} hợp lệ (http hoặc https).`; return;
            }
            if (row.number === 1) values[this.props.linkField] = value || false;
            else if (part) {
                if (!value && this.props.linkField === "google_drive_url") {
                    this.state.error = `Phần ${row.number} cần có link GG Drive. Muốn xóa phần, hãy mở form buổi học.`; return;
                }
                commands.push([1, part.resId || part._virtualId, { [this.props.linkField]: value || false }]);
            } else if (value) commands.push([0, 0, { number: row.number, [this.props.linkField]: value }]);
        }
        if (this.props.linkField === "google_drive_url" && !this.state.rows[0].value.trim() &&
            this.state.rows.some(row => row.number > 1 && row.value.trim())) {
            this.state.error = "Cần nhập link GG Drive Phần 1 trước khi thêm phần bổ sung."; return;
        }
        if (commands.length) values.recording_part_ids = commands;
        if (!Object.keys(values).length) { this.props.close(); return; }
        this.state.saving = true;
        try {
            const saved = await record.update(values, { save: true });
            if (saved === false) {
                this.state.error = "Chưa lưu được. Kiểm tra các thông tin bắt buộc của dòng trước khi thử lại."; return;
            }
            this.props.close();
        } catch {
            this.state.error = "Chưa xác nhận lưu được link. Kiểm tra thông báo lỗi; tải lại buổi học trước khi thử lại nếu mất kết nối.";
        } finally { this.state.saving = false; }
    }
}

export class SessionVideoLinkDialog extends Component {
    static template = "edu_gvnn.SessionVideoLinkDialog";
    static components = { Dialog, SessionVideoLinkEditor };
    static props = { record: Object, linkField: String, canAdd: Boolean, close: Function };
}

export class SessionVideoLinksField extends X2ManyField {
    static template = "edu_gvnn.SessionVideoLinksField";
    static components = { ...X2ManyField.components, UrlField, CopyButton: SessionVideoCopyButton };
    static props = { ...X2ManyField.props, linkField: String };
    setup() {
        super.setup();
        this.ui = useService("ui"); this.dialog = useService("dialog");
        this.popover = usePopover(SessionVideoLinkEditor, { position: "bottom-start" });
    }
    get editable() {
        const data = this.props.record.data;
        return !data.paid && !data.week_locked &&
            (["list", "tree"].includes(this.env.config?.viewType) || !this.props.readonly);
    }
    get parts() { return [...this.list.records].sort((a, b) => a.data.number - b.data.number); }
    openEditor(event) {
        if (!this.editable) return;
        const props = { record: this.props.record, linkField: this.props.linkField,
            canAdd: this.props.linkField === "google_drive_url" };
        if (this.ui.isSmall) this.dialog.add(SessionVideoLinkDialog, props);
        else this.popover.open(event.currentTarget, { ...props, close: () => this.popover.close() });
    }
}
registry.category("fields").add("edu_session_video_links", {
    ...x2ManyField, component: SessionVideoLinksField,
    extractProps(fieldInfo, dynamicInfo) {
        return { ...x2ManyField.extractProps(fieldInfo, dynamicInfo), linkField: fieldInfo.options.link_field };
    },
});
