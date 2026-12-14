/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useBus } from "@web/core/utils/hooks";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { ListController } from "@web/views/list/list_controller";
import { listView } from "@web/views/list/list_view";

const QUICK_FILTER_ICONS = {
    online: "fa-globe",
    fee_out: "fa-credit-card",
    fee_low: "fa-credit-card",
};

class StudentQuickFilters extends Component {
    static template = "edu_gvnn.StudentQuickFilters";
    static props = {};

    setup() {
        useBus(this.env.searchModel, "update", () => this.render());
    }

    get quickFilters() {
        return this.env.searchModel.getSearchItems((item) =>
            item.type === "filter" && Object.hasOwn(QUICK_FILTER_ICONS, item.name)
        ).map((item) => ({ ...item, icon: QUICK_FILTER_ICONS[item.name] }));
    }

    toggleFilter(id) {
        this.env.searchModel.toggleSearchItem(id);
    }
}

class StudentListController extends ListController {
    static template = "edu_gvnn.StudentListView";
    static components = { ...ListController.components, StudentQuickFilters };
}

class StudentKanbanController extends KanbanController {
    static template = "edu_gvnn.StudentKanbanView";
    static components = { ...KanbanController.components, StudentQuickFilters };
}

registry.category("views").add("edu_student_list", { ...listView, Controller: StudentListController });
registry.category("views").add("edu_student_kanban", { ...kanbanView, Controller: StudentKanbanController });
