/** @odoo-module **/

import { Component, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class BarcodeRuntimeBase extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.rootRef = useRef("runtimeRoot");
        this.ui = useState({ loading: true, message: "", messageType: "info" });
        this.isMounted = false;
        this.isDestroyed = false;
        this._timers = new Set();
        onMounted(() => { this.isMounted = true; });
        onWillUnmount(() => {
            this.isDestroyed = true;
            this.isMounted = false;
            for (const timer of this._timers) clearTimeout(timer);
            this._timers.clear();
        });
    }

    safeTimeout(callback, delay) {
        if (this.isDestroyed) return null;
        const timer = setTimeout(() => {
            this._timers.delete(timer);
            if (!this.isDestroyed) callback();
        }, delay);
        this._timers.add(timer);
        return timer;
    }
}
