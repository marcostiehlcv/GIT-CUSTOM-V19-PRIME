from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

import xlwt
#import cStringIO
import base64
import time
from datetime import datetime, timedelta
from datetime import date
from pytz import timezone, UTC
import calendar
import re
import logging

import locale
_logger = logging.getLogger(__name__)

from odoo.tools import formatLang

class account_statement_report(models.TransientModel):
    _name = "account.statement.report"
    _description = "Accounts Statement Report"

    name = fields.Char('Name')
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    journal_ids = fields.Many2many('account.journal', string='Journals', default=lambda self: self.env['account.journal'].search([('company_id', '=', self.company_id.id)]))
    date_from = fields.Date(string='Start Date')
    date_to = fields.Date(string='End Date')
    start_account = fields.Many2one('account.account', string='Start Account',domain=[('internal_type','!=','view')])
    end_account = fields.Many2one('account.account', string='End Account',domain=[('internal_type','!=','view')])
    target_move = fields.Selection([('posted', 'All Posted Entries'),
                                    ('all', 'All Entries'),
                                    ], string='Target Moves', required=True, default='posted')
    file_type = fields.Selection([('xlsx', 'xlsx'),('pdf', 'PDF')], 'File Type', default='xlsx',required=True)
    file = fields.Binary('File')
    opening_movements = fields.Selection([('include', 'Include opening movements'), ('exclude', 'Exclude opening movements')],string='Opening Movements', default='exclude',required=True)
    partner_id = fields.Many2one('res.partner', string='Partner')
    account_ids = fields.Many2many('account.account', string='Accounts',domain=[('internal_type','!=','view')])
    own_page = fields.Boolean('Skip Page', default=False)

    @api.onchange('start_account')
    def _onchange_start_account(self):
        for rec in self:
            if rec.start_account:
                rec.account_ids = [(5, 0, 0)]
            else:
                rec.account_ids = rec.account_ids

    def action_print_report(self):
        for wiz in self:
            context = self.env.context
            if wiz.file_type == 'xlsx':
                datas = {'ids': context.get('active_ids', [])}
                datas['model'] = 'account.statement.report'
                datas['form'] = self.read()[0]
                for field in datas['form'].keys():
                    if isinstance(datas['form'][field], tuple):
                        datas['form'][field] = datas['form'][field][0]

                return self.env.ref('primeerp_account_reports.account_statement_report_xlsx').report_action(self, data=datas)
            else:
                return self.env.ref('primeerp_account_reports.action_report_prime_account_statement').report_action(self)

    def get_current_time(self):
        d = datetime.today() - timedelta(hours=1)
        time_corrected = d.strftime('%H:%M')
        return time_corrected

    def get_accounts(self):
        domain = []
        if self.start_account:
            domain += [('code', '>=', self.start_account.code)]
        if self.end_account:
            domain += [('code', '<=', self.end_account.code)]

        accounts = self.env['account.account'].search(domain)
        return accounts
        
    def get_account_movements(self, start_date,end_date,opening_movements):

        domain = []
        domain += [('old_account','!=',True)]
        domain += [('code','!=','0')]
        domain += [('internal_type','!=','view')]
        if self.start_account:
            domain += [('code', '>=', self.start_account.code)]
        if self.end_account:
            domain += [('code', '<=', self.end_account.code)]

        accounts = self.env['account.account'].search(domain,order='sequence')

        return_rows = ''

        for ac in accounts:
            account_id = ac.id            
            ac_balance = 0.0
            
            domain = []
            domain += [('account_id','=',account_id)]
            domain += [('date','>=',start_date)]
            domain += [('date','<=',end_date)]
            domain += [('parent_state','=','posted')]

            partner_id = False
            if self.partner_id:
                partner_id = self.partner_id.id
                domain += [('partner_id','=',self.partner_id.id)]

            if self.journal_ids:
                domain += [('journal_id','in',self.journal_ids.ids)]

            if self.account_ids:
                domain += [('account_id','in',self.account_ids.ids)]

            if not opening_movements:
                domain += [('journal_code','!=','AB')]

            _logger.info("ACCOUNT:::::::::::::::: - %s"%(account_id))
            _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

            account_movements = self.env['account.move.line'].search(domain,order='date')

            _logger.info("LEN MOVEMENTS:::::::::::::::: - %s"%(len(account_movements)))

            if len(account_movements) > 0:
                return_rows +="""<tr>"""
                
                return_rows += """<td style="font-weight:bold;">""" + ac.code + """</td>"""
                return_rows += """<td style="font-weight:bold;">""" + ac.name + """</td>"""
                return_rows += """<td colspan="3" style="text-align:right;font-weight:bold;">""" + _('Current Balance') + """</td>"""
                return_rows += """</tr>"""

                for rec in account_movements:
                    return_rows +="""<tr>"""
                    
                    account_debit = self.get_printable_data(rec.debit)
                    account_credit = self.get_printable_data(rec.credit)
                    ac_balance += rec.debit - rec.credit
                    account_balance = self.get_printable_data(ac_balance)
                    
                    date_string = rec.date.strftime("%d/%m/%Y")
                    
                    return_rows += """<td>""" + date_string + """</td>"""
                    return_rows += """<td>""" + rec.move_name + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_debit) + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_credit) + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_balance) + """</td>"""
                    return_rows += """</tr>"""

                total_account_debit, total_account_credit, total_account_balance = self.get_account_data(ac.id,start_date,end_date,opening_movements,self.account_ids,partner_id,self.journal_ids)

                prt_total_account_debit = self.get_printable_data(total_account_debit)
                prt_total_account_credit = self.get_printable_data(total_account_credit)
                prt_total_account_balance = self.get_printable_data(total_account_balance)
                    
                return_rows +="""<tr>"""
                return_rows += """<td></td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + _('Total Subaccount') + """</td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_account_debit) + """</td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_account_credit) + """</td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_account_balance) + """</td>"""
                return_rows += """</tr>"""
                
        return return_rows

    def get_account_movements_own_page(self, start_date,end_date,opening_movements):

        domain = []
        domain += [('old_account','!=',True)]
        domain += [('code','!=','0')]
        domain += [('internal_type','!=','view')]
        if self.start_account:
            domain += [('code', '>=', self.start_account.code)]
        if self.end_account:
            domain += [('code', '<=', self.end_account.code)]

        accounts = self.env['account.account'].search(domain,order='sequence')

        return_rows = ''

        for ac in accounts:
            account_id = ac.id            
            ac_balance = 0.0
            
            domain = []
            domain += [('account_id','=',account_id)]
            domain += [('date','>=',start_date)]
            domain += [('date','<=',end_date)]
            domain += [('parent_state','=','posted')]

            if self.journal_ids:
                domain += [('journal_id','in',self.journal_ids.ids)]

            if self.account_ids:
                domain += [('account_id','in',self.account_ids.ids)]

            if not opening_movements:
                domain += [('journal_code','!=','AB')]

            _logger.info("ACCOUNT:::::::::::::::: - %s"%(account_id))
            _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

            account_movements = self.env['account.move.line'].search(domain,order='date')

            _logger.info("LEN MOVEMENTS:::::::::::::::: - %s"%(len(account_movements)))

            if len(account_movements) > 0:
                return_rows +="""<div class="page">"""
                return_rows +="""<h2>""" + _('Account Statement') + """</h2>"""
                return_rows +="""<div class="row mt32">"""
                return_rows +="""<div class="col-6">"""
                return_rows +="""<p>"""
                if start_date:
                    start_date_string = start_date.strftime("%d/%m/%Y")
                    return_rows +="""<strong>""" +_('Date from:') + """</strong>""" + start_date_string + """<br/>"""
                if end_date:
                    end_date_string = end_date.strftime("%d/%m/%Y")
                    return_rows +="""<strong>""" +_('Date to:') + """</strong>""" + end_date_string
                return_rows +="""</p>"""
                if self.journal_ids:
                    return_rows +="""<p><strong>""" +_('Journals:') + """</strong> """ + self.get_journals_name() + """</p>"""
                return_rows +="""<br/>"""
                return_rows +="""</div>"""
                return_rows +="""</div>"""

                return_rows +="""<table class="table table-sm table-reports">"""
                return_rows +="""<thead>"""
                return_rows +="""<tr>"""
                return_rows +="""<th width="10%">""" + _('Date') + """</th>"""
                return_rows +="""<th width="60%">""" + _('Move') + """</th>"""
                return_rows +="""<th width="10%" class="text-right">""" + _('Debit') + """</th>"""
                return_rows +="""<th width="10%" class="text-right">""" + _('Credit') + """</th>"""
                return_rows +="""<th width="10%" class="text-right">""" + _('Balance') + """</th>"""
                return_rows +="""</tr>"""
                return_rows +="""</thead>"""
                return_rows +="""<tbody>"""

                return_rows +="""<tr>"""               
                return_rows += """<td style="font-weight:bold;">""" + ac.code + """</td>"""
                return_rows += """<td style="font-weight:bold;">""" + ac.name + """</td>"""
                return_rows += """<td colspan="3" style="text-align:right;font-weight:bold;">""" + _('Current Balance') + """</td>"""
                return_rows += """</tr>"""

                for rec in account_movements:
                    return_rows +="""<tr>"""
                    
                    account_debit = self.get_printable_data(rec.debit)
                    account_credit = self.get_printable_data(rec.credit)
                    ac_balance += rec.debit - rec.credit
                    account_balance = self.get_printable_data(ac_balance)
                    
                    date_string = rec.date.strftime("%d/%m/%Y")
                    
                    return_rows += """<td>""" + date_string + """</td>"""
                    return_rows += """<td>""" + rec.move_name + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_debit) + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_credit) + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_balance) + """</td>"""
                    return_rows += """</tr>"""

                total_account_debit, total_account_credit, total_account_balance = self.get_account_data(ac.id,start_date,end_date,opening_movements,self.account_ids,self.journal_ids)

                prt_total_account_debit = self.get_printable_data(total_account_debit)
                prt_total_account_credit = self.get_printable_data(total_account_credit)
                prt_total_account_balance = self.get_printable_data(total_account_balance)
                    
                return_rows +="""<tr>"""
                return_rows += """<td></td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + _('Total Subaccount') + """</td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_account_debit) + """</td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_account_credit) + """</td>"""
                return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_account_balance) + """</td>"""
                return_rows += """</tr>"""
                
                return_rows +="""</tbody>"""
                return_rows +="""</table>"""
                return_rows +="""</div>"""
                return_rows +=""" <p style="page-break-before:always;"> </p>"""

        return return_rows

    def get_account_data(self,account_id, start_date, end_date,opening_movements,account_ids,partner_id,journal_ids):
        balance = 0.0
        credit = 0.0
        debit = 0.0

        account = self.env['account.account'].browse(account_id)
        default_domain = account._move_domain_get()
        
        sub_accounts = account.with_context({'show_parent_account':True}).search([('id','child_of',[account_id])])
        #_logger.info("LEN SUB ACCOUNT:::::::::::::::: - %s"%(len(sub_accounts)))
        search_domain = default_domain[:]
        search_domain.insert(0,('account_id','in',sub_accounts.ids))
        search_domain.insert(0,('parent_state','!=','draft'))
        search_domain.insert(0,('parent_state','!=','cancel'))
        search_domain.insert(0,('date','>=',start_date))
        search_domain.insert(0,('date','<=',end_date))
        
        if opening_movements == 'exclude':
            search_domain.insert(0,('journal_code','!=','AB'))

        if partner_id:
            search_domain.insert(0,('partner_id','=',partner_id))

        if account_ids:
            search_domain.insert(0,('account_id','in',account_ids.ids))

        if journal_ids:
            search_domain.insert(0,('journal_id','in',journal_ids.ids))

        #_logger.info("DOMAIN:::::::::::::::: - %s"%(search_domain))
        for aml in self.env['account.move.line'].search(search_domain):
            #_logger.info("ACCOUNT CODE:::::::::::::::: - %s"%(aml.account_id.code))
            balance += aml.debit - aml.credit
            credit += aml.credit
            debit += aml.debit
        
        return debit, credit, balance

    def get_accounts_name(self):
        account_names = ', '.join(self.account_ids.mapped('name'))
        return account_names

    def get_journals_name(self):
        journal_names = ', '.join(self.journal_ids.mapped('name'))
        return journal_names

    def get_printable_data(self,amount):
        amount = round(amount,2)
        formatted_amount = ''
        if amount == 0.0:
            formatted_amount = ''
        else:
            formatted_amount = self.myformatLang(amount, digits=2,lang_code='pt_PT')
        return formatted_amount


    def myformatLang(self, value, digits=None, grouping=True, monetary=False, lang_code='en_US'):
        if isinstance(value, str) and not value:
            return ''

        lang_obj = self.env['res.lang'].search([('code', '=', lang_code)], limit=1)

        if lang_obj:
            res = lang_obj[0].format('%.' + str(digits) + 'f', value, grouping=grouping, monetary=monetary)
            return res

        return ''
