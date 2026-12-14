/** @odoo-module **/
import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class ReviewListStatus extends Component {
    static template = "edu_session_review.ReviewListStatus";
    static props = { ...standardFieldProps };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
    }

    get status() { return this.props.record.data.ai_review_list_status; }

    get metrics() { return this.props.record.data.ai_review_list_metrics || {}; }

    async openReview() {
        const record = this.props.record;
        if (!record.resId || !this.status) return;
        if ((await record.isDirty()) && !(await record.save())) return;
        const action = await this.orm.call("edu.session", "action_open_ai_review", [[record.resId]]);
        await this.action.doAction(action);
    }
}

registry.category("fields").add("edu_review_list_status", {
    component: ReviewListStatus,
    supportedTypes: ["boolean"],
});

registry.category("edu_session_tabs").add("review", {
    action: "edu_session_review.action_session_ai_review_list",
    group: "edu_gvnn.group_edu_manager",
});

class ReviewListDetails extends Component {
    static template = "edu_session_review.ReviewListDetails";
    static props = { ...standardFieldProps, kind: String };

    get details() { return this.props.record.data[this.props.name] || {}; }
}

registry.category("fields").add("edu_session_review_details", {
    component: ReviewListDetails,
    supportedTypes: ["json"],
    extractProps: ({ options }) => ({ kind: options.kind }),
});
