# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, tools, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT, float_repr
from odoo.exceptions import UserError
from odoo.exceptions import AccessError, MissingError, ValidationError

from datetime import datetime, date
from lxml import etree
# from PyPDF2 import PdfFileReader
import base64
import io
# import zipfile

# from dateutil.relativedelta import relativedelta
# import time
import os
# from odoo.fields import Datetime, Date

import json

import requests

from xml.etree import ElementTree as ET

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

from pytz import timezone, UTC

try:
    import qrcode

except ImportError:
    _logger.debug('ImportError')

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

class AccountMove(models.Model):
    _inherit = 'account.move'

    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        cash_rounding = self.env['account.cash.rounding'].search([],limit=1)
        if cash_rounding:
            defaults['invoice_cash_rounding_id'] = cash_rounding.id

        journal = False
        context = self.env.context
        print("DEFAULT GET CONTEXT::::::::::::::::::::::::::::::::::: ")
        print(context)
        if 'default_move_type' in context:
            if context['default_move_type'] == 'out_refund':
                journal = self.env['account.journal'].search([('dfe_doc_type_code', '=', '5')], limit=1)
            elif context['default_move_type'] == 'out_invoice':
                journal = self.env['account.journal'].search([('dfe_doc_type_code', '=', '1')], limit=1)
        if 'default_invoice_receipt' in context:
            if context['default_invoice_receipt']:
                journal = self.env['account.journal'].search([('dfe_doc_type_code', '=', '2')], limit=1)
        if 'default_sales_receipt' in context:
            if context['default_sales_receipt']:
                journal = self.env['account.journal'].search([('dfe_doc_type_code', '=', '3')], limit=1)
        if 'default_is_return_note' in context:
            if context['default_is_return_note']:
                journal = self.env['account.journal'].search([('dfe_doc_type_code', '=', '8')], limit=1)

        if journal:
            defaults['journal_id'] = journal.id
            
        return defaults

    @api.model
    def _get_default_invoice_date(self):
        return fields.Date.context_today(self) if self.env.context.get('default_move_type', 'entry') in ('in_invoice', 'in_refund', 'in_receipt') else False

    @api.model
    def _get_default_transmission_mode(self):
        #transmission_mode = self.env.ref('account_edi_efatura.transmission_mode_1').id
        transmission_mode = self.env['efatura.domain'].search([('domain', '=', 'modo_transmissao_dfe'),('shortcut', '=', '1')], limit=1)
        #print("TRANSMISSION MODE:::::::::::::::::::::::::::::::::::::::::: ",transmission_mode)
        #raise UserError(_("Test."))
        if transmission_mode:
            return transmission_mode
        return self.env['efatura.domain']

    @api.model
    def _get_default_repository_pe(self):
        #raise UserError(_("Test."))
        return self.env.company.dfe_repository_pe

    @api.model
    def _get_default_payment_journal(self):
        context = self.env.context
        journal = {}
        if 'default_invoice_receipt' in context:
            if context['default_invoice_receipt']:
                journal = self.env['account.journal'].search([('invoice_receipt_payment_journal', '=', True)], limit=1)
        if 'default_sales_receipt' in context:
            if context['default_sales_receipt']:
                journal = self.env['account.journal'].search([('sales_receipt_payment_journal', '=', True)], limit=1)
        if journal:
            return journal
        return self.env['efatura.domain']

    code_uid = fields.Char(string='Code IUD',size=45, copy=False)
    invoice_date = fields.Date(string='Invoice/Bill Date', readonly=False, index=True, copy=False,
        default=_get_default_invoice_date)
    dfe_invoice_date = fields.Datetime(string='DFE Date', readonly=True, index=True, copy=False)
    efatura_document_ids = fields.One2many(
        comodel_name='account.efatura.document',
        inverse_name='move_id')
    dfe_total_amount = fields.Monetary("DFE Total Amount",compute='_get_dfe_total_amount')
    dfe_reason_id = fields.Many2one('efatura.domain',string='Invoice Reversal Reason',domain=[('domain', '=', 'razao_emissao_dfe')], copy=False)
    dfe_issue_reason = fields.Char(string='DFE Issue Reason',copy=False)
    is_old_document = fields.Boolean(string='Old Document?',default=False, copy=False)
    dfe_serie = fields.Char(string='DFE Serie', compute='_get_efatura_number', store=True)
    dfe_number = fields.Char(string='DFE Number')
    dfe_contingency_id = fields.Many2one('efatura.domain',string='Contingency Reason',domain=[('domain', '=', 'motivo_emissao_contingencia')], copy=False)
    dfe_contingency_description = fields.Char(string='Contingency Reason Description', copy=False)
    dfe_contingency_id_mandatory = fields.Boolean(string='Contingency Mandatory', default=False, copy=False)
    dfe_contingency_desc_mandatory = fields.Boolean(string='Contingency Description Mandatory', default=False, copy=False)
    dfe_transmission_mode_id = fields.Many2one('efatura.domain',string='Transmission Mode',domain=[('domain', '=', 'modo_transmissao_dfe')], copy=False,default=_get_default_transmission_mode)
    #journal_id = fields.Many2one('account.journal', string='Journal', required=True, readonly=True,states={'draft': [('readonly', False)]},check_company=True, domain="[('id', 'in', suitable_journal_ids)]",default=_get_dfe_default_journal)
    repository_pe = fields.Many2one('efatura.domain',string='Repository PE',domain=[('domain', '=', 'repositorio_pe')], copy=False,default=_get_default_repository_pe)
    invoice_receipt = fields.Boolean(string='Is Invoice-Receipt', default=False, copy=False)
    sales_receipt = fields.Boolean(string='Is Sales Receipt', default=False, copy=False)
    efatura_requests_ids = fields.One2many(
        comodel_name='account.efatura.request',
        inverse_name='move_id')
    invoice_sent = fields.Boolean("Invoice Sent?",compute='_get_invoice_sent')
    invoice_delivered = fields.Boolean("Invoice Delivered?",compute='_get_invoice_sent')
    qr_code = fields.Binary('QR Code', compute="_generate_qr_code")
    dfe_document_type = fields.Char(string='Document Type',related='journal_id.dfe_doc_type_id.name')
    payment_journal_id = fields.Many2one('account.journal', string='Payment Journal', states={'draft': [('readonly', False)]},check_company=True, domain="[('company_id', '=', company_id),('type', 'in', ('cash','bank'))]", default=_get_default_payment_journal, copy=False)
    imported = fields.Boolean("Imported Move",default=False)
    dfe_issue_status = fields.Selection(string='Invoice Issue Status',selection=[('issued', 'Issued'), ('not_issued', 'Not Issued'),('annulled','Annulled')], compute='_get_dfe_issue_status', store=True)
    dfe_document_type_id = fields.Many2one('efatura.domain',related='journal_id.dfe_doc_type_id',string='DFE Document Type', index=True, store=True)
    dfe_document_led_id = fields.Many2one('efatura.led',related='journal_id.dfe_led_id',string='DFE Document LED', index=True, store=True)
    show_cancel_button = fields.Boolean("Show Cancel Button",compute='_get_show_cancel_button')
    discount_total = fields.Monetary("Discount Total",compute='total_discount')
    history_document = fields.Boolean(string='History Document?',default=False, copy=False)
    invoice_number_old = fields.Char("Old Document Number")
    manual_reversed_entry_id = fields.Many2one('account.move', string="Manual Reversal of")
    dfe_number_int = fields.Integer(string='DFE Serie (Integer)', compute='_get_dfe_number_int', store=True)
    references_iud = fields.Boolean(string='Reference a IUD Document', default=False, copy=False)
    iud_referenced = fields.Char(string='IUD Referenced', copy=False)
    is_return_note = fields.Boolean("Is Return Note",default=False)
    amount_tax_efatura = fields.Monetary(
        string='Total Impostos (eFatura)',
        compute='_compute_amount_tax_efatura',
        currency_field='currency_id',
        store=True,
        help="Soma apenas dos impostos NÃO retenção (IVA, etc). "
             "Para o nó <TaxTotalAmount> do eFatura."
    )

    amount_withholding_efatura = fields.Monetary(
        string='Total Retenções (eFatura)',
        compute='_compute_amount_tax_efatura',
        currency_field='currency_id',
        store=True,
        help="Soma dos impostos de retenção (valor absoluto). "
             "Para o nó <WithholdingTaxTotalAmount> do eFatura."
    )

    @api.depends(
        'line_ids.tax_line_id',
        'line_ids.balance',
        'line_ids.tax_line_id.tax_group_id.retention_tax',
    )
    def _compute_amount_tax_efatura(self):
        for move in self:
            tax_total = 0.0
            withholding_total = 0.0

            # Somar apenas as linhas que representam impostos
            for line in move.line_ids.filtered(lambda l: l.tax_line_id):
                group = line.tax_line_id.tax_group_id
                if group and group.retention_tax:
                    # Retenção: balance negativo no Odoo -> valor absoluto para o eFatura
                    withholding_total += abs(line.balance)
                else:
                    # Imposto normal (IVA, etc.)
                    tax_total += abs(line.balance)

            move.amount_tax_efatura = tax_total
            move.amount_withholding_efatura = withholding_total
            
    @api.constrains('is_return_note', 'move_type')
    def _check_is_return_note(self):
        for move in self:
            if move.is_return_note and move.move_type != 'out_refund':
                raise ValidationError(
                    'A return note can only be created from a customer '
                    'credit note.'
                )
                
    @api.depends('dfe_number')
    def _get_dfe_number_int(self):
        for move in self:
            if move.dfe_number:
                move.dfe_number_int = int(move.dfe_number)


    @api.depends('invoice_line_ids.quantity','invoice_line_ids.price_unit','invoice_line_ids.discount')
    def total_discount(self):
        for invoice in self:
            total_price = 0
            discount_amount = 0
            final_discount_amount = 0
            if invoice:  
                for line in invoice.invoice_line_ids:
                    if line:
                        if line.discount:
                            if line.tax_ids:
                                for tax in line.tax_ids:
                                    if tax.price_include:
                                        discount_reference = 1 + (tax.amount / 100)
                                        print("DISCOUNT REFERENCE:::::::::::::::::::::::::::::::::::::: ",discount_reference)
                                        total_price = line.quantity * (line.price_unit / discount_reference)
                                    else:
                                        total_price = line.quantity * line.price_unit
                                if total_price:
                                    print("SUBTOTAL:::::::::::::::::::::::::::::::::: ",line.price_subtotal)
                            discount_amount = total_price - line.price_subtotal
                            if discount_amount: 
                                final_discount_amount = final_discount_amount + discount_amount
                invoice.update({'discount_total':final_discount_amount})

    @api.depends('name')
    def _generate_qr_code(self):
        print("GENERATE QR CODE:::::::::::::::::::::::::::::::::::::::::::: ")
        for rec in self:
            #qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=20, border=4)
            if rec.code_uid:
                qr_code_link = self.env.company.dfe_dfa_link + '/' + rec.code_uid
                print("QR CODE LINK:::::::::::::::::::::::::::::::::::::::::::: ",qr_code_link)
                '''qr.add_data(qr_code_link)
                qr.make(fit=True)
                img = qr.make_image()
                buffer = io.BytesIO()
                img.save(buffer, format="PNG")
                qrcode_img = base64.b64encode(buffer.getvalue())
                rec.update({'qr_code': qrcode_img,})'''
                data = io.BytesIO()
                qrcode.make(qr_code_link.encode(), box_size=4).save(data, optimise=True, format='PNG')
                rec.qr_code = base64.b64encode(data.getvalue()).decode()
                
            
    @api.onchange('dfe_transmission_mode_id')
    def _onchange_dfe_transmission_mode_id(self):
        for rec in self:
            if rec.dfe_transmission_mode_id:
                transmission_mode = self.env['efatura.domain'].search([('id', '=', rec.dfe_transmission_mode_id.id)],limit=1)
                for res in transmission_mode:
                    if res.shortcut != '1':
                        rec.dfe_contingency_id_mandatory = True
                    else:
                        rec.dfe_contingency_id_mandatory = False

    @api.onchange('dfe_contingency_id')
    def _onchange_dfe_contingency_id(self):
        for rec in self:
            if rec.dfe_contingency_id:
                contingency = self.env['efatura.domain'].search([('id', '=', rec.dfe_contingency_id.id)],limit=1)
                for res in contingency:
                    if res.shortcut == '0':
                        rec.dfe_contingency_desc_mandatory = True
                    else:
                        rec.dfe_contingency_desc_mandatory = False

    def _get_starting_sequence(self):
        #print("GET STARTING SEQUENCE::::::::::::::::::::::::::::::::::::::::::::::::::::::")
        self.ensure_one()
        starting_sequence = "%s/%04d/0000" % (self.journal_id.code, self.date.year)
        if self.journal_id.refund_sequence and self.move_type in ('in_refund'):
            starting_sequence = "R" + starting_sequence
        return starting_sequence

    @api.depends('name','journal_id')
    def _get_efatura_number(self):
        print("GET EFATURA NUMBER::::::::::::::::::::::::::::::::::::::::::")
        for move in self:
            if (move.name and move.move_type in ['out_invoice','out_refund','out_receipt']) or (move.move_type in ['entry']):
                if move.name:
                    print("MOVE NAME:::::::::::::::::::::::::::::::::::::::::: ", move.name)
                    inv_number = move.name.split('/')
                    if len(inv_number) == 2:
                        move.dfe_serie = move.journal_id.dfe_led_id.serie
                        #print("DFE SERIE #1:::::::::::::::::::::::::::::::::::::::::: ", move.dfe_serie)
                    elif len(inv_number) == 3:
                        move.dfe_serie = move.journal_id.dfe_led_id.serie
                        #print("DFE SERIE #2:::::::::::::::::::::::::::::::::::::::::: ", move.dfe_serie)
                    elif len(inv_number) == 4:
                        move.dfe_serie = move.journal_id.dfe_led_id.serie
                        #print("DFE SERIE #3:::::::::::::::::::::::::::::::::::::::::: ", move.dfe_serie)
        return True

    def get_efatura_number(self,efatura_number):
        #print("GET EFATURA NUMBER::::::::::::::::::::::::::::: ",efatura_number)
        for rec in self:
            return_efatura_number = ''
            inv_number = efatura_number.split('/')
            if len(inv_number) == 2:
                try:
                    dfe_number = inv_number[1]
                except Exception:
                    dfe_number = ''
                if dfe_number:
                    return_efatura_number = dfe_number.rjust(9, '0')
            elif len(inv_number) == 3:
                try:
                    dfe_number = inv_number[2]
                except Exception:
                    dfe_number = ''
                if dfe_number:
                    return_efatura_number = dfe_number.rjust(9, '0')
            elif len(inv_number) == 4:
                try:
                    dfe_number = inv_number[3]
                except Exception:
                    dfe_number = ''
                if dfe_number:
                    return_efatura_number = dfe_number.rjust(9, '0')
            return return_efatura_number

    def get_new_efatura_number(self, rec_date):
        for rec in self:
            _logger.info("NEW EFATURA NUMBER ID::::::::::::::::::::::::::: - %s ",rec.id)
            document_year = datetime.strftime(rec_date, "%Y")
            return_efatura_number = ''

            if rec.journal_id.dfe_doc_type_id.shortcut == '4':
                query = """select dfe_number_int from account_move where origin_payment_id is not null and company_id=%s and dfe_document_type_id=%s and dfe_document_led_id=%s and dfe_number is not null and dfe_number!='' and date_part('year', date) = '%s' and id!=%s order by dfe_number_int desc limit 1"""%(self.env.company.id,rec.journal_id.dfe_doc_type_id.id,rec.journal_id.dfe_led_id.id,document_year,rec.id)
            elif rec.journal_id.dfe_doc_type_id.shortcut == '5':
                query = """select dfe_number_int from account_move where move_type IN ('out_refund') and company_id=%s and dfe_document_type_id=%s and dfe_document_led_id=%s and dfe_number is not null and dfe_number!='' and date_part('year', date) = '%s' and id!=%s order by dfe_number_int desc limit 1"""%(self.env.company.id,rec.journal_id.dfe_doc_type_id.id,rec.journal_id.dfe_led_id.id,document_year,rec.id)
            else:
                query = """select dfe_number_int from account_move where move_type IN ('out_invoice') and company_id=%s and dfe_document_type_id=%s and dfe_document_led_id=%s and dfe_number is not null and dfe_number!='' and date_part('year', date) = '%s' and id!=%s order by dfe_number_int desc limit 1"""%(self.env.company.id,rec.journal_id.dfe_doc_type_id.id,rec.journal_id.dfe_led_id.id,document_year,rec.id)

            _logger.info("NUM DFE QUERY::::::::::::::::::::::::::: - %s ",query)

            self.env.cr.execute(query)
            result = self.env.cr.fetchone()

            if result and result[0]:
                _logger.info("MAX DFE NUMBER::::::::::::::::::::::::::: - %s ",result[0])
                num = str(int(result[0]) + 1)
            else:
                num = '1'

            if num:
                _logger.info("#NUM::::::::::::::::::::::::::: - %s ",num)
                return_efatura_number = num.rjust(9, '0')
            _logger.info("NEW DFE NUMBER::::::::::::::::::::::::::: - %s ",return_efatura_number)

            #raise(_('Test!!!!!!!!!!!!!!'))
            return return_efatura_number

    def get_old_invoice_number(self,invoice_id):
        invoice = self.env['account.move'].browse(invoice_id)
        invoice_name = invoice.name
        return_efatura_number = ''
        dfe_serie,dfe_number,dfe_year = '','',''
        inv_number = invoice_name.split('/')
        if len(inv_number) == 2:
            try:
                dfe_year = inv_number[0]
                dfe_number = inv_number[1]
            except Exception:
                dfe_number = ''
                dfe_year = ''
                dfe_serie = ''
        elif len(inv_number) == 3:
            try:
                dfe_serie = inv_number[0]
                dfe_year = inv_number[1]
                dfe_number = inv_number[2]
            except Exception:
                dfe_number = ''
                dfe_year = ''
                dfe_serie = ''
        elif len(inv_number) == 4:
            try:
                dfe_serie = inv_number[0]
                dfe_year = inv_number[2]
                dfe_number = inv_number[3]
            except Exception:
                dfe_number = ''
                dfe_year = ''
                dfe_serie = ''
        
        if invoice.move_type == 'out_invoice' and not invoice.invoice_receipt and not invoice.debit_origin_id:
            doc_type = self.env.ref('account_edi_efatura.type_dfe_1').shortcut
        elif invoice.move_type == 'out_invoice' and invoice.invoice_receipt:
            doc_type = self.env.ref('account_edi_efatura.type_dfe_2').shortcut
        elif invoice.move_type == 'out_receipt' and invoice.sales_receipt:
            doc_type = self.env.ref('account_edi_efatura.type_dfe_3').shortcut
        elif invoice.move_type == 'out_refund' and not invoice.is_return_note:
            doc_type = self.env.ref('account_edi_efatura.type_dfe_5').shortcut
        elif invoice.move_type == 'out_invoice' and not invoice.invoice_receipt and invoice.debit_origin_id:
            doc_type = self.env.ref('account_edi_efatura.type_dfe_6').shortcut
        elif invoice.move_type == 'out_refund' and invoice.is_return_note:
            doc_type = self.env.ref('account_edi_efatura.type_dfe_8').shortcut

        if dfe_serie == '':
            dfe_serie = 'V'
        if doc_type and dfe_number and dfe_year:
            return_efatura_number = doc_type + '/' + dfe_year + '/' + dfe_serie +'/' + dfe_number
        return return_efatura_number

#     #Count the subtotal totals
    '''@api.depends('invoice_line_ids.quantity','invoice_line_ids.price_unit')
    def _get_dfe_total_amount(self):
        for invoice in self:
            dfe_total_amount = 0
            if invoice:  
                for line in invoice.invoice_line_ids:
                    if line:
                        dfe_total_amount += line.quantity * line.price_unit
                invoice.update({'dfe_total_amount':dfe_total_amount})'''

    @api.depends('invoice_line_ids.quantity','invoice_line_ids.price_unit')
    def _get_dfe_total_amount(self):
        for invoice in self:
            dfe_total_amount = 0
            if invoice:  
                for line in invoice.invoice_line_ids:
                    if line:
                        if line.tax_id.price_include:
                            discount_reference = 1 + (line.tax_id.amount / 100)
                            price_unit = line.price_unit / discount_reference
                            dfe_total_amount += line.quantity * price_unit
                        else:
                            dfe_total_amount += line.quantity * line.price_unit
                invoice.update({'dfe_total_amount':dfe_total_amount})

    def _get_withholding_tax_totals(self):
        """
        Devolve o total de retenções na fonte (REMPE) da fatura.
        Retorna um dict com:
          - 'withholding_amount': valor total retido (positivo, para o XML)
          - 'withholding_base': valor base das retenções
          - 'withholding_groups': lista de detalhes por grupo (para debug/mapeamento)
        """
        self.ensure_one()
        withholding_amount = 0.0
        withholding_base = 0.0
        withholding_groups = []

        # Filtrar apenas as linhas que representam impostos (têm tax_line_id)
        tax_lines = self.line_ids.filtered(lambda l: l.tax_line_id and l.tax_line_id.tax_group_id)

        # Agrupar por tax_group_id para somar corretamente
        groups_data = {}
        for line in tax_lines:
            group = line.tax_line_id.tax_group_id
            if group.id not in groups_data:
                groups_data[group.id] = {
                    'group': group,
                    'amount': 0.0,
                    'base': 0.0,
                }
            groups_data[group.id]['amount'] += line.balance
            # O base_amount da linha de imposto contém a base sobre a qual o imposto foi calculado
            groups_data[group.id]['base'] += line.tax_base_amount

        for data in groups_data.values():
            group = data['group']
            if group.retention_tax:
                # No Odoo, as retenções têm balance negativo (reduzem o total a pagar)
                # Para o XML do eFatura, queremos o valor absoluto (positivo)
                withholding_amount += abs(data['amount'])
                withholding_base += data['base']
                withholding_groups.append({
                    'group_name': group.name,
                    'amount': abs(data['amount']),
                    'base': data['base'],
                })

        return {
            'withholding_amount': abs(withholding_amount),
            'withholding_base': withholding_base,
            'withholding_groups': withholding_groups,
        }
    
    def get_withholding_amounts(self,parameter):
        currency = self.currency_id or self.company_currency_id
        withholding = self._get_withholding_tax_totals()
        return_withholding = self.get_amount_value(withholding[parameter],currency)
        return return_withholding
    
    @api.depends('efatura_requests_ids')
    def _get_invoice_sent(self):
        for invoice in self:
            invoice_sent,invoice_delivered = False,False
            for req in invoice.efatura_requests_ids:
                if req.type=='emission':
                    invoice_sent = True                    
                if req.type=='emission' and req.state=='success':
                    invoice_sent = True
                    invoice_delivered = True
                if req.type=='event' and req.state=='success':
                    invoice_sent = True
                    invoice_delivered = True
            invoice.invoice_sent = invoice_sent
            invoice.invoice_delivered = invoice_delivered

    @api.depends('efatura_requests_ids')
    def _get_dfe_issue_status(self):
        for invoice in self:
            dfe_issue_status = 'not_issued'
            for req in invoice.efatura_requests_ids:

                if req.type=='emission' and req.state=='success':
                    dfe_issue_status = 'issued'
                if req.type=='event' and req.state=='success':
                    dfe_issue_status = 'issued'
                    if req.dfe_event_type_id.shortcut == 'FDC':
                        dfe_issue_status = 'annulled'
            invoice.dfe_issue_status = dfe_issue_status

    @api.depends('state','dfe_issue_status')
    def _get_show_cancel_button(self):
        for invoice in self:
            show_cancel_button = False
            if invoice.state == 'posted' and invoice.dfe_issue_status == 'annulled':
                show_cancel_button = True
            elif invoice.state == 'draft':
                show_cancel_button = True

            if self.env.user.has_groups('base.group_system'):
                show_cancel_button = True
            
            invoice.show_cancel_button = show_cancel_button

    def convert_TZ_UTC(self, TZ_datetime):
        fmt = "%Y-%m-%d %H:%M:%S"
        # Current time in UTC
        now_utc = datetime.now(timezone('UTC'))
        # Convert to current user time zone
        cv_timezone = 'Atlantic/Cape_Verde'
        now_timezone = now_utc.astimezone(timezone(cv_timezone))
        UTC_OFFSET_TIMEDELTA = datetime.strptime(now_utc.strftime(fmt), fmt) - datetime.strptime(now_timezone.strftime(fmt), fmt)
        local_datetime = datetime.strptime(TZ_datetime, fmt)
        result_utc_datetime = local_datetime - UTC_OFFSET_TIMEDELTA
        return result_utc_datetime

    def get_invoice_time(self,dfe_invoice_date):
        dfe_invoice_date_time = ''
        date_string = dfe_invoice_date.strftime("%Y-%m-%d %H:%M:%S")
        if dfe_invoice_date:
            dfe_invoice_date_tz = self.convert_TZ_UTC(date_string)
            dfe_invoice_date_time = datetime.strftime(dfe_invoice_date_tz, "%H:%M:%S")
            #dfe_invoice_date_time = datetime.strftime(dfe_invoice_date, "%H:%M:%S")
        return dfe_invoice_date_time

    def get_invoice_date(self,dfe_invoice_date):
        return_dfe_invoice_date = ''
        date_string = dfe_invoice_date.strftime("%Y-%m-%d %H:%M:%S")
        if dfe_invoice_date:
            dfe_invoice_date_tz = self.convert_TZ_UTC(date_string)
            return_dfe_invoice_date = datetime.strftime(dfe_invoice_date_tz, "%Y-%m-%d")
        return return_dfe_invoice_date

    def get_current_time(self):
        current_date_time = ''
        current_date = datetime.now()
        if current_date:
            date_string = current_date.strftime("%Y-%m-%d %H:%M:%S")
            current_date_tz = self.convert_TZ_UTC(date_string)
            current_date_time = datetime.strftime(current_date_tz, "%H:%M:%S")
            #current_date_time = datetime.strftime(current_date, "%H:%M:%S")
        return current_date_time

    def format_current_date(self):
        # Format the date in the efatura standard.
        dt = datetime.now()
        date_string = dt.strftime("%Y-%m-%d %H:%M:%S")

        current_date_tz = self.convert_TZ_UTC(date_string)
        current_date = datetime.strftime(current_date_tz, "%Y-%m-%d")
        
        return current_date

    def floatToString(self,inputValue):
        return ('%.2f' % inputValue).rstrip('0').rstrip('.')
    
    def get_amount_value(self,number,currency):
        rec_number = float(number)
        return_number = self.floatToString(rec_number)
        return return_number

    def get_amount_value_with_currency(self,number,currency):
        rec_number = float(number)
        return_number = self.floatToString(rec_number) + ' ' + currency.symbol
        return return_number

    def get_retention_value(self,number,currency):
        rec_number = float(number) * -1
        return_number = self.floatToString(rec_number)
        return return_number

    def get_amount_invoice_line_price_unit(self,line_id,currency):
        price = 0.0
        invoice_line = self.env['account.move.line'].sudo().browse(line_id)
        if invoice_line.tax_id.price_include:
            discount_reference = 1 + (invoice_line.tax_id.amount / 100)
            price = invoice_line.price_unit / discount_reference
        else:
            price = invoice_line.price_unit
        rec_number = float(price)
        return_number = self.floatToString(rec_number)
        return return_number

    def get_amount_invoice_line_price_extension(self,line_id,currency):
        price = 0.0
        invoice_line = self.env['account.move.line'].sudo().browse(line_id)
        if invoice_line.tax_id.price_include:
            discount_reference = 1 + (invoice_line.tax_id.amount / 100)
            price_unit = invoice_line.price_unit / discount_reference
            price = invoice_line.quantity * price_unit
        else:
            price_unit = invoice_line.price_unit
            price = invoice_line.quantity * price_unit
        rec_number = float(price)
        return_number = self.floatToString(rec_number)
        return return_number

    def get_payment_reference(self,reference):
        disallowed_characters = "+._!-() /"
        if reference:
            for character in disallowed_characters:
                reference = reference.replace(character, "")
        return reference

    def get_dfe_phone_number(self,number):
        disallowed_characters = "+._!-() "
        if number:
            for character in disallowed_characters:
                number = number.replace(character, "")
        else:
            number = False
        return number

    def get_doc_type(self):
        for rec in self:
            return_doc_type = ''
            if rec.move_type == 'out_invoice':
                if rec.debit_origin_id:
                    doc_type = self.env.ref('account_edi_efatura.type_dfe_6').shortcut
                    return_doc_type = '0' + doc_type
                else:
                    if rec.invoice_receipt:
                        doc_type = self.env.ref('account_edi_efatura.type_dfe_2').shortcut
                        return_doc_type = '0' + doc_type
                    else:
                        doc_type = self.env.ref('account_edi_efatura.type_dfe_1').shortcut
                        return_doc_type = '0' + doc_type
            elif rec.move_type == 'out_receipt' and rec.sales_receipt:
                doc_type = self.env.ref('account_edi_efatura.type_dfe_3').shortcut
                return_doc_type = '0' + doc_type
            elif rec.move_type == 'out_refund' and not rec.is_return_note:
                doc_type = self.env.ref('account_edi_efatura.type_dfe_5').shortcut
                return_doc_type = '0' + doc_type
            elif rec.move_type == 'out_refund' and rec.is_return_note:
                doc_type = self.env.ref('account_edi_efatura.type_dfe_8').shortcut
                return_doc_type = '0' + doc_type
            elif rec.move_type == 'entry' and rec.origin_payment_id:
                doc_type = self.env.ref('account_edi_efatura.type_dfe_4').shortcut
                return_doc_type = '0' + doc_type
            return return_doc_type

    def get_invoice_payments(self):
        self.ensure_one()

        widget = self.invoice_payments_widget or {}

        # Compatibilidade com Odoo 14-16 (JSON em texto)
        if isinstance(widget, str):
            import json
            widget = json.loads(widget)

        # Compatibilidade com Odoo 19 (dict)
        if not isinstance(widget, dict):
            return self.env['account.payment']

        payment_ids = [
            item.get('account_payment_id')
            for item in widget.get('content', [])
            if item.get('account_payment_id')
        ]

        if not payment_ids:
            return self.env['account.payment']

        return self.env['account.payment'].browse(payment_ids)
    
    def generate_efatura_data(self):
        _logger.info("GENERATE EFATURA DATA:::::::::::::::::::::::::::")
        for rec in self:
            code_uid = ''
            if not rec.code_uid:
                _logger.info("MY DFE NUMBER::::::::::::::::::::::::::: - %s ",rec.dfe_number)
                # Format the date in the efatura standard.
                if not rec.history_document:
                    dt = datetime.now()
                    date_string = dt.strftime("%Y-%m-%d %H:%M:%S")
                else:
                    dt = rec.invoice_date
                    cur_datetime = datetime.now()
                    cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                    cur_time = cur_date_string.split(' ')
                    date_string = dt.strftime("%Y-%m-%d") + ' ' + cur_time[1]

                current_date_tz = self.convert_TZ_UTC(date_string)
                current_date = datetime.strftime(current_date_tz, "%Y-%m-%d")
                current_day = datetime.strftime(current_date_tz, "%d")
                current_month = datetime.strftime(current_date_tz, "%m")
                current_year = datetime.strftime(current_date_tz, "%y")

                led = rec.journal_id.dfe_led_id.code
                led = led.rjust(5, '0')
                doc_type = self.get_doc_type()
                #num_doc = self.get_efatura_number(rec.name)
                num_doc = self.get_new_efatura_number(current_date_tz)
                dfe_number = str(int(num_doc))

                random_number = int.from_bytes(os.urandom(5), byteorder='little') % 9999999999
                new_random_number = str(random_number)
                if len(str(random_number)) < 10:
                    str_random_number = str(random_number)
                    new_random_number = str_random_number.rjust(10, '0')
                pre_code_uid = rec.repository_pe.shortcut + str(current_year) + str(current_month) + str(current_day) + str(rec.company_id.nif) + led + doc_type + num_doc + str(new_random_number)
                pre_code_uid = int(pre_code_uid)
                _logger.info("PRE CODE UID::::::::::::::::::::::::::: - %s ",pre_code_uid)
                luhn_digit = calculate_luhn(pre_code_uid)
                _logger.info("LUHN DIGIT::::::::::::::::::::::::::: - %s ",luhn_digit)
                code_uid = 'CV' + str(pre_code_uid) + str(luhn_digit)
                _logger.info("CODE UID::::::::::::::::::::::::::: - %s ",code_uid)
                rec.write({'code_uid':code_uid,'dfe_number':dfe_number})

            if not rec.dfe_invoice_date:
                if not rec.history_document:
                    dfe_invoice_date = datetime.now()
                else:
                    dt_invoice = rec.invoice_date
                    cur_datetime = datetime.now()
                    cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                    cur_time = cur_date_string.split(' ')
                    date_string = dt_invoice.strftime("%Y-%m-%d") + ' ' + cur_time[1]
                    dfe_invoice_date = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
                rec.write({'dfe_invoice_date':dfe_invoice_date})
        
        return True

    def generate_efatura_data_old_documents(self):
        _logger.info("GENERATE EFATURA DATA OLD DOCUMENTS:::::::::::::::::::::::::::")
        for rec in self:
            code_uid = ''
            if not rec.code_uid:
                # Format the date in the efatura standard.
                dt = rec.date
                cur_datetime = datetime.now()
                cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                cur_time = cur_date_string.split(' ')
                date_string = dt.strftime("%Y-%m-%d") + ' ' + cur_time[1]

                document_date_tz = self.convert_TZ_UTC(date_string)
                document_date = datetime.strftime(document_date_tz, "%Y-%m-%d")
                document_day = datetime.strftime(document_date_tz, "%d")
                document_month = datetime.strftime(document_date_tz, "%m")
                document_year = datetime.strftime(document_date_tz, "%y")

                led = rec.journal_id.dfe_led_id.code
                led = led.rjust(5, '0')
                doc_type = self.get_doc_type()
                #num_doc = self.get_efatura_number(rec.name)
                num_doc = self.get_new_efatura_number(document_date_tz)
                #_logger.info("NUM DFE DOC::::::::::::::::::::::::::: - %s ",num_doc)
                dfe_number = str(int(num_doc))

                random_number = int.from_bytes(os.urandom(5), byteorder='little') % 9999999999
                new_random_number = str(random_number)
                if len(str(random_number)) < 10:
                    str_random_number = str(random_number)
                    new_random_number = str_random_number.rjust(10, '0')
                pre_code_uid = rec.repository_pe.shortcut + str(document_year) + str(document_month) + str(document_day) + str(rec.company_id.nif) + led + doc_type + num_doc + str(new_random_number)
                pre_code_uid = int(pre_code_uid)
                #_logger.info("PRE CODE UID::::::::::::::::::::::::::: - %s ",pre_code_uid)
                luhn_digit = calculate_luhn(pre_code_uid)
                #_logger.info("LUHN DIGIT::::::::::::::::::::::::::: - %s ",luhn_digit)
                code_uid = 'CV' + str(pre_code_uid) + str(luhn_digit)
                #_logger.info("CODE UID::::::::::::::::::::::::::: - %s ",code_uid)
                rec.write({'code_uid':code_uid,'dfe_number':dfe_number})
            if not rec.dfe_invoice_date:
                dt_invoice = rec.date
                cur_datetime = datetime.now()
                cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                cur_time = cur_date_string.split(' ')
                date_string = dt_invoice.strftime("%Y-%m-%d") + ' ' + cur_time[1]
                dfe_invoice_date = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
                rec.write({'dfe_invoice_date':dfe_invoice_date})
        
        return True

    def generate_efatura_data_offline_payments(self):
        _logger.info("GENERATE EFATURA DATA OFFLINE PAYMENTS:::::::::::::::::::::::::::")
       
        for rec in self:
            if not rec.code_uid:
                code_uid = ''
                # Format the date in the efatura standard.
                dt = rec.date
                cur_datetime = datetime.now()
                cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                cur_time = cur_date_string.split(' ')
                date_string = dt.strftime("%Y-%m-%d") + ' ' + cur_time[1]
                #date_string = '2022-12-31 18:50:51'

                document_date_tz = self.convert_TZ_UTC(date_string)
                document_date = datetime.strftime(document_date_tz, "%Y-%m-%d")
                document_day = datetime.strftime(document_date_tz, "%d")
                document_month = datetime.strftime(document_date_tz, "%m")
                document_year = datetime.strftime(document_date_tz, "%y")

                led = rec.journal_id.dfe_led_id.code
                led = led.rjust(5, '0')
                doc_type = self.get_doc_type()

                num_doc = self.get_new_efatura_number(document_date_tz)
                #num_doc = self.get_efatura_number(rec.name)
                _logger.info("NUM DFE DOC::::::::::::::::::::::::::: - %s ",num_doc)
                dfe_number = str(int(num_doc))

                random_number = int.from_bytes(os.urandom(5), byteorder='little') % 9999999999
                new_random_number = str(random_number)
                if len(str(random_number)) < 10:
                    str_random_number = str(random_number)
                    new_random_number = str_random_number.rjust(10, '0')
                pre_code_uid = rec.repository_pe.shortcut + str(document_year) + str(document_month) + str(document_day) + str(rec.company_id.nif) + led + doc_type + num_doc + str(new_random_number)
                pre_code_uid = int(pre_code_uid)
                _logger.info("PRE CODE UID::::::::::::::::::::::::::: - %s ",pre_code_uid)
                luhn_digit = calculate_luhn(pre_code_uid)
                _logger.info("LUHN DIGIT::::::::::::::::::::::::::: - %s ",luhn_digit)
                code_uid = 'CV' + str(pre_code_uid) + str(luhn_digit)
                _logger.info("CODE UID::::::::::::::::::::::::::: - %s ",code_uid)
                rec.write({'code_uid':code_uid,'dfe_number':dfe_number})
            
            if not rec.dfe_invoice_date:
                dt_invoice = rec.date
                cur_datetime = datetime.now()
                cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                cur_time = cur_date_string.split(' ')
                date_string = dt_invoice.strftime("%Y-%m-%d") + ' ' + cur_time[1]
                #date_string = '2022-12-31 18:50:51'
                dfe_invoice_date = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
                rec.write({'dfe_invoice_date':dfe_invoice_date})
        
        return True

    def generate_payment_efatura_data(self):
        _logger.info("GENERATE PAYMENT EFATURA DATA:::::::::::::::::::::::::::")
        for rec in self:
            code_uid = ''
            if not rec.code_uid:
                # Format the date in the efatura standard.

                dt = datetime.now()
                date_string = dt.strftime("%Y-%m-%d %H:%M:%S")
                
                document_date_tz = self.convert_TZ_UTC(date_string)
                current_date = datetime.strftime(document_date_tz, "%Y-%m-%d")
                current_day = datetime.strftime(document_date_tz, "%d")
                current_month = datetime.strftime(document_date_tz, "%m")
                current_year = datetime.strftime(document_date_tz, "%y")

                led = rec.journal_id.dfe_led_id.code
                led = led.rjust(5, '0')
                doc_type = self.get_doc_type()

                num_doc = self.get_new_efatura_number(document_date_tz)
                #num_doc = self.get_efatura_number(rec.name)
                _logger.info("NUM DFE DOC::::::::::::::::::::::::::: - %s ",num_doc)
                dfe_number = str(int(num_doc))
                random_number = int.from_bytes(os.urandom(5), byteorder='little') % 9999999999
                new_random_number = str(random_number)
                if len(str(random_number)) < 10:
                    str_random_number = str(random_number)
                    new_random_number = str_random_number.rjust(10, '0')
                print("REPO :::::::::::: ",rec.repository_pe.shortcut)
                print("CURRENT YEAR :::::::::::: ",str(current_year))
                print("CURRENT MONTH :::::::::::: ",str(current_month))
                print("CURRENT DAY :::::::::::: ",str(current_day))
                print("COMPANY NIF :::::::::::: ",rec.company_id.nif)
                print("LED :::::::::::: ",led)
                print("DOC TYPE :::::::::::: ",doc_type)
                print("NUM DOC :::::::::::: ",num_doc)
                print("RANDOM NUMBER :::::::::::: ",str(new_random_number))
                pre_code_uid = rec.repository_pe.shortcut + str(current_year) + str(current_month) + str(current_day) + str(rec.company_id.nif) + led + doc_type + num_doc + str(new_random_number)
                pre_code_uid = int(pre_code_uid)
                _logger.info("PRE CODE UID::::::::::::::::::::::::::: - %s ",pre_code_uid)
                luhn_digit = calculate_luhn(pre_code_uid)
                _logger.info("LUHN DIGIT::::::::::::::::::::::::::: - %s ",luhn_digit)
                code_uid = 'CV' + str(pre_code_uid) + str(luhn_digit)
                _logger.info("CODE UID::::::::::::::::::::::::::: - %s ",code_uid)
                rec.write({'code_uid':code_uid,'dfe_number':dfe_number})

            if not rec.dfe_invoice_date:
                dt = datetime.now()
                date_string = dt.strftime("%Y-%m-%d %H:%M:%S")
                dfe_invoice_date = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
                rec.write({'dfe_invoice_date':dfe_invoice_date})
        #raise(_('Test!!!!!!!!!!!!!!'))
        return True

    def action_print_dfa(self):
        return self.env.ref('account_edi_efatura.action_report_dfa').report_action(self)

    def action_post(self):
        _logger.info("ACTION POST:::::::::::::::::::::::::::")
        result = super(AccountMove, self).action_post()
        '''if (not self.code_uid or not self.dfe_invoice_date) and not self.imported and not self.invoice_sent:
            #if self.move_type in ('out_invoice','out_refund'):
            if self.move_type in ('out_invoice'):
                _logger.info("ACTION POST - GET EFATURA DATA:::::::::::::::::::::::::::")
                efatura_data = self.generate_efatura_data()'''
        return result

    def validate_nif_name(self):
        _logger.info("VALIDATE NIF NAME:::::::::::::::::::::::::::")
        #raise(_('Test!!!!!!!!!!!!!!'))
        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_nif_search_url = current_company.dfe_nif_search_url
        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False

        return_value = False
        if self.partner_id.nif:
            dfe_base_req_url = dfe_nif_search_url + '?TaxId=' + self.partner_id.nif
            _logger.info("REQUEST URL::::::::::::::::::::::::::: - %s", dfe_base_req_url)
            response = requests.get(dfe_base_req_url, verify=False, headers={'accept': 'application/json','cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret})
            _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
            _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

            content = json.loads(response.text)
            succeeded = content.get('succeeded')
            
            if succeeded:
                payload = content.get('payload')
                try:
                    if len(payload)>0:
                        payload_dict = payload[0]
                        tin_name = payload_dict.get('Name')
                        tin_name = tin_name.replace('Ã‰','É')
                        tin_name = tin_name.replace('Ã‡','Ç')
                        tin_name = tin_name.replace('ÃŠ','Ê')
                        tin_name = tin_name.replace('Ãš','Ú')
                        tin_name = tin_name.replace('Ã”','Ô')
                        tin_name = tin_name.replace('Ã‚','Â')
                        tin_name = tin_name.replace('Ãƒ','Ã')
                        tin_name = tin_name.replace('Ã“','Ó')
                        tin_name = tin_name.replace('Âª','ª')
                        if self.partner_id.name == tin_name:
                            return_value = True
                    else:
                        if "messages" in response.text:
                            messages = content.get('messages')
                            if len(messages)>0:
                                for item in messages:
                                    message_description = item.get('description')
                                    if 'erro 401' in message_description:
                                        raise ValidationError(_('The server returned error 401. Please, try again!'))
                        else:
                            raise ValidationError(_('An error ocurred calling the service to validate NIF name!'))
                except Exception:
                    #raise ValidationError(_('An error ocurred calling the service to validate NIF name! #2'))
                    _logger.debug("An error ocurred calling the service to validate NIF name!")
        return return_value

    def pre_validate_document(self,move):
        _logger.info("PRE VALIDATE DOCUMENT:::::::::::::::::::::::::::")
        if move.move_type in ['out_invoice','out_refund']:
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

            if move.move_type in ['out_invoice','out_refund']:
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
                    '''if not move.validate_nif_name():
                        raise ValidationError(_('Customer Name does not match the DNRE NIF Name!'))'''
                    try:
                        move.validate_nif_name()
                    except Exception:
                        pass

                if move.partner_id.street and len(move.partner_id.street) > 100:
                    raise ValidationError(_('Customer Address has more than 100 characters!'))
                if move.partner_id.phone and len(move.partner_id.phone) > 20:
                    raise ValidationError(_('Customer Phone has more than 20 digits! Please, insert only one number and remove spaces and other special characters.'))
                if move.partner_id.mobile and len(move.partner_id.mobile) > 20:
                    raise ValidationError(_('Customer Mobile has more than 20 digits! Please, insert only one number and remove spaces and other special characters.'))
                if move.partner_id.website and len(move.partner_id.website) > 256:
                    raise ValidationError(_('Customer Website has more than 256 characters!'))

            if not move.invoice_line_ids:
                raise ValidationError(_('You need to add a line before confirming!'))
            else:
                for inv_line in move.invoice_line_ids:
                    if not inv_line.product_id:
                        raise ValidationError(_('There is a line without a product!'))
                    else:
                        if not inv_line.product_id.default_code:
                            raise ValidationError(_('Product %s is missing internal reference', inv_line.product_id.name))
                    if inv_line.tax_id:
                        if inv_line.tax_id.dfe_code_type_tax_id.shortcut == 'NA':
                            if not inv_line.dfe_reason_not_settlement_tax_id:
                                raise ValidationError(_('There is an tax exempt product with no reason for non-settlement!'))
        return True

    def _post(self, soft=True):
        _logger.info("POST MOVE:::::::::::::::::::::::::::")
        # OVERRIDE
        # Set the electronic document to be posted and post immediately for synchronous formats.
        posted = super()._post(soft=soft)
        context,dfe_payment = self.env.context, False
        print("CONTEXT:::::::::::::::::::::::::::::::::::::::::::::::::: ",context)
        if 'active_id' in context or 'active_ids' in context:
            print("#1 ################################")
            if 'active_model' in context:
                print("#1.1 ################################")
                if context['active_model'] == 'account.move':
                    print("#1.2 ################################")
                    if 'active_id' in context:
                        print("#1.3 ################################")
                        active_id = context['active_id']
                        invoice = self.env['account.move'].browse(active_id)
                        if invoice.move_type == 'out_invoice':
                            dfe_payment = True
                    if 'active_ids' in context:
                        print("#1.4 ################################")
                        active_id = context['active_ids'][0]
                        invoice = self.env['account.move'].browse(active_id)
                        if invoice.move_type == 'out_invoice':
                            dfe_payment = True
                elif context['active_model'] == 'account.move.line':
                    print("#2.1 ################################")
                    if 'active_id' in context:
                        print("#2.2 ################################")
                        active_id = context['active_id']
                        invoice = self.env['account.move'].browse(active_id)
                        if invoice.move_type == 'out_invoice':
                            dfe_payment = True
                    if 'active_ids' in context:
                        print("#2.3 ################################")
                        active_id = context['active_ids'][0]
                        invoice_line = self.env['account.move.line'].search([('move_id','=',active_id)],limit=1)
                        if invoice_line.move_id.move_type == 'out_invoice':
                            dfe_payment = True
                    
            else:
                print("#1.5 ################################")
                if 'active_id' in context:
                    print("#1.6 ################################")
                    active_id = context['active_id']
                    invoice = self.env['account.move'].browse(active_id)
                    if invoice.move_type == 'out_invoice':
                        dfe_payment = True
                if 'active_ids' in context:
                    print("#1.7 ################################")
                    active_id = context['active_ids'][0]
                    invoice_line = self.env['account.move.line'].search([('move_id','=',active_id)],limit=1)
                    if invoice_line.move_id.move_type == 'out_invoice':
                        dfe_payment = True

        edi_document_vals_list = []
        for move in posted:
            _logger.info("MOVE TYPE::::::::::::::::::::::::::: - %s", move.move_type)
            _logger.info("PAYMENT MOVE TYPE::::::::::::::::::::::::::: - %s", move.origin_payment_id.move_id.move_type)
            _logger.info("MOVE IMPORTED::::::::::::::::::::::::::: - %s", move.imported)
            _logger.info("MOVE INVOICE SENT::::::::::::::::::::::::::: - %s", move.invoice_sent)
            _logger.info("MOVE INVOICE DELIVERED11::::::::::::::::::::::::::: - %s", move.invoice_delivered)
            if not move.imported and not move.invoice_sent:
                dt = datetime.now()
                date_string = dt.strftime("%Y-%m-%d %H:%M:%S")

                current_date_tz = self.convert_TZ_UTC(date_string)
            
                today = current_date_tz.date()
                #today = datetime.now().date()
                _logger.info("NOT IMPORTED AND NOT SENT:::::::::::::::::::::::::::")
                if (not move.invoice_date or move.invoice_date < today or move.invoice_date > today) and move.move_type in ['out_invoice', 'out_refund']:
                    if not move.invoice_date_due or move.invoice_date_due < today:
                        move.invoice_date_due = today
                    move.invoice_date = today
                    _logger.info("NEW INVOICE DATE::::::::::::::::::::::::::: - %s", move.invoice_date)
                    #move.with_context(check_move_validity=False)._onchange_invoice_date()
                self.pre_validate_document(move)
                _logger.info("PAYMENT ID::::::::::::::::::::::::::: - %s", move.origin_payment_id.id)
                _logger.info("INVOICE RECEIPT::::::::::::::::::::::::::: - %s", move.invoice_receipt)
                _logger.info("SALES RECEIPT::::::::::::::::::::::::::: - %s", move.sales_receipt)
                _logger.info("DFE PAYMENT::::::::::::::::::::::::::: - %s", dfe_payment)
                if move.move_type in ['out_invoice','out_refund'] and not move.invoice_receipt:
                    _logger.info("#1:::::::::::::::::::::::::::")
                    if not move.invoice_delivered:
                        _logger.info("WILL CALL EXPORT FATURA #1:::::::::::::::::::::::::::")
                        if not move.code_uid or not move.dfe_invoice_date:
                            efatura_data = self.generate_efatura_data()
                        attachment = self._export_efatura(move)
                        edi_documents = self.env['account.efatura.document'].search([('move_id', '=', move.id)])
                        _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                        for doc in edi_documents:
                            _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                            doc.unlink()
                        vals = {
                            'move_id':move.id,
                            'attachment_id':attachment.id,
                            'state':'to_send',
                            'error':'',
                        }
                        new_edi_document = self.env['account.efatura.document'].create(vals)
                        send_efatura = move.action_send_efatura()
                        count = 1

                elif move.move_type in ['out_invoice'] and move.invoice_receipt:
                    _logger.info("#2:::::::::::::::::::::::::::")
                    pay_invoice_receipt = move.action_pay_invoice_receipt()
                    if not move.invoice_delivered:
                        _logger.info("WILL CALL EXPORT FATURA #2:::::::::::::::::::::::::::")
                        if not move.code_uid or not move.dfe_invoice_date:
                            efatura_data = self.generate_efatura_data()
                        attachment = self._export_efatura(move)
                        edi_documents = self.env['account.efatura.document'].search([('move_id', '=', move.id)])
                        _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                        for doc in edi_documents:
                            _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                            doc.unlink()
                        vals = {
                            'move_id':move.id,
                            'attachment_id':attachment.id,
                            'state':'to_send',
                            'error':'',
                        }
                        new_edi_document = self.env['account.efatura.document'].create(vals)
                        send_efatura = move.action_send_efatura()
                        count = 1
                                
                elif move.move_type in ['out_receipt'] and move.sales_receipt:
                    _logger.info("#3:::::::::::::::::::::::::::")
                    pay_invoice_receipt = move.action_pay_invoice_receipt()
                    if not move.invoice_delivered:
                        _logger.info("WILL CALL EXPORT FATURA #3:::::::::::::::::::::::::::")
                        if not move.code_uid or not move.dfe_invoice_date:
                            efatura_data = self.generate_efatura_data()
                        attachment = self._export_efatura(move)
                        edi_documents = self.env['account.efatura.document'].search([('move_id', '=', move.id)])
                        _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                        for doc in edi_documents:
                            _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                            doc.unlink()
                        vals = {
                            'move_id':move.id,
                            'attachment_id':attachment.id,
                            'state':'to_send',
                            'error':'',
                        }
                        new_edi_document = self.env['account.efatura.document'].create(vals)
                        send_efatura = move.action_send_efatura()
                        count = 1
                                    
                elif move.move_type in ['entry'] and move.origin_payment_id and not move.invoice_receipt and not move.sales_receipt and dfe_payment and not move.history_document:
                    _logger.info("#4:::::::::::::::::::::::::::")
                    if not move.origin_payment_id.payment_sent:
                        _logger.info("WILL CALL EXPORT RECEIPT #3:::::::::::::::::::::::::::")
                        if not move.code_uid or not move.dfe_invoice_date:
                            efatura_data = self.generate_payment_efatura_data()
                elif move.move_type in ['entry'] and move.origin_payment_id and not move.invoice_receipt and not move.sales_receipt and move.history_document:
                    _logger.info("#5:::::::::::::::::::::::::::")
                    if not move.origin_payment_id.payment_sent:
                        _logger.info("WILL CALL EXPORT RECEIPT #4:::::::::::::::::::::::::::")
                        if not move.code_uid or not move.dfe_invoice_date:
                            efatura_data = self.generate_efatura_data_old_documents()

                if move.journal_id:
                    _logger.info("CREATE. PRINT JOURNAL::::::::::::::::::::::::::: - %s ",move.journal_id.id)
                    if move.journal_id.dfe_doc_type_id.shortcut == '2':
                        _logger.info("WILL CHANGE INVOICE RECEIPT TO TRUE:::::::::::::::::::::::::::")
                        move.write({'invoice_receipt':True})

        #raise ValidationError(_('Test!!!!!!!!!!!!!!'))
                            
        return posted

    def action_create_efatura(self):
        res = {}
        for rec in self:
            if not rec.code_uid or not rec.dfe_invoice_date:
                efatura_data = rec.generate_efatura_data()
            if rec.move_type in ['out_invoice','out_refund']:
                _logger.info("WILL CALL EXPORT FATURA #2:::::::::::::::::::::::::::")
                attachment = self._export_efatura(rec)
                edi_documents = self.env['account.efatura.document'].search([('move_id', '=', rec.id)])
                _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                for doc in edi_documents:
                    _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                    doc.unlink()
                vals = {
                    'move_id':rec.id,
                    'attachment_id':attachment.id,
                    'state':'to_send',
                    'error':'',
                }
                new_edi_document = self.env['account.efatura.document'].create(vals)
        return res

    def action_send_efatura(self):
        _logger.info("WILL SEND EFATURA:::::::::::::::::::::::::::")
        #raise ValidationError(_('Test!!!!!!!!!!!!!!'))
        res = {}
        
        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_base_req_url = current_company.dfe_base_req_url + '/dfe'
        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'
        
        service_response = 0
        for rec in self:
            file = path + rec.code_uid + '.xml'
            files = {'file':open(file,'rb')}
            try:
                response = requests.post(dfe_base_req_url, verify=False, headers={ 'cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret},files=files)
                _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
                _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

                xmlDict = {}
                root = ET.fromstring(response.content)
                if root.tag == 'Responses':
                    for resp in root.findall('Response'):
                        attrs = resp.get('Succeeded')
                        service_response = 1

                        efatura_content = b''
                        for res in rec.efatura_document_ids:
                            efatura_content = res.efatura_content
                        
                        if attrs == 'true':
                            try:
                                authorization_datetime = resp.find('AuthorizedDateTime').text
                                authorization_datetime = authorization_datetime.replace('T',' ')
                                authorization_datetime_list = authorization_datetime.split('.')
                                authorization_datetime = authorization_datetime_list[0]
                            except Exception:
                                authorization_datetime = False
                            
                            vals = {
                                'move_id':rec.id,
                                'type':'emission',
                                'state':'success',
                                'authorization_datetime':authorization_datetime,
                                'efatura_content':efatura_content,
                            }
                            new_edi_request = self.env['account.efatura.request'].create(vals)
                            
                        else:
                            for msgs in resp.findall('Messages'):
                                for msg in msgs.findall('Message'):
                                    try:
                                        msg_source = msg.find('Source').text
                                    except Exception:
                                        msg_source = ''
                                    try:
                                        msg_type = msg.find('Type').text
                                    except Exception:
                                        msg_type = ''
                                    try:
                                        msg_code = msg.find('Code').text
                                    except Exception:
                                        msg_code = ''
                                    try:
                                        msg_datetime = msg.find('DateTime').text
                                    except Exception:
                                        msg_datetime = False
                                    try:
                                        msg_description = msg.find('Description').text
                                    except Exception:
                                        msg_description = ''

                            if 'erro 401' in msg_description:
                                raise ValidationError(_('The server returned error 401. Please, try again!'))

                            if msg_datetime:
                                msg_datetime = msg_datetime.replace('T',' ')

                            if msg_code == 'IUD-UK1':
                                vals = {
                                    'move_id':rec.id,
                                    'type':'emission',
                                    'state':'success',
                                }
                            else:
                                vals = {
                                    'move_id':rec.id,
                                    'type':'emission',
                                    'state':'failure',
                                    'message_source':msg_source,
                                    'message_type':msg_type,
                                    'message_datetime':msg_datetime,
                                    'message_code':msg_code,
                                    'message_description':msg_description,
                                    'efatura_content':efatura_content,
                                }
                            new_edi_request = self.env['account.efatura.request'].create(vals)
                    
                else:
                    _logger.info("IF ROOT TAG NOT Responses::::::::::::::::::::::::::: - %s", root.tag)
                    for resp in root.findall('Messages'):
                        #attrs = resp.get('Succeeded')
                        attrs = 'false'
                        service_response = 1

                        efatura_content = b''
                        for res in rec.efatura_document_ids:
                            efatura_content = res.efatura_content
                        
                        for msg in resp.findall('Message'):
                            try:
                                msg_source = msg.find('Source').text
                            except Exception:
                                msg_source = ''
                            try:
                                msg_type = msg.find('Type').text
                            except Exception:
                                msg_type = ''
                            try:
                                msg_code = msg.find('Code').text
                            except Exception:
                                msg_code = ''
                            try:
                                msg_datetime = msg.find('DateTime').text
                            except Exception:
                                msg_datetime = False
                            try:
                                msg_description = msg.find('Description').text
                            except Exception:
                                msg_description = ''

                        if 'erro 401' in msg_description:
                            raise ValidationError(_('The server returned error 401. Please, try again!'))

                        if msg_datetime:
                            msg_datetime = msg_datetime.replace('T',' ')

                        if msg_code == 'IUD-UK1':
                            vals = {
                                'move_id':rec.id,
                                'type':'emission',
                                'state':'success',
                            }
                        else:
                            vals = {
                                'move_id':rec.id,
                                'type':'emission',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                                'efatura_content':efatura_content,
                            }
                        new_edi_request = self.env['account.efatura.request'].create(vals)
                    
            except Exception:
                #raise ValidationError(_('Something went wrong!!!!'))
                pass
        return service_response

    def _export_efatura(self, invoice):
        _logger.info("EXPORT EFATURA:::::::::::::::::::::::::::")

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
                

        #self.ensure_one()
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
        for i, line in enumerate(invoice.invoice_line_ids.filtered(lambda l: l.display_type=='product')):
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

        print("INVOICE LINE VALUES::::::::::::::::::::::::::::::::::::::::::::::::::")
        print(template_values['invoice_line_values'])
        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"
        if invoice.move_type == 'out_invoice' and not invoice.invoice_receipt:
            if invoice.debit_origin_id:
                template = self.env.ref('account_edi_efatura.account_debit_note_efatura_export')
            else:
                template = self.env.ref('account_edi_efatura.account_invoice_efatura_export')
        elif invoice.move_type == 'out_invoice' and invoice.invoice_receipt:
            template = self.env.ref('account_edi_efatura.account_invoice_receipt_efatura_export')
        elif invoice.move_type == 'out_receipt' and invoice.sales_receipt:
            template = self.env.ref('account_edi_efatura.account_sales_receipt_efatura_export')
        elif invoice.move_type == 'out_refund' and not invoice.is_return_note:
            template = self.env.ref('account_edi_efatura.account_credit_note_efatura_export')
        elif invoice.move_type == 'out_refund' and invoice.is_return_note:
            template = self.env.ref('account_edi_efatura.account_return_note_efatura_export')
        xml_name = '%s.xml' % (invoice.code_uid.replace('/', '_'))

        rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
        xml_content += rendered_content.encode('utf-8')                

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)
    
        return self.env['ir.attachment'].create({
            'name': xml_name,
            'datas': base64.encodebytes(xml_content),
            'mimetype': 'application/xml'
        })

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

        xml_content += self.env.ref('account_edi_efatura.account_receipt_efatura_export')._render(template_values)
        xml_name = '%s.xml' % (payment.code_uid.replace('/', '_'))

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'

        parser = etree.XMLParser(remove_blank_text=True)
        elem = etree.XML(xml_content, parser=parser)
        print(etree.tostring(elem))
        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"
        xml_content += etree.tostring(elem)

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)

        return self.env['ir.attachment'].create({
            'name': xml_name,
            'datas': base64.encodebytes(xml_content),
            'mimetype': 'application/xml'
        })

    def _create_invoice_receipt_payment_vals(self,available_lines,journal_id):
        #print("CREATE INVOICE RECEIPT PAYMENT VALS:::::::::::::::::::::::::::::::::::::::::::::::::::::")
            
        payment_vals = {
            'date': self.invoice_date,
            'amount': self.amount_total,
            'payment_type': 'inbound',
            'partner_type': 'customer',
            'memo': self.name,
            'journal_id': journal_id,
            'currency_id': self.currency_id.id,
            'partner_id': self.partner_id.id,
            #'partner_bank_id': self.partner_bank_id.id,
            #'payment_method_id': self.payment_method_id.id,
            'destination_account_id': available_lines[0].account_id.id
        }

        return payment_vals

    def action_pay_invoice_receipt(self):
        #print("PAY INVOICE RECEIPT::::::::::::::::::::::::::: ")

        for rec in self:
            # Keep lines having a residual amount to pay.
            available_lines = self.env['account.move.line']
            for line in rec.line_ids:
                #print("FOR LINE::::::::::::::::::::::::::: ",line.id)
                if line.move_id.state != 'posted':
                    raise UserError(_("You can only register payment for posted journal entries."))

                if line.account_type not in ('asset_receivable', 'liability_payable'):
                    continue
                if line.currency_id:
                    if line.currency_id.is_zero(line.amount_residual_currency):
                        continue
                else:
                    if line.company_currency_id.is_zero(line.amount_residual):
                        continue
                available_lines |= line
                #print("AVAILABLE LINES::::::::::::::::::::::::::: ",available_lines)

            # Check.
            if not available_lines:
                raise UserError(_("You can't register a payment because there is nothing left to pay on the selected journal items."))
            if len(rec.line_ids.company_id) > 1:
                raise UserError(_("You can't create payments for entries belonging to different companies."))
            if len(set(available_lines.mapped('account_type'))) > 1:
                raise UserError(_("You can't register payments for journal items being either all inbound, either all outbound."))

            to_reconcile = []
            to_reconcile.append(available_lines)
            
            journal_id = rec.payment_journal_id.id
                            
            payment_vals = self._create_invoice_receipt_payment_vals(available_lines,journal_id)
            payment_vals_list = [payment_vals]

            payments = self.env['account.payment'].create(payment_vals_list)
            payments.action_post()
            
            #print("TO RECONCILE:::::::::::::::::::::::::::::::::::::::::: ",to_reconcile)
            domain = [('account_type', 'in', ('asset_receivable', 'liability_payable')), ('reconciled', '=', False)]
            for payment, lines in zip(payments, to_reconcile):
                payment_lines = payment.move_id.line_ids.filtered_domain(domain)
                for account in payment_lines.account_id:
                    #print("PAYMENT LINES:::::::::::::::::::::::::::::::::::::::::: ",payment_lines)
                    #print("LINES:::::::::::::::::::::::::::::::::::::::::: ",lines)
                    (payment_lines + lines)\
                        .filtered_domain([('account_id', '=', account.id), ('reconciled', '=', False)])\
                        .reconcile()

        return True

    def action_create_return_note(self):
        self.ensure_one()

        if self.move_type != 'out_invoice':
            raise UserError(
                'A return note can only be created from a customer invoice.'
            )

        return {
            'type': 'ir.actions.act_window',
            'name': _('Create Return Note'),
            'res_model': 'account.move.reversal',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'active_model': 'account.move',
                'active_ids': self.ids,
                'default_is_return_note': True,
            },
        }
    
    def action_create_event(self):
        #print("ACTION CREATE EVENT CONTEXT:::::::::::::::::::::::::::::::::::::::::: ")
        #print(self.env.context)
        return {
            'name': _('Create Event'),
            'res_model': 'efatura.event',
            'view_mode': 'form',
            'context': {
                'active_model': 'account.move',
                'active_ids': self.ids,
                'default_invoice_id': self.id
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_send_dfe(self):
        #print("ACTION SEND DFE CONTEXT:::::::::::::::::::::::::::::::::::::::::: ")
        #print(self.env.context)
        return {
            'name': _('Send DFE'),
            'res_model': 'efatura.contingency',
            'view_mode': 'form',
            'context': {
                'active_model': 'account.move',
                'active_ids': self.ids,
                'default_invoice_id': self.id
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_mark_as_sent(self):
        for rec in self:
            vals = {
                'move_id':rec.id,
                'type':'emission',
                'state':'success',
            }
            new_edi_request = self.env['account.efatura.request'].create(vals)

    @api.model
    def _get_view(self, view_id=None, view_type='form', **options):
        arch, view = super()._get_view(view_id, view_type, **options)
        
        if view_type == 'form':
            # Fields that should NEVER be readonly (list of exceptions)
            excluded_fnames = {
                'state',
                'id',
                # chatter fields
                'message_ids',
                'message_follower_ids',
                'website_message_ids',
                'access_warning',
                'activity_ids',
            }
            
            for field in arch.iter('field'):
                fname = field.get('name')
                
                # Ignore blacklist fields
                if fname in excluded_fnames:
                    continue
                
                # Determine if we are within a subview (one2many)
                # In this case, the parent's 'state' field is accessed via parent.state.
                parent = field.getparent()
                is_in_subview = False
                while parent is not None:
                    if parent.tag == 'field' and parent.get('name') != fname:
                        is_in_subview = True
                        break
                    parent = parent.getparent()
                
                existing_readonly = field.get('readonly')
                
                # Apply conditional readonly
                if is_in_subview:
                    if existing_readonly:
                        field.set('readonly',f"({existing_readonly}) or (parent.state == 'posted')")
                    else:
                        field.set('readonly',f"({existing_readonly}) or (parent.state == 'posted')")
                else:
                    if existing_readonly:
                        field.set('readonly',f"({existing_readonly}) or (state == 'posted')")
                    else:
                        field.set('readonly', "state == 'posted'")
        
        return arch, view

    @api.model_create_multi
    def create(self, vals_list):
        if self.env.context.get('create_return_note'):
            for vals in vals_list:
                if vals.get('move_type') == 'out_refund':
                    vals['is_return_note'] = True

        return super().create(vals_list)
        
class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    dfe_reason_not_settlement_tax_id = fields.Many2one('efatura.domain',string='Reasons for Non-Settlement of Tax',domain=[('domain', '=', 'motivo_nao_liquidacao_imposto')], copy=True)
    dfe_reason_not_settlement_tax_mandatory = fields.Boolean(string='Reasons for Non-Settlement of Tax',compute='_get_no_tax_reason_desc',index=True)
    tax_id = fields.Many2one('account.tax',string='Tax ID',compute='_get_tax_id',index=True,store=True)

    @api.depends('tax_ids')
    def _get_no_tax_reason_desc(self):
        for rec in self:
            dfe_reason_not_settlement_tax_mandatory = False
            if rec.tax_ids:
                for res in rec.tax_ids:
                    if res.dfe_code_type_tax_id.shortcut == 'NA':
                        dfe_reason_not_settlement_tax_mandatory = True
            
            rec.dfe_reason_not_settlement_tax_mandatory = dfe_reason_not_settlement_tax_mandatory

    @api.depends('tax_ids')
    def _get_tax_id(self):
        for rec in self:
            tax_id = False
            if rec.tax_ids:
                for res in rec.tax_ids:
                    tax_id = res.id
            
            rec.tax_id = tax_id

    @api.onchange('product_id')
    def _inverse_product_id(self):
        _logger.info("MY ONCHANGE PRODUCT:::::::::::::::::::::::::::")
        vals = super(AccountMoveLine, self)._inverse_product_id()
        if self.product_id:
            self.dfe_reason_not_settlement_tax_id = self.product_id.dfe_reason_not_settlement_tax_id.id
            '''if self.env.company.apply_discount:
                if self.partner_id.discount_percentage > 0:
                    self.discount = self.partner_id.discount_percentage'''
        return vals
