/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";

patch(FormController.prototype, {
    async setup() {
        super.setup(...arguments);
        debugger;
        if (this.model.config.resId && this.model.config.mode === "edit") {
            this.model.config.mode = "readonly"
        }
    },

    isReadOnly(){
        return this.model.config.mode == "readonly";
    },
    async onClickEditBtn() {

        const record = this.model.root;
        await record.switchMode("edit");
        record.dirty = true;
    },

    async save(params) {
        const record = this.model.root;
        let saved = false;

        if (this.props.saveRecord) {
            saved = await this.props.saveRecord(record, params);
        } else {
            saved = await record.save(params);
        }

        if (saved && this.props.onSave) {
            this.props.onSave(record, params);
        }

        if (saved) {
            await this.model.root.switchMode("readonly", false);
        }

        return saved;
    },

    async discard() {
        const record = this.model.root;
        await super.discard(...arguments);
        await record.switchMode("readonly");
    },
});
