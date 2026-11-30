# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, tools, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT, float_repr
from odoo.exceptions import UserError

from datetime import datetime, date
from lxml import etree
from PyPDF2 import PdfFileReader
import base64
import logging

_logger = logging.getLogger(__name__)

class AccountJournal(models.Model):
    _inherit = 'account.journal'

    dfe_led_id = fields.Many2one('efatura.led',string='LED', copy=False)
    dfe_doc_type_id = fields.Many2one('efatura.domain',string='Document Type',domain=[('domain', '=', 'tipo_documento_dfe')], copy=False)
    dfe_led_code = fields.Char(related='dfe_led_id.code',string='LED Code',store=True)
    dfe_doc_type_code = fields.Char(related='dfe_doc_type_id.shortcut',string='Document Type Code',store=True)
    invoice_receipt_payment_journal = fields.Boolean(string='Invoice-Receipt Payment Journal', default=False)
    sales_receipt_payment_journal = fields.Boolean(string='Sales Receipt Payment Journal', default=False)

    @api.onchange('dfe_led_id')
    def _onchange_dfe_led_id(self):
        for rec in self:
            if rec.dfe_led_id:
                rec.code = rec.dfe_led_id.serie
            else:
                rec.code = ''

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):        
        """ This function filters Journals list 
        """
        """ Below section is to filter Journals
        """
        context = self.env.context or {}
        journals = []
        _logger.info("NAME SEARCH CONTEXT::::::::::::::::::::::::::: - %s", context)
        _logger.info("ARGS::::::::::::::::::::::::::: - %s", args)

        if context and 'invoice_journals' in context:
            is_dfe_receipt,is_dfe_credit_note,is_dfe_debit_note,is_dfe_return_note = False,False,False,False
            if 'invoice_type' in context:
                #if context['invoice_type'] in ('out_invoice','out_refund'):
                if context['invoice_type'] in ('out_invoice'):
                    is_dfe_receipt = True
                    is_dfe_credit_note = True
                    is_dfe_debit_note = True
                    is_dfe_return_note = True

            if context['move_type']:
                if context['move_type'] == 'receipt' and not is_dfe_receipt:
                    _logger.info("#1#:::::::::::::::::::::::::::")
                    self.env.cr.execute("""select id from account_journal where dfe_led_id is null and type in ('bank', 'cash') and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                elif context['move_type'] == 'credit_note' and not is_dfe_credit_note:
                    _logger.info("#2#:::::::::::::::::::::::::::")
                    self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                elif context['move_type'] == 'debit_note' and not is_dfe_debit_note:
                    _logger.info("#3#:::::::::::::::::::::::::::")
                    self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                elif context['move_type'] == 'return_note' and not is_dfe_return_note:
                    _logger.info("#3#:::::::::::::::::::::::::::")
                    self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                else:
                    _logger.info("#4#:::::::::::::::::::::::::::")
                    if context['move_type'] in ('in_invoice','in_refund','in_receipt'):
                        _logger.info("#5#:::::::::::::::::::::::::::")
                        self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                        result = self.env.cr.fetchall()
                        if result:
                            for res in result:
                                journals.append(res[0])                        
                    else:
                        _logger.info("#6#:::::::::::::::::::::::::::")
                        doc_type_id = False
                        if context['move_type'] == 'out_invoice':
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_1').id
                            _logger.info("DOC TYPE::::::::::::::::::::::::::: - %s",doc_type_id)
                            if context['invoice_receipt']:
                                doc_type_id = self.env.ref('account_edi_efatura.type_dfe_2').id
                        elif context['move_type'] == 'out_receipt':
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_3').id
                        elif context['move_type'] == 'out_refund':
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_5').id                            
                        elif context['move_type'] == 'receipt' and is_dfe_receipt:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_4').id
                        elif (context['move_type'] == 'credit_note') and is_dfe_credit_note:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_5').id
                        elif context['move_type'] == 'debit_note' and is_dfe_debit_note:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_6').id
                        elif (context['move_type'] == 'return_note') and is_dfe_return_note:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_8').id
                    
                        print("DOC TYPE ID:::::::::::::::::::::::::::: ",doc_type_id)
                        if doc_type_id:
                            self.env.cr.execute("""select id from account_journal where dfe_doc_type_id = %s and company_id=%s and active is true order by sequence"""%(doc_type_id,self.env.company.id))
                            result = self.env.cr.fetchall()
                            if result:
                                for res in result:
                                    journals.append(res[0])
                        else:
                            self.env.cr.execute("""select id from account_journal where company_id=%s and active is true order by sequence"""%(self.env.company.id))
                            result = self.env.cr.fetchall()
                            if result:
                                for res in result:
                                    journals.append(res[0])

                args += [('id','in', journals)]

        if context and ('sales_receipt' in context and 'invoice_receipt' in context):                    
            _logger.info("#7#:::::::::::::::::::::::::::")
            if context['sales_receipt']:
                _logger.info("#8#:::::::::::::::::::::::::::")
                self.env.cr.execute("""select id from account_journal where dfe_led_id is null and type in ('bank', 'cash') and company_id=%s and sales_receipt_payment_journal is true and active is true order by sequence"""%(self.env.company.id))
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        journals.append(res[0])
            if context['invoice_receipt']:
                _logger.info("#9#:::::::::::::::::::::::::::")
                self.env.cr.execute("""select id from account_journal where dfe_led_id is null and type in ('bank', 'cash') and company_id=%s and invoice_receipt_payment_journal is true and active is true order by sequence"""%(self.env.company.id))
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        journals.append(res[0])
            args += [('id','in', journals)]

        #raise UserError(_("Test."))
        _logger.info("ARGS::::::::::::::::::::::::::: - %s", args)

        return super(AccountJournal, self).name_search(name, args, operator=operator, limit=limit)

    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        context = self.env.context or {}
        #print("DEF SEARCH:::::::::::::::::::::::::::::",context)
        if context and 'invoice_journals' in context:
            is_dfe_receipt,is_dfe_credit_note,is_dfe_debit_note,is_dfe_return_note = False,False,False,False
            if 'invoice_type' in context:
                #if context['invoice_type'] in ('out_invoice','out_refund'):
                if context['invoice_type'] in ('out_invoice'):
                    is_dfe_receipt = True
                    is_dfe_credit_note = True
                    is_dfe_debit_note = True
                    is_dfe_return_note = True
                    
            if context['move_type']:
                journals = []

                if context['move_type'] == 'receipt' and not is_dfe_receipt:
                    self.env.cr.execute("""select id from account_journal where dfe_led_id is null and type in ('bank', 'cash') and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                elif (context['move_type'] == 'credit_note' and not is_dfe_credit_note) or (context['move_type'] == 'debit_note' and not is_dfe_debit_note):
                    self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                elif context['move_type'] == 'return_note' and not is_dfe_return_note:
                    _logger.info("#3#:::::::::::::::::::::::::::")
                    self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                    result = self.env.cr.fetchall()
                    if result:
                        for res in result:
                            journals.append(res[0])
                else:
                    if context['move_type'] in ('in_invoice','in_refund','in_receipt'):
                        self.env.cr.execute("""select id from account_journal where type='purchase' and dfe_led_id is null and company_id=%s and active is true order by sequence"""%(self.env.company.id))
                        result = self.env.cr.fetchall()
                        if result:
                            for res in result:
                                journals.append(res[0])                        
                    else:
                        doc_type_id = False
                        if context['move_type'] == 'out_invoice':
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_1').id
                            if context['invoice_receipt']:
                                doc_type_id = self.env.ref('account_edi_efatura.type_dfe_2').id
                        elif context['move_type'] == 'out_receipt':
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_3').id
                        elif context['move_type'] == 'out_refund':
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_5').id                            
                        elif context['move_type'] == 'receipt' and is_dfe_receipt:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_4').id
                        elif (context['move_type'] == 'credit_note') and is_dfe_credit_note:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_5').id
                        elif context['move_type'] == 'debit_note' and is_dfe_debit_note:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_6').id
                        elif (context['move_type'] == 'return_note') and is_dfe_return_note:
                            doc_type_id = self.env.ref('account_edi_efatura.type_dfe_8').id
                    
                        if doc_type_id:
                            self.env.cr.execute("""select id from account_journal where dfe_doc_type_id = %s and company_id=%s and active is true order by sequence"""%(doc_type_id,self.env.company.id))
                            result = self.env.cr.fetchall()
                            if result:
                                for res in result:
                                    journals.append(res[0])
                        else:
                            self.env.cr.execute("""select id from account_journal where company_id=%s and active is true order by sequence"""%(self.env.company.id))
                            result = self.env.cr.fetchall()
                            if result:
                                for res in result:
                                    journals.append(res[0])

                args += [('id','in', journals)]

        if context and ('sales_receipt' in context and 'invoice_receipt' in context):                    
            if context['sales_receipt']:
                self.env.cr.execute("""select id from account_journal where dfe_led_id is null and type in ('bank', 'cash') and company_id=%s and sales_receipt_payment_journal is true and active is true order by sequence"""%(self.env.company.id))
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        journals.append(res[0])
            if context['invoice_receipt']:
                self.env.cr.execute("""select id from account_journal where dfe_led_id is null and type in ('bank', 'cash') and company_id=%s and invoice_receipt_payment_journal is true and active is true order by sequence"""%(self.env.company.id))
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        journals.append(res[0])
            args += [('id','in', journals)]

        if count:
            return super(AccountJournal, self).search_count(args)
        else:
            return super(AccountJournal, self).search(args, offset=offset, limit=limit, order=order)

    @api.model_create_multi
    def create(self, vals):
        if 'dfe_led_id' in vals:
            if vals['dfe_led_id']:
                led = self.env['efatura.led'].browse(vals['dfe_led_id'])
                vals['code'] = led.serie
        return super(AccountJournal, self).create(vals)

    def write(self, vals):
        if 'dfe_led_id' in vals:
            if vals['dfe_led_id']:
                led = self.env['efatura.led'].browse(vals['dfe_led_id'])
                vals['code'] = led.serie
        result = super(AccountJournal, self).write(vals)
