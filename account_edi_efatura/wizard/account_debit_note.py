# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.tools.translate import _
from odoo.exceptions import ValidationError


class AccountDebitNote(models.TransientModel):
    _inherit = 'account.debit.note'

    @api.model
    def _default_journal(self):
        context = self.env.context
        company_id = self.env.company.id
        journal,journals_list = {},[]
        if 'active_id' in context or 'active_ids' in context:
            if 'active_id' in context:
                active_id = context['active_id']
            else:
                if 'active_ids' in context:
                    active_id = context['active_ids'][0]
        
            invoice = self.env['account.move'].browse(active_id)
            if invoice.move_type == 'out_invoice' or invoice.move_type == 'out_refund':
                self.env.cr.execute("""select id from account_journal where dfe_doc_type_code = '6' and company_id=%s order by sequence limit 1"""%(company_id))
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        journals_list.append(res[0])
            else:
                self.env.cr.execute("""select id from account_journal where dfe_led_id is null and company_id=%s and type='purchase' order by sequence limit 1"""%(company_id))
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        journals_list.append(res[0])
            journal = self.env['account.journal'].search([('id', 'in', journals_list)])
            if journal:
                return journal
        return self.env['account.journal']


    journal_id = fields.Many2one('account.journal', string='Use Specific Journal',
                                 help='If empty, uses the journal of the journal entry to be debited.',default=_default_journal)
                                 
    reason_id = fields.Many2one('efatura.domain',string='Reversal Reason',domain=[('domain', '=', 'razao_emissao_dfe')])
    is_old_document = fields.Boolean(string='Old Document?',default=False)

    def _prepare_default_values(self, move):
        if self.move_type in ('out_invoice','out_refund'):
            if len(self.reason) < 10:
                raise ValidationError(_('Reason must have at least 10 characters.'))
        if move.move_type in ('in_refund', 'out_refund'):
            type = 'in_invoice' if move.move_type == 'in_refund' else 'out_invoice'
        else:
            type = move.move_type
        default_values = {
                'ref': '%s, %s' % (move.name, self.reason) if self.reason else move.name,
                'date': self.date or move.date,
                'invoice_date': move.is_invoice(include_receipts=True) and (self.date or move.date) or False,
                'journal_id': self.journal_id and self.journal_id.id or move.journal_id.id,
                'invoice_payment_term_id': None,
                'debit_origin_id': move.id,
                'dfe_reason_id': self.reason_id and self.reason_id.id,
                'dfe_issue_reason': self.reason,
                'is_old_document': self.is_old_document,
                'move_type': type,
            }
        if not self.copy_lines or move.move_type in [('in_refund', 'out_refund')]:
            default_values['line_ids'] = [(5, 0, 0)]
        return default_values
