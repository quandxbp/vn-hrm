/** @odoo-module **/

import { registry } from "@web/core/registry";
import { ListController } from "@web/views/list/list_controller";
import { ListRenderer } from "@web/views/list/list_renderer";
import { listView } from "@web/views/list/list_view";
import { Dropdown, DROPDOWN } from "@web/core/dropdown/dropdown";
import { MultiRecordViewButton } from "@web/views/view_button/multi_record_view_button";
import { SelectCreateDialog } from "@web/views/view_dialogs/select_create_dialog";
import { useService } from "@web/core/utils/hooks";
import { SearchModel } from "@web/search/search_model";
import { onWillStart, useState } from "@odoo/owl";

const SESSION_ACTIONS = {
    attendance: "edu_gvnn.action_edu_session",
    video: "edu_gvnn.action_edu_session_video",
};

class SessionSearchModel extends SearchModel {
    getSearchItems(predicate) {
        return super.getSearchItems((item) =>
            (item.name !== "missing_youtube" || this.globalContext.edu_session_tab === "video") &&
            (!predicate || predicate(item))
        );
    }
}

export class SessionListModel extends listView.Model {
    async _webReadGroup(config, firstGroupByName, orderBy) {
        const result = await super._webReadGroup(config, firstGroupByName, orderBy);
        if (config.resModel !== "edu.session" || firstGroupByName !== "week_id") {
            return result;
        }
        // Existing group configs take precedence in Odoo: keep manual toggles and
        // restored navigation state. __fold only controls groups not yet loaded.
        if (result.groups.every((group) => config.groups?.[group.week_id?.[0] || false])) {
            return result;
        }
        const ids = result.groups.map((group) => group.week_id?.[0]).filter(Boolean);
        const latest = ids.length ? await this.orm.searchRead(
            "edu.week", [["id", "in", ids]], ["date_from", "number"],
            { order: "date_from desc, number desc, id desc", limit: 1 }
        ) : [];
        const latestId = latest[0]?.id;
        // Applied before _loadGroupedList loads records: collapsed weeks only
        // return aggregates, avoiding hundreds of row widgets on initial load.
        for (const group of result.groups) {
            const weekId = group.week_id?.[0] || false;
            group.__fold = config.sessionWeekFolds?.[weekId] ?? (!latestId || weekId !== latestId);
        }
        return result;
    }
}

class SessionMenuViewButton extends MultiRecordViewButton {
    async onClick() {
        // Keep Odoo's selection/domain/context and view-button save pipeline.
        const dropdown = this.env[DROPDOWN];
        await super.onClick();
        dropdown?.close();
    }
}

class SessionListController extends ListController {
    static template = "edu_gvnn.SessionListView";
    static components = { ...ListController.components, Dropdown, SessionMenuViewButton };

    setup() {
        super.setup();
        this.studentDialog = useService("dialog");
        this.studentOrm = useService("orm");
        this.sessionAction = useService("action");
        this.tabState = useState({ switching: false });
        const tabs = registry.category("edu_session_tabs");
        if (tabs.contains("review")) {
            const review = tabs.get("review");
            const user = useService("user");
            onWillStart(async () => {
                if (await user.hasGroup(review.group)) {
                    this.reviewTabAction = review.action;
                }
            });
        }
    }

    get sessionTab() {
        return this.props.context.edu_session_tab;
    }

    get missingYoutubeFilter() {
        return this.sessionTab === "video"
            ? this.env.searchModel.getSearchItems((item) => item.name === "missing_youtube")[0]
            : undefined;
    }

    async toggleMissingYoutube() {
        const filter = this.missingYoutubeFilter;
        if (!filter || this.tabState.switching) {
            return;
        }
        this.tabState.switching = true;
        try {
            if (await this.model.root.leaveEditMode()) {
                this.env.searchModel.toggleSearchItem(filter.id);
            }
        } finally {
            this.tabState.switching = false;
        }
    }

    get modelParams() {
        const params = super.modelParams;
        const tabs = this.props.state?.sessionTabs;
        if (tabs) {
            params.config = {
                ...params.config,
                sessionWeekFolds: tabs.weekFolds,
                sessionMissingYoutube: tabs.missingYoutube,
            };
        }
        return params;
    }

    async switchSessionTab(tab) {
        const action = tab === "review" ? this.reviewTabAction : SESSION_ACTIONS[tab];
        if (!action || tab === this.sessionTab || this.tabState.switching) {
            return;
        }
        this.tabState.switching = true;
        try {
            if (!(await this.model.root.leaveEditMode())) {
                return;
            }

            const searchModel = this.env.searchModel;
            const searchState = searchModel.exportState();
            const missingFilter = Object.values(searchState.searchItems).find(
                (item) => item.name === "missing_youtube"
            );
            const config = this.model.config;
            let missingYoutube = config.sessionMissingYoutube;
            if (missingFilter) {
                const missingId = missingFilter.id;
                if (this.sessionTab === "video") {
                    missingYoutube = searchState.query.some((item) => item.searchItemId === missingId);
                }
                searchState.query = searchState.query.filter((item) => item.searchItemId !== missingId);
                if (tab === "video" && missingYoutube) {
                    searchState.query.push({ searchItemId: missingId });
                }
            }

            const weekFolds = { ...config.sessionWeekFolds };
            if (config.groupBy?.[0] === "week_id") {
                for (const [id, group] of Object.entries(config.groups || {})) {
                    weekFolds[id] = group.isFolded;
                }
            }
            const context = { ...searchModel.globalContext };
            delete context.edu_session_tab;
            await this.sessionAction.doAction(action, {
                additionalContext: context,
                stackPosition: "replaceCurrentAction",
                props: {
                    globalState: { searchModel: JSON.stringify(searchState) },
                    state: { sessionTabs: { weekFolds, missingYoutube } },
                },
            });
        } finally {
            this.tabState.switching = false;
        }
    }

    selectStudents() {
        this.studentDialog.add(SelectCreateDialog, {
            resModel: "edu.student",
            title: "Lọc buổi học theo học viên",
            context: { active_test: false, tree_view_ref: "edu_gvnn.view_edu_student_session_filter_tree" },
            noCreate: true,
            multiSelect: true,
            onSelected: async (ids) => {
                if (!ids.length) {
                    return;
                }
                const students = await this.studentOrm.read("edu.student", ids, ["display_name"], {
                    context: { active_test: false },
                });
                const searchModel = this.env.searchModel;
                for (const filter of searchModel.getSearchItems((item) => item.studentPickerFilter)) {
                    if (searchModel.query.some((item) => item.searchItemId === filter.id)) {
                        searchModel.deactivateGroup(filter.groupId);
                    }
                }
                this.env.searchModel.createNewFilters([{
                    studentPickerFilter: true,
                    description: "Học viên: " + students.map((student) => student.display_name).join(", "),
                    domain: JSON.stringify([["attendee_ids.student_id", "in", ids]]),
                }]);
            },
        });
    }

    get actionBarButtons() {
        return this.archInfo.headerButtons.filter(
            (button) => button.display === "always" && !this.evalViewModifier(button.invisible)
        );
    }

    get actionBarGroups() {
        const buttons = this.actionBarButtons;
        const hasClass = (button, name) => (button.className || "").split(/\s+/).includes(name);
        const isFileAction = (button) => hasClass(button, "edu_session_action_file");
        const isCopyAction = (button) => hasClass(button, "edu_session_action_copy");
        return [
            { key: "main", buttons: buttons.filter((button) => !isFileAction(button) && !isCopyAction(button)) },
            { key: "copy", label: "Sao chép lịch", icon: "fa-copy", buttons: buttons.filter(isCopyAction) },
            { key: "files", label: "Nhập / Xuất", icon: "fa-exchange", buttons: buttons.filter(isFileAction) },
        ];
    }
}

class SessionListRenderer extends ListRenderer {
    getRowClass(record) {
        const classes = super.getRowClass(record);
        // Only the Video list loads this hidden field; no extra visible column.
        return record.data.video_warning ? `${classes} edu_session_missing_video` : classes;
    }

    focusCell(column, forward = true) {
        if (column?.widget === "edu_session_video_links" && this.editedRecord &&
            !this.isCellReadonly(column, this.editedRecord)) {
            // Drive and YouTube are two occurrences of the same relation field.
            // Match the column occurrence instead of always choosing the first.
            const siblings = this.state.columns.filter((col) => col.name === column.name);
            const index = siblings.findIndex((col) => col.id === column.id);
            const cells = this.tableRef.el.querySelectorAll(
                `.o_selected_row td[name='${column.name}']`
            );
            const input = cells[index]?.querySelector("input:not(:disabled)");
            if (input) {
                this.focus(input);
                this.lastEditedCell = { column, record: this.editedRecord };
                return;
            }
        }
        return super.focusCell(column, forward);
    }

    formatAggregateValue(group, column) {
        if (["time_start", "time_end"].includes(column.name)) {
            return "";
        }
        return super.formatAggregateValue(group, column);
    }
}

registry.category("views").add("edu_session_list", {
    ...listView,
    Model: SessionListModel,
    Controller: SessionListController,
    Renderer: SessionListRenderer,
    SearchModel: SessionSearchModel,
});
