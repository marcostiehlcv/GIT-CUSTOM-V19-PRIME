from odoo import models, fields, api


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    transport_document_ids = fields.One2many(
        'cv.transport.document', 'picking_id',
        string='Transport Documents', copy=False
    )
    transport_document_count = fields.Integer(
        string='Transport Documents Count',
        compute='_compute_transport_document_count',store=True
    )

    @api.depends('transport_document_ids')
    def _compute_transport_document_count(self):
        for picking in self:
            picking.transport_document_count = len(
                picking.transport_document_ids
            )

    def action_view_transport_documents(self):
        """Open the related transport documents."""
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id(
            'account_edi_efatura.action_cv_transport_document'
        )
        if self.transport_document_count == 1:
            action['res_id'] = self.transport_document_ids[0].id
            action['views'] = [(
                self.env.ref(
                    'account_edi_efatura.view_cv_transport_document_form'
                ).id,
                'form'
            )]
        else:
            action['domain'] = [('picking_id', '=', self.id)]
        return action

    def button_validate(self):
        """Create a transport document automatically when validating
        an outgoing transfer."""
        res = super().button_validate()
        for picking in self:
            if (picking.picking_type_code == 'outgoing'
                    and not picking.transport_document_ids):
                self.env['cv.transport.document'].create({
                    'picking_id': picking.id,
                    'partner_id': picking.partner_id.id,
                    'company_id': picking.company_id.id,
                })
        return res