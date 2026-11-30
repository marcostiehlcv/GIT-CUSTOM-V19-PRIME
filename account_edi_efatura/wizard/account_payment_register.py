# -*- coding: utf-8 -*-
from collections import defaultdict

import markupsafe

from odoo import Command, models, fields, api, _
from odoo.exceptions import UserError,ValidationError
from odoo.tools import frozendict, SQL

from datetime import datetime
from lxml import etree
import base64

import os
import json
import requests

from xml.etree import ElementTree as ET

from pytz import timezone, UTC

try:
    import qrcode

except ImportError:
    _logger.debug('ImportError')

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    @api.model
    def _get_move_type(self):
        """Return the move type from the active invoices or journal items."""
        context = self.env.context
        active_model = context.get('active_model')
        active_ids = context.get('active_ids') or []

        if not active_ids and context.get('active_id'):
            active_ids = [context['active_id']]

        if not active_ids:
            return False

        if active_model == 'account.move':
            moves = self.env['account.move'].browse(active_ids).exists()

        elif active_model == 'account.move.line':
            lines = self.env['account.move.line'].browse(active_ids).exists()
            moves = lines.mapped('move_id').exists()

        else:
            return False

        move_types = set(moves.mapped('move_type'))

        # Return a type only when all selected invoices have the same type.
        if len(move_types) == 1:
            return move_types.pop()

        return False
    
    dfe_receipt_type_id = fields.Many2one('efatura.domain',string='Receipt Type',domain=[('domain', '=', 'codigo_tipo_recibo_dfe')], copy=False)
    dfe_rent_asset_id = fields.Many2one('product.template',string='Asset',domain=[('categ_code', '=', 'ARENT')], copy=False)
    dfe_rent_type_contract_id = fields.Many2one('efatura.domain',string='Type of Rent Contract',domain=[('domain', '=', 'codigo_tipo_contrato_renda_dfe')], copy=False)
    dfe_rent_purpose_id = fields.Many2one('efatura.domain',string='Rent Purpose',domain=[('domain', '=', 'codigo_finalidade_renda_dfe')], copy=False)
    dfe_rent_type_id = fields.Many2one('efatura.domain',string='Type of Rent',domain=[('domain', '=', 'codigo_tipo_renda_dfe')], copy=False)
    dfe_reference_period = fields.Date(string='Reference Period', copy=False)
    move_type = fields.Selection(selection=[
            ('entry', 'Journal Entry'),
            ('out_invoice', 'Customer Invoice'),
            ('out_refund', 'Customer Credit Note'),
            ('in_invoice', 'Vendor Bill'),
            ('in_refund', 'Vendor Credit Note'),
            ('out_receipt', 'Sales Receipt'),
            ('in_receipt', 'Purchase Receipt'),
        ], string='Move Type',default=_get_move_type)
    journal_id = fields.Many2one('account.journal', store=True, readonly=False,
        compute='_compute_journal_id',
        domain="[('company_id', '=', company_id), ('type', 'in', ('bank', 'cash'))]")
    dfe_rent_fields_mandatory = fields.Boolean(string='Rent Fields Mandatory', default=False, copy=False)
        
    @api.depends('available_journal_ids')
    def _compute_journal_id(self):
        Journal = self.env['account.journal']

        for wizard in self:
            domain = [
                ('type', 'in', ('bank', 'cash')),
                ('company_id', '=', wizard.company_id.id),
                ('active', '=', True),
            ]

            if wizard.move_type == 'out_invoice':
                domain.append(('dfe_doc_type_code', '=', '4'))
            else:
                domain.append(('dfe_led_id', '=', False))

            wizard.journal_id = Journal.search(
                domain,
                order='sequence, id',
                limit=1,
            )
        
    @api.onchange('dfe_receipt_type_id')
    def _onchange_dfe_receipt_type_id(self):
        for rec in self:
            if rec.dfe_receipt_type_id:
                type_receipt = self.env['efatura.domain'].search([('id', '=', rec.dfe_receipt_type_id.id)],limit=1)
                for res in type_receipt:
                    if res.shortcut == '4':
                        rec.dfe_rent_fields_mandatory = True
                    else:
                        rec.dfe_rent_fields_mandatory = False

    def _create_payment_vals_from_batch(self, batch_result):
        batch_values = self._get_wizard_values_from_batch(batch_result)

        if batch_values['payment_type'] == 'inbound':
            partner_bank_id = self.journal_id.bank_account_id.id
        else:
            partner_bank_id = batch_result['payment_values']['partner_bank_id']

        payment_method_line = self.payment_method_line_id

        if batch_values['payment_type'] != payment_method_line.payment_type:
            payment_method_line = self.journal_id._get_available_payment_method_lines(batch_values['payment_type'])[:1]

        payment_vals = {
            'date': self.payment_date,
            'amount': batch_values['source_amount_currency'],
            'payment_type': batch_values['payment_type'],
            'partner_type': batch_values['partner_type'],
            'memo': self._get_communication(batch_result['lines']),
            'journal_id': self.journal_id.id,
            'company_id': self.company_id.id,
            'currency_id': batch_values['source_currency_id'],
            'partner_id': batch_values['partner_id'],
            'payment_method_line_id': payment_method_line.id,
            'destination_account_id': batch_result['lines'][0].account_id.id,
            'write_off_line_vals': [],
            'dfe_receipt_type_id': self.dfe_receipt_type_id.id,
            'dfe_rent_asset_id': self.dfe_rent_asset_id.id,
            'dfe_rent_type_contract_id': self.dfe_rent_type_contract_id.id,
            'dfe_rent_purpose_id': self.dfe_rent_purpose_id.id,
            'dfe_rent_type_id': self.dfe_rent_type_id.id,
            'dfe_reference_period': self.dfe_reference_period,            
        }

        # In case it is false, we don't add it to the create vals so that
        # _compute_partner_bank_id is executed at payment creation
        if partner_bank_id:
            payment_vals['partner_bank_id'] = partner_bank_id

        total_amount_values = self._get_total_amounts_to_pay([batch_result])
        total_amount = total_amount_values['amount_by_default']
        currency = self.env['res.currency'].browse(batch_values['source_currency_id'])
        if total_amount_values['epd_applied']:
            payment_vals['amount'] = total_amount

            epd_aml_values_list = []
            for aml in batch_result['lines']:
                if aml.move_id._is_eligible_for_early_payment_discount(currency, self.payment_date):
                    epd_aml_values_list.append({
                        'aml': aml,
                        'amount_currency': -aml.amount_residual_currency,
                        'balance': currency._convert(-aml.amount_residual_currency, aml.company_currency_id, self.company_id, self.payment_date),
                    })

            open_amount_currency = (batch_values['source_amount_currency'] - total_amount) * (-1 if batch_values['payment_type'] == 'outbound' else 1)
            open_balance = currency._convert(open_amount_currency, aml.company_currency_id, self.company_id, self.payment_date)
            early_payment_values = self.env['account.move']\
                ._get_invoice_counterpart_amls_for_early_payment_discount(epd_aml_values_list, open_balance)
            for aml_values_list in early_payment_values.values():
                payment_vals['write_off_line_vals'] += aml_values_list

        return payment_vals

    def _create_payment_vals_from_wizard(self, batch_result):
        if self.move_type in ('out_invoice'):
            if len(self.communication) < 10:
                raise ValidationError(_('The memo must have at least 10 characters.'))
        
        payment_vals = {
            'date': self.payment_date,
            'amount': self.amount,
            'payment_type': self.payment_type,
            'partner_type': self.partner_type,
            'memo': self.communication,
            'journal_id': self.journal_id.id,
            'company_id': self.company_id.id,
            'currency_id': self.currency_id.id,
            'partner_id': self.partner_id.id,
            'partner_bank_id': self.partner_bank_id.id,
            'payment_method_line_id': self.payment_method_line_id.id,
            'destination_account_id': self.line_ids[0].account_id.id,
            'write_off_line_vals': [],
            'dfe_receipt_type_id': self.dfe_receipt_type_id.id,
            'dfe_rent_asset_id': self.dfe_rent_asset_id.id,
            'dfe_rent_type_contract_id': self.dfe_rent_type_contract_id.id,
            'dfe_rent_purpose_id': self.dfe_rent_purpose_id.id,
            'dfe_rent_type_id': self.dfe_rent_type_id.id,
            'dfe_reference_period': self.dfe_reference_period,
        }

        if self.payment_difference_handling == 'reconcile':
            if self.early_payment_discount_mode:
                epd_aml_values_list = []
                for aml in batch_result['lines']:
                    if aml.move_id._is_eligible_for_early_payment_discount(self.currency_id, self.payment_date):
                        epd_aml_values_list.append({
                            'aml': aml,
                            'amount_currency': -aml.amount_residual_currency,
                            'balance': aml.currency_id._convert(-aml.amount_residual_currency, aml.company_currency_id, date=self.payment_date),
                        })

                open_amount_currency = self.payment_difference * (-1 if self.payment_type == 'outbound' else 1)
                open_balance = self.currency_id._convert(open_amount_currency, self.company_id.currency_id, self.company_id, self.payment_date)
                early_payment_values = self.env['account.move']._get_invoice_counterpart_amls_for_early_payment_discount(epd_aml_values_list, open_balance)
                for aml_values_list in early_payment_values.values():
                    payment_vals['write_off_line_vals'] += aml_values_list

            elif not self.currency_id.is_zero(self.payment_difference):

                if self.writeoff_is_exchange_account:
                    # Force the rate when computing the 'balance' only when the payment has a foreign currency.
                    # If not, the rate is forced during the reconciliation to put the difference directly on the
                    # exchange difference.
                    if self.currency_id != self.company_currency_id:
                        payment_vals['force_balance'] = sum(batch_result['lines'].mapped('amount_residual'))
                else:
                    if self.payment_type == 'inbound':
                        # Receive money.
                        write_off_amount_currency = self.payment_difference
                    else:  # if self.payment_type == 'outbound':
                        # Send money.
                        write_off_amount_currency = -self.payment_difference

                    payment_vals['write_off_line_vals'].append({
                        'name': self.writeoff_label,
                        'account_id': self.writeoff_account_id.id,
                        'partner_id': self.partner_id.id,
                        'currency_id': self.currency_id.id,
                        'amount_currency': write_off_amount_currency,
                        'balance': self.currency_id._convert(write_off_amount_currency, self.company_id.currency_id, self.company_id, self.payment_date),
                    })

        return payment_vals

    def pre_validate_payment(self,move):
        _logger.info("PRE VALIDATE PAYMENT:::::::::::::::::::::::::::")
        if not move.company_id.partner_id.location_id:
            raise ValidationError(_('Issuer location missing!'))
        if not move.company_id.partner_id.country_id:
            raise ValidationError(_('Issuer country missing!'))
        if not move.company_id.partner_id.nif or move.company_id.partner_id.nif == '0':
            raise ValidationError(_('Issuer TIN missing!'))
        if not move.company_id.partner_id.street:
            raise ValidationError(_('Issuer address missing!'))
        if not move.company_id.partner_id.email and not move.company_id.partner_id.phone and not move.company_id.partner_id.mobile:
            raise ValidationError(_('Issuer Contacts missing!'))

        if not move.partner_id.location_id:
            raise ValidationError(_('Customer location missing!'))
        if not move.partner_id.country_id:
            raise ValidationError(_('Customer country missing!'))
        if not move.partner_id.nif or move.partner_id.nif == '0':
            raise ValidationError(_('Customer TIN missing!'))
        if not move.partner_id.street:
            raise ValidationError(_('Customer address missing!'))
        if not move.partner_id.email and not move.partner_id.phone and not move.partner_id.mobile:
            raise ValidationError(_('Customer Contacts missing!'))
        if move.partner_id.country_id.code == 'CV':
            try:
                move.validate_nif_name()
            except Exception:
                _logger.info("ERROR VALIDATING NIF:::::::::::::::::::::::::::")

        if move.partner_id.street and len(move.partner_id.street) > 100:
            raise ValidationError(_('Customer Address has more than 100 characters!'))
        if move.partner_id.phone and len(move.partner_id.phone) > 20:
            raise ValidationError(_('Customer Phone has more than 20 digits! Please, insert only one number and remove spaces and other special characters.'))
        if move.partner_id.mobile and len(move.partner_id.mobile) > 20:
            raise ValidationError(_('Customer Mobile has more than 20 digits! Please, insert only one number and remove spaces and other special characters.'))
        if move.partner_id.website and len(move.partner_id.website) > 256:
            raise ValidationError(_('Customer Website has more than 256 characters!'))

        return True

    def action_create_payments(self):
        if self.is_register_payment_on_draft:
            self.payment_difference_handling = 'open'
        payments = self._create_payments()

        for payment in payments:
            if not payment.move_id.imported:
                if payment.move_id.move_type in ['entry'] and payment.move_id.origin_payment_id and self.move_type in ('out_invoice'):
                    efatura_data = payment.move_id.generate_efatura_data()
                    self.pre_validate_payment(payment.move_id)
                    _logger.info("WIZARD WILL CALL EXPORT RECEIPT #1:::::::::::::::::::::::::::")
                    attachment = self._export_efatura_receipt(payment.move_id.origin_payment_id)
                    edi_documents = self.env['account.efatura.document'].search([('payment_id', '=', payment.move_id.origin_payment_id.id)])
                    _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                    for doc in edi_documents:
                        _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                        doc.unlink()
                    vals = {
                        'move_id':payment.move_id.id,
                        'payment_id':payment.id,
                        'attachment_id':attachment.id,
                        'state':'to_send',
                        'error':'',
                    }
                    new_edi_document = self.env['account.efatura.document'].create(vals)
                    try:                    
                        send_efatura = payment.move_id.origin_payment_id.action_send_efatura()
                        count = 1
                    except Exception:
                        _logger.info("ERROR SENDING EFATURA:::::::::::::::::::::::::::")

        if self.env.context.get('dont_redirect_to_payments'):
            return True

        action = {
            'name': _('Payments'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.payment',
            'context': {'create': False},
        }
        if len(payments) == 1:
            action.update({
                'view_mode': 'form',
                'res_id': payments.id,
            })
        else:
            action.update({
                'view_mode': 'list,form',
                'domain': [('id', 'in', payments.ids)],
            })
        return action

    def _export_efatura_receipt(self, payment):
        def format_date(dt):
            # Format the date in the efatura standard.
            dt = dt or datetime.now()
            return dt.strftime(DEFAULT_EFATURA_DATE_FORMAT)

        def format_monetary(number, currency):
            # Format the monetary values to avoid trailing decimals (e.g. 90.85000000000001).
            rec_number = float(number)
            test_value = rec_number.is_integer()
            if test_value:
                return int(rec_number)            
            else:
                return float_repr(number, currency.decimal_places)
                
        self.ensure_one()
        # Create file content.
        template_values = {
            'record': payment,
            'format_date': format_date,
            'format_monetary': format_monetary,
        }

        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"

        template = self.env.ref('account_edi_efatura.account_receipt_efatura_export')

        rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
        xml_content += rendered_content.encode('utf-8')                

        xml_name = '%s.xml' % (payment.code_uid.replace('/', '_'))

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('wizard','') + '/static/src/dfe/'

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)

        return self.env['ir.attachment'].create({
            'name': xml_name,
            'datas': base64.encodebytes(xml_content),
            'mimetype': 'application/xml'
        })
