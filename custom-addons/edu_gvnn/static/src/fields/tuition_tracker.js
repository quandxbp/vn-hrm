/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { MonetaryField, monetaryField } from "@web/views/fields/monetary/monetary_field";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

function useTrackerAction(component) {
    const orm = useService("orm");
    const action = useService("action");
    const state = useState({ opening: false });
    return async (method, args = []) => {
        if (state.opening || !component.props.record.resId) return;
        state.opening = true;
        try {
            const trackerId = component.props.record.data.tracker_id[0];
            const model = component.props.record.model;
            const target = await orm.call("edu.tuition.tracker.line", method, [[component.props.record.resId], ...args]);
            await action.doAction(target, {
                onClose: async () => {
                    await orm.call("edu.tuition.tracker", "action_refresh", [[trackerId]]);
                    await model.root.load();
                    model.notify();
                },
            });
        } finally {
            state.opening = false;
        }
    };
}

class TuitionMonthField extends MonetaryField {
    static template = "edu_gvnn.TuitionMonthField";
    static props = { ...MonetaryField.props, month: Number };

    setup() {
        super.setup();
        this.openTarget = useTrackerAction(this);
    }

    openMonth() {
        return this.openTarget("action_view_month", [this.props.month]);
    }
}

class TuitionPaymentButton extends Component {
    static template = "edu_gvnn.TuitionPaymentButton";
    static props = { ...standardFieldProps, actionMethod: { type: String, optional: true } };

    setup() {
        this.openTarget = useTrackerAction(this);
    }

    addPayment() {
        return this.openTarget(this.props.actionMethod || "action_new_payment");
    }

    addReceipt() {
        return this.openTarget("action_new_payment");
    }

    showDetails() {
        return this.openTarget("action_details");
    }
}

const dependencies = () => [
    { name: "tracker_id", type: "many2one", relation: "edu.tuition.tracker" },
    { name: "currency_id", type: "many2one", relation: "res.currency" },
];

registry.category("fields").add("edu_tuition_month", {
    ...monetaryField,
    component: TuitionMonthField,
    extractProps: (info) => ({ ...monetaryField.extractProps(info), month: info.options.month }),
    fieldDependencies: dependencies,
});
registry.category("fields").add("edu_tuition_payment_button", {
    component: TuitionPaymentButton,
    supportedTypes: ["boolean"],
    fieldDependencies: dependencies,
});
registry.category("fields").add("edu_tuition_detail_button", {
    component: TuitionPaymentButton,
    supportedTypes: ["boolean"],
    extractProps: () => ({ actionMethod: "action_details" }),
    fieldDependencies: dependencies,
});
registry.category("fields").add("edu_tuition_actions", {
    component: TuitionPaymentButton,
    supportedTypes: ["boolean"],
    extractProps: () => ({ actionMethod: "both" }),
    fieldDependencies: dependencies,
});
