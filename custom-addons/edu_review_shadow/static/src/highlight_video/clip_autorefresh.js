/** @odoo-module **/

import { Component, onWillUnmount, useEffect } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

const INTERVAL = 15000;
const MAX_ROUNDS = 60; // 15 minutes; a longer cut is still shown after the next manual reload.

/** Reloads the form while a highlight clip is being cut, so its download button appears when ready. */
export class ClipAutoRefresh extends Component {
    static template = "edu_review_shadow.ClipAutoRefresh";
    static props = { ...standardFieldProps };

    setup() {
        this.rounds = 0;
        useEffect(
            (pending) => {
                this.stop();
                if (pending && this.rounds < MAX_ROUNDS) {
                    this.timer = setTimeout(() => this.refresh(), INTERVAL);
                }
                return () => this.stop();
            },
            () => [this.props.record.data[this.props.name]]
        );
        onWillUnmount(() => this.stop());
    }

    stop() {
        clearTimeout(this.timer);
        this.timer = null;
    }

    async refresh() {
        this.timer = null;
        this.rounds++;
        const root = this.props.record.model.root;
        // Never throw away what the manager is typing: wait for the next round instead.
        if (root.dirty || root.isNew) {
            if (this.rounds < MAX_ROUNDS) {
                this.timer = setTimeout(() => this.refresh(), INTERVAL);
            }
            return;
        }
        await root.load();
        if (this.props.record.data[this.props.name] && this.rounds < MAX_ROUNDS && !this.timer) {
            this.timer = setTimeout(() => this.refresh(), INTERVAL);
        }
    }

    get expired() {
        return this.rounds >= MAX_ROUNDS;
    }
}

registry.category("fields").add("edu_clip_autorefresh", {
    component: ClipAutoRefresh,
    supportedTypes: ["boolean"],
});
