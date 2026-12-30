/** @odoo-module **/

/* Generic scanner, focus, timer and notification primitives extracted from
 * wd_barcode_lite_core.BaseBarcodePage for a standalone Community TV runtime.
 * No warehouse model or operation is referenced here. */
import { Component, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";

export class BarcodeRuntimeBase extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.barcodeInputRef = useRef("barcodeInput");
        this.state = useState({ loading: false, message: "", messageType: "info" });
        this._isDestroyed = false;
        this._messageTimer = null;
        this._pendingTimers = [];
        this._boundInput = this._onBarcodeInput.bind(this);
        this._boundKeydown = this._onBarcodeKeydown.bind(this);

        onMounted(() => {
            const input = this.barcodeInputRef.el;
            if (!input) return;
            input.addEventListener("input", this._boundInput);
            input.addEventListener("keydown", this._boundKeydown);
            this._focusBarcodeInput();
        });
        onWillUnmount(() => {
            this._isDestroyed = true;
            const input = this.barcodeInputRef.el;
            if (input) {
                input.removeEventListener("input", this._boundInput);
                input.removeEventListener("keydown", this._boundKeydown);
            }
            for (const timer of this._pendingTimers) clearTimeout(timer);
            this._pendingTimers = [];
            this._messageTimer = null;
        });
    }

    _onBarcodeInput(event) {
        const input = event.target;
        if (!input) return;
        if (event.inputType === "insertLineFeed" || /[\r\n]/.test(input.value)) {
            const value = input.value.replace(/[\r\n]/g, "").trim();
            input.value = "";
            if (value) this.onBarcodeScanned(value);
        }
    }

    _onBarcodeKeydown(event) {
        if (event.key !== "Enter") return;
        event.preventDefault();
        const input = event.target;
        const value = input?.value?.trim();
        if (input) input.value = "";
        if (value) this.onBarcodeScanned(value);
    }

    _focusBarcodeInput() {
        if (this._isDestroyed) return;
        const input = this.barcodeInputRef.el;
        if (input) {
            input.focus();
            input.value = "";
        }
    }

    showMessage(text, type = "info") {
        if (this._isDestroyed) return;
        this.state.message = text;
        this.state.messageType = type;
        this._clearSafeTimeout(this._messageTimer);
        this._messageTimer = null;
        if (type !== "danger") {
            this._messageTimer = this._safeSetTimeout(() => {
                this._messageTimer = null;
                if (!this._isDestroyed && this.state.message === text) this.state.message = "";
            }, 4000);
        }
    }

    formatError(error) {
        return error?.data?.arguments?.[0]
            || (error?.data?.message ? error.data.message.replace(/^odoo\.exceptions\.[^:]+:\s*/, "") : "")
            || error?.message || _t("Unknown error");
    }

    _safeSetTimeout(callback, delay) {
        if (this._isDestroyed) return null;
        const timer = setTimeout(() => {
            const index = this._pendingTimers.indexOf(timer);
            if (index !== -1) this._pendingTimers.splice(index, 1);
            if (!this._isDestroyed) callback();
        }, delay);
        this._pendingTimers.push(timer);
        return timer;
    }

    _clearSafeTimeout(timer) {
        if (timer === null || timer === undefined) return;
        const index = this._pendingTimers.indexOf(timer);
        if (index !== -1) this._pendingTimers.splice(index, 1);
        clearTimeout(timer);
    }
}
