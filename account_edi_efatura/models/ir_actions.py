from odoo import models, api

class IrActionsActWindow(models.Model):
    _inherit = 'ir.actions.act_window'

    @api.model
    def _get_action_domain(self):
        # Sobrescreve o domain da ação específica
        res = super()._get_action_domain()
        if self.env.context.get('params', {}).get('action') == 'account.action_move_out_invoice_type':
            return [('move_type', '=', 'out_invoice'), ('invoice_receipt', '=', False), ('sales_receipt', '=', False)]
        return res