/** @odoo-module **/

import { Component } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { registry } from "@web/core/registry";
import { ViewButton } from "@web/views/view_button/view_button";

class PayrollReconciliation extends Component {
    static template = "edu_gvnn.PayrollReconciliation";
    static components = { Dropdown, ViewButton };
    static props = { record: Object, readonly: Boolean };
}

registry.category("view_widgets").add("edu_payroll_reconciliation", {
    component: PayrollReconciliation,
});
