# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, _
from odoo.tools import float_repr

from datetime import datetime

import base64


DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

def luhn_checksum(value):
    def digits_of(n):
        return [int(d) for d in str(n)]

    digits = digits_of(value)
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    checksum = 0
    checksum += sum(odd_digits)
    for d in even_digits:
        checksum += sum(digits_of(d * 2))
    return checksum % 10

def calculate_luhn(number):
    """
    Calculates digit by applying luhn algorithm to parameter number
    """
    digits = luhn_checksum(int(number) * 10)
    if digits == 0:
        return digits
    else:
        return 10 - digits

class AccountEfaturaDocument(models.Model):
    _name = 'account.efatura.document'
    _description = 'Electronic Document for an account.move'

    # == Stored fields ==
    move_id = fields.Many2one('account.move')
    stock_picking_id = fields.Many2one('stock.picking')
    attachment_id = fields.Many2one('ir.attachment', help='The file generated when the invoice is posted.')
    state = fields.Selection([('to_send', 'To Send'), ('sent', 'Sent'), ('to_cancel', 'To Cancel'), ('cancelled', 'Cancelled')])
    error = fields.Html(help='The text of the last error that happened during Electronic Invoice operation.')
    # == Not stored fields ==
    name = fields.Char(related='attachment_id.name')
    payment_id = fields.Many2one('account.payment')
    efatura_content = fields.Binary(compute='_compute_efatura_content', compute_sudo=True)
    transport_document_id = fields.Many2one('cv.transport.document')

    @api.depends('move_id', 'error', 'state')
    def _compute_efatura_content(self):
        for doc in self:
            res = b''
            if doc.state in ('to_send', 'to_cancel'):
                if doc.move_id:
                    res = base64.b64encode(doc._get_invoice_efatura_content(doc.move_id))
                elif doc.stock_picking_id:
                    res = base64.b64encode(doc._get_document_efatura_content(doc.stock_picking_id))
            
            doc.efatura_content = res

    def _get_invoice_efatura_content(self,move):
        if move.move_type == 'entry' and move.origin_payment_id:
            template_values = self._prepare_receipt_efatura_export_values(move.origin_payment_id)
        else:
            template_values = self._prepare_efatura_export_values(move)

        content = b"<?xml version='1.0' encoding='UTF-8'?>"
        if move.move_type == 'out_invoice' and not move.invoice_receipt:
            if move.debit_origin_id:
                template = self.env.ref('account_edi_efatura.account_debit_note_efatura_export')
            else:
                template = self.env.ref('account_edi_efatura.account_invoice_efatura_export')
        elif move.move_type == 'out_invoice' and move.invoice_receipt:
            template = self.env.ref('account_edi_efatura.account_invoice_receipt_efatura_export')
        elif move.move_type == 'out_refund':
            template = self.env.ref('account_edi_efatura.account_credit_note_efatura_export')
        elif move.move_type == 'out_receipt' and move.sales_receipt:
            template = self.env.ref('account_edi_efatura.account_sales_receipt_efatura_export')
        elif move.move_type in ['entry'] and move.origin_payment_id:
            template = self.env.ref('account_edi_efatura.account_receipt_efatura_export')

        rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
        content += rendered_content.encode('utf-8')                
            
        return content

    def _get_document_efatura_content(self,move):
        
        template_values = self._prepare_document_efatura_export_values(move)

        content = b"<?xml version='1.0' encoding='UTF-8'?>"
        template = self.env.ref('account_edi_efatura.transport_document_efatura_export')

        rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
        content += rendered_content.encode('utf-8')                
            
        return content

    def _prepare_efatura_export_values(self, invoice):
        #print("PREPARE INVOICE VALUES::::::::::::::::::::::::::::::: ",invoice)

        def format_date(dt):
            # Format the date in the Factur-x standard.
            dt = dt or datetime.now()
            return dt.strftime(DEFAULT_EFATURA_DATE_FORMAT)

        def format_monetary(number, currency):
            #print("FORMAT MONETARY:::::::::::::::::::::::::::::: ",number)
            # Format the monetary values to avoid trailing decimals (e.g. 90.85000000000001).
            return float_repr(number, currency.decimal_places)

        self.ensure_one()
        # Create file content.
        template_values = {
            'record': invoice,
            'format_date': format_date,
            'format_monetary': format_monetary,
            'invoice_line_values': [],
        }

        # Tax lines.
        aggregated_taxes_details = {line.tax_line_id.id: {
            'line': line,
            'tax_amount': -line.amount_currency if line.currency_id else -line.balance,
            'tax_base_amount': 0.0,
        } for line in invoice.line_ids.filtered('tax_line_id')}

        # Invoice lines.
        for i, line in enumerate(invoice.invoice_line_ids.filtered(lambda l: not l.display_type)):
            price_unit_with_discount = line.price_unit * (1 - (line.discount / 100.0))
            taxes_res = line.tax_ids.compute_all(
                price_unit_with_discount,
                currency=line.currency_id,
                quantity=line.quantity,
                product=line.product_id,
                partner=invoice.partner_id,
                is_refund=line.move_id.move_type in ('in_refund', 'out_refund'),
            )

            line_template_values = {
                'line': line,
                'index': i + 1,
                'tax_details': [],
                'net_price_subtotal': taxes_res['total_excluded'],
            }

            for tax_res in taxes_res['taxes']:
                tax = self.env['account.tax'].browse(tax_res['id'])
                line_template_values['tax_details'].append({
                    'tax': tax,
                    'tax_amount': tax_res['amount'],
                    'tax_base_amount': tax_res['base'],
                })

                if tax.id in aggregated_taxes_details:
                    aggregated_taxes_details[tax.id]['tax_base_amount'] += tax_res['base']

            template_values['invoice_line_values'].append(line_template_values)

        template_values['tax_details'] = list(aggregated_taxes_details.values())

        return template_values

    def _prepare_receipt_efatura_export_values(self, payment):
        def format_date(dt):
            # Format the date in the Factur-x standard.
            dt = dt or datetime.now()
            return dt.strftime(DEFAULT_EFATURA_DATE_FORMAT)

        def format_monetary(number, currency):
            # Format the monetary values to avoid trailing decimals (e.g. 90.85000000000001).
            return float_repr(number, currency.decimal_places)

        self.ensure_one()
        # Create file content.
        template_values = {
            'record': payment,
            'format_date': format_date,
            'format_monetary': format_monetary,
        }

        return template_values

    def _prepare_document_efatura_export_values(self, document):
        def format_date(dt):
            # Format the date in the Factur-x standard.
            dt = dt or datetime.now()
            return dt.strftime(DEFAULT_EFATURA_DATE_FORMAT)

        def format_monetary(number, currency):
            # Format the monetary values to avoid trailing decimals (e.g. 90.85000000000001).
            return float_repr(number, currency.decimal_places)

        self.ensure_one()
        # Create file content.
        template_values = {
            'record': document,
            'format_date': format_date,
            'format_monetary': format_monetary,
        }

        return template_values

    def action_export_xml(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url':  '/web/content/account.efatura.document/%s/efatura_content/%s' %(self.id,self.name)
        }