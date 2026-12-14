/** @odoo-module **/

import { Component, useRef, useState } from "@odoo/owl";
import { AutoComplete } from "@web/core/autocomplete/autocomplete";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { StaticList } from "@web/model/relational_model/static_list";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";

function searchableName(value) {
    return value.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "")
        .replace(/đ/g, "d").trim().replace(/\s+/g, " ");
}

class PayrollStudentAutoComplete extends AutoComplete {
    get targetDropdown() {
        return this.inputRef.el.closest(".edu_payroll_student_search_box");
    }

    get dropdownOptions() {
        return { ...super.dropdownOptions, position: "bottom-fit", margin: 6 };
    }
}

class PayrollSessionsField extends X2ManyField {
    static template = "edu_gvnn.PayrollSessionsField";
    static components = { ...X2ManyField.components, AutoComplete: PayrollStudentAutoComplete };

    setup() {
        this.filter = useState({ selected: null, list: null, loading: false, error: false });
        this.orm = useService("orm");
        this.studentSearch = useRef("studentSearch");
        this.studentSources = [{
            optionTemplate: "edu_gvnn.PayrollStudentOption",
            options: (query) => this.getStudentOptions(query),
        }];
        this.selectionRequest = 0;
        super.setup();
    }

    get list() {
        return this.filter.list || super.list;
    }

    clearFilter() {
        this.selectionRequest++;
        Object.assign(this.filter, { selected: null, list: null, loading: false, error: false });
        this.studentSearch.el?.querySelector("input")?.focus();
    }

    async getStudentOptions(query) {
        const source = super.list;
        if (!this.studentRoster || this.rosterSource !== source) {
            this.rosterSource = source;
            this.studentRoster = this.loadStudentRoster(source);
        }
        try {
            const term = searchableName(query);
            const roster = await this.studentRoster;
            const matching = roster.filter((student) => student.names.some((name) => name.includes(term))).slice(0, 50);
            return matching.length ? matching : [{ label: "Không tìm thấy học viên", unselectable: true }];
        } catch {
            if (this.rosterSource === source) {
                this.studentRoster = null;
            }
            return [{ label: "Không tải được danh sách. Hãy thử lại.", unselectable: true }];
        }
    }

    async loadStudentRoster(source) {
        const ids = source.currentIds;
        const rows = ids.length ? await this.orm.read(source.resModel, ids, ["student_badge_data"]) : [];
        const roster = new Map();
        for (const row of rows) {
            for (const student of row.student_badge_data || []) {
                if (!roster.has(student.id)) {
                    const names = [...new Set([student.name, student.english].filter(Boolean))];
                    roster.set(student.id, {
                        label: names.join(" · "),
                        primaryName: names[0],
                        secondaryName: names[1],
                        names: names.map(searchableName),
                        sessionIds: new Set(),
                    });
                }
                roster.get(student.id).sessionIds.add(row.id);
            }
        }
        return [...roster.values()].sort((a, b) => a.label.localeCompare(b.label, "vi"));
    }

    async selectStudent(student) {
        const request = ++this.selectionRequest;
        const source = super.list;
        this.filter.loading = true;
        this.filter.error = false;
        try {
            const resIds = source.currentIds.filter((id) => student.sessionIds.has(id));
            // Keep the filter in a separate read-only list so the parent relation stays intact.
            const list = new StaticList(source.model, { ...source.config, resIds, offset: 0 }, [], {
                parent: this.props.record,
            });
            await list.load({ offset: 0 });
            if (request === this.selectionRequest) {
                Object.assign(this.filter, { selected: student, list });
            }
        } catch {
            if (request === this.selectionRequest) {
                this.filter.error = true;
            }
        } finally {
            if (request === this.selectionRequest) {
                this.filter.loading = false;
            }
        }
    }
}

class PayrollWeekField extends Component {
    static template = "edu_gvnn.PayrollWeekField";
    static props = { ...standardFieldProps };

    get week() {
        const value = this.props.record.data[this.props.name];
        if (!value) return false;
        const label = value[1] || "";
        const split = label.indexOf(" (");
        return {
            title: split < 0 ? label : label.slice(0, split),
            dates: split < 0 ? "" : label.slice(split + 2).replace(/\)$/, ""),
            color: Number(label.match(/\d+/)?.[0] || value[0]) % 6,
        };
    }
}

class PayrollAttendanceField extends Component {
    static template = "edu_gvnn.PayrollAttendanceField";
    static props = { ...standardFieldProps };

    get students() {
        return this.props.record.data[this.props.name] || [];
    }
}

class PayrollVideoLinksField extends Component {
    static template = "edu_gvnn.PayrollVideoLinksField";
    static props = { ...standardFieldProps };

    get sources() {
        const links = this.props.record.data[this.props.name] || {};
        return [
            { label: "GG Drive", parts: links.drive || [] },
            { label: "YouTube", parts: links.youtube || [] },
        ];
    }
}

registry.category("fields").add("edu_payroll_video_links", {
    component: PayrollVideoLinksField,
    supportedTypes: ["json"],
});
registry.category("fields").add("edu_payroll_week", {
    component: PayrollWeekField,
    supportedTypes: ["many2one"],
});
registry.category("fields").add("edu_payroll_attendance", {
    component: PayrollAttendanceField,
    supportedTypes: ["json"],
});
registry.category("fields").add("edu_payroll_sessions", {
    ...x2ManyField,
    component: PayrollSessionsField,
    supportedTypes: ["many2many"],
});
