/** @odoo-module **/
import { Component, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { formatFloat } from "@web/views/fields/formatters";

export class ReviewHighlights extends Component {
    static template = "edu_session_review.ReviewHighlights";
    static props = { ...standardFieldProps };

    setup() {
        this.root = useRef("root");
    }

    get data() { return this.props.record.data; }
    get percent() { return Math.max(0, Math.min(100, this.data.ai_review_teaching_percent || 0)); }
    get percentLabel() { return formatFloat(this.percent, { digits: [16, 1] }) + "%"; }

    openReviewTab() {
        const tab = this.root.el.closest(".o_form_renderer, .o_form_view")
            ?.querySelector('.o_notebook_headers .nav-link[name="ai_review"]');
        tab?.click();
        tab?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
}

registry.category("fields").add("edu_review_highlights", {
    component: ReviewHighlights,
    supportedTypes: ["char"],
});
