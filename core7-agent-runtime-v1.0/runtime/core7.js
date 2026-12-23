const fs = require('fs');
const MAX_HISTORY = 50;

class Core7JsRuntime {
    constructor(initialData = {}, extTools = {}) {
        this.memory = { ...initialData };
        this.extTools = { ...extTools };
        this.history = [];
        this.branches = {};
    }

    evalSimple(expr) {
        let e = expr.trim().replace(/@ext\.([a-zA-Z0-9_]+)\(([^)]*)\)/g, (_, fn, arg) => {
            const val = this.memory[arg.trim()] !== undefined ? this.memory[arg.trim()] : Number(arg);
            return this.extTools[fn] ? this.extTools[fn](val) : 0;
        });
        const fn = new Function(...Object.keys(this.memory), `return (${e});`);
        return fn(...Object.values(this.memory));
    }

    run(script) {
        const rawLines = script.split('\n').map(l => l.trim()).filter(Boolean);
        const lines = [];
        let order = [];
        for (const l of rawLines) {
            if (/^#\d+-\d+:$/.test(l)) continue;
            if (/^#\d+(,\d+)*$/.test(l)) {
                order = l.slice(1).split(',').map(x => parseInt(x.trim(), 10) - 1);
                continue;
            }
            lines.push(l);
        }
        if (order.length > 0 && order.length !== lines.length) {
            throw new Error(`QueueMismatchError: написано ${lines.length} команд, а в очереди # указано ${order.length}!`);
        }
        if (order.length === 0) order = lines.map((_, i) => i);

        for (const idx of order) {
            let line = lines[idx];
            const mBranch = line.match(/^&(\d+):\s*(.*)$/);
            if (mBranch) {
                if (!this.branches[mBranch[1]]) this.branches[mBranch[1]] = { ...this.memory };
                line = mBranch[2].trim();
            }
            const mWeight = line.match(/^([><])(\d+):\s*(.*)$/);
            if (mWeight) line = mWeight[3].trim();

            const mTime = line.match(/^~(\d+)d$/);
            if (mTime) {
                const steps = Number(mTime[1]);
                if (steps > MAX_HISTORY) throw new Error(`HistoryLimitError: лимит ${MAX_HISTORY}`);
                const target = Math.max(0, this.history.length - steps);
                this.memory = { ...this.history[target] };
                this.history = this.history.slice(0, target);
                continue;
            }
            if (this.history.length >= MAX_HISTORY) this.history.shift();
            this.history.push({ ...this.memory });

            const mMerge = line.match(/^\^(\d+)m$/);
            if (mMerge && this.branches[mMerge[1]]) {
                this.memory = { ...this.branches[mMerge[1]], ...this.memory };
                continue;
            }
            if (line.startsWith('print(')) continue;
            const eq = line.indexOf('=');
            if (eq !== -1) {
                this.memory[line.slice(0, eq).trim()] = this.evalSimple(line.slice(eq + 1));
            }
        }
        return this.memory;
    }
}
module.exports = { Core7JsRuntime };
