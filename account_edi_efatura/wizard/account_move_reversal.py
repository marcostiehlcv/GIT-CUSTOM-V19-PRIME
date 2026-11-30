# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.tools.translate import _
from odoo.exceptions import ValidationError

import logging
_logger = logging.getLogger(__name__)

class AccountMoveReversal(models.TransientModel):
    """
    Account move reversal wizard, it cancel an account move by reversing it.
    """
    _inherit = 'account.move.reversal'

    @api.depends('move_ids', 'is_return_note')
    def _compute_journal_id(self):
        context = self.env.context
        company_id = self.env.company.id
        print("DEFAULT COMPUTE JOURNAL CONTEXT:::::::::::::::::::::::::::::::::::::::::::::::")
        print(context)
        for record in self:
            if 'active_id' in context or 'active_ids' in context:
                if 'active_id' in context:
                    active_id = context['active_id']
                else:
                    if 'active_ids' in context:
                        active_id = context['active_ids'][0]
                invoice = self.env['account.move'].browse(active_id)

                # The wizard field is the primary source.
                is_return_note = record.is_return_note

                # During record initialization, the field may not yet contain
                # the default value. In that case, use the action context.
                if not is_return_note:
                    is_return_note = self.env.context.get(
                        'default_is_return_note',
                        False,
                    )

                print("IS RETURN NOTE ::::::::::::::::::::::::::::::::::::: - ",is_return_note)
            
                if (invoice.move_type == 'out_invoice' or invoice.move_type == 'out_refund') and not is_return_note:
                    print("#1 :::::::::::::::::::::::::::::::::::::")
                    journal = self.env['account.journal'].search([('dfe_doc_type_code','=','5')],order='sequence',limit=1)
                    record.journal_id = journal
                elif (invoice.move_type == 'out_invoice' or invoice.move_type == 'out_refund') and is_return_note:
                    print("#2 :::::::::::::::::::::::::::::::::::::")
                    journal = self.env['account.journal'].search([('dfe_doc_type_code','=','8')],order='sequence',limit=1)
                    record.journal_id = journal
                else:
                    print("#3 :::::::::::::::::::::::::::::::::::::")
                    journals = record.move_ids.journal_id.filtered(lambda x: x.active)
                    record.journal_id = journals[0] if journals else None


    #journal_id = fields.Many2one('account.journal', string='Use Specific Journal', help='If empty, uses the journal of the journal entry to be reversed.', check_company=True, default=_default_journal)
    reason_id = fields.Many2one('efatura.domain',string='Reversal Reason',domain=[('domain', '=', 'razao_emissao_dfe')])
    is_old_document = fields.Boolean(string='Old Document?',default=False)

    is_return_note = fields.Boolean(
        string='Return Note',
        default=False,
        help='Create the reversal as an electronic return note (DVE).',
    )
    
    def _prepare_default_reversal(self, move):
        if self.move_type in ('out_invoice','out_refund'):
            if len(self.reason) < 10:
                raise ValidationError(_('Reversal Reason must have at least 10 characters.'))
        reverse_date = self.date
        mixed_payment_term = move.invoice_payment_term_id.id if move.invoice_payment_term_id.early_pay_discount_computation == 'mixed' else None
        lang = move.partner_id.lang or self.env.lang
        return {
            'ref': self.with_context(lang=lang).env._('Reversal of: %(move_name)s, %(reason)s', move_name=move.name, reason=self.reason)
                   if self.reason
                   else self.with_context(lang=lang).env._('Reversal of: %s', move.name),
            'date': reverse_date,
            'invoice_date_due': reverse_date,
            'invoice_date': move.is_invoice(include_receipts=True) and (self.date or move.date) or False,
            'journal_id': self.journal_id.id,
            'dfe_reason_id': self.reason_id and self.reason_id.id,
            'dfe_issue_reason': self.reason,
            'invoice_payment_term_id': mixed_payment_term,
            'is_old_document': self.is_old_document,
            'invoice_user_id': move.invoice_user_id.id,
            'auto_post': 'at_date' if reverse_date > fields.Date.context_today(self) else 'no',
        }

    def reverse_moves(self, is_modify=False):
        self.ensure_one()

        if self.is_return_note:
            return super(
                AccountMoveReversal,
                self.with_context(
                    create_return_note=True,
                ),
            ).reverse_moves(is_modify)

        return super().reverse_moves(is_modify)