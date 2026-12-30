/** @odoo-module **/

function cloneJson(value) {
    if (value === undefined) return null;
    return JSON.parse(JSON.stringify(value));
}

/** FIFO with one async consumer; each item is tied to a page generation. */
export class RuntimeEventQueue {
    constructor({ limit = 20, isCurrent, process, onError }) {
        this.limit = limit;
        this.isCurrent = isCurrent;
        this.process = process;
        this.onError = onError;
        this.pending = [];
        this.running = false;
        this.closed = false;
    }

    enqueue(event) {
        if (this.closed) return Promise.resolve({ accepted: false, reason: "closed" });
        if (this.pending.length >= this.limit) {
            return Promise.resolve({ accepted: false, reason: "overflow" });
        }
        const item = { ...event, detail: cloneJson(event.detail) };
        const promise = new Promise((resolve) => { item.resolve = resolve; });
        this.pending.push(item);
        this._drain();
        return promise;
    }

    cancelStale(generation) {
        const keep = [];
        for (const item of this.pending) {
            if (item.generation === generation) keep.push(item);
            else item.resolve({ accepted: true, cancelled: true });
        }
        this.pending = keep;
    }

    close() {
        this.closed = true;
        for (const item of this.pending.splice(0)) item.resolve({ accepted: true, cancelled: true });
    }

    async _drain() {
        if (this.running || this.closed) return;
        this.running = true;
        try {
            while (!this.closed && this.pending.length) {
                const item = this.pending.shift();
                if (!this.isCurrent(item.generation, item.pageKey)) {
                    item.resolve({ accepted: true, cancelled: true });
                    continue;
                }
                try {
                    await this.process(item);
                    item.resolve({ accepted: true, completed: true });
                } catch (error) {
                    if (this.isCurrent(item.generation, item.pageKey)) this.onError(error, item);
                    item.resolve({ accepted: true, failed: true });
                }
            }
        } finally {
            this.running = false;
            if (!this.closed && this.pending.length) this._drain();
        }
    }
}
