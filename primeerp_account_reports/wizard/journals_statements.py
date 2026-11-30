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

class journal_statement_report(models.TransientModel):
    _name = "journal.statement.report"
    _description = "Journals Statement Report"

    name = fields.Char('Name')
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    journal_ids = fields.Many2many('account.journal', string='Journals', default=lambda self: self.env['account.journal'].search([('company_id', '=', self.company_id.id)]))
    date_from = fields.Date(string='Start Date')
    date_to = fields.Date(string='End Date')
    #start_account = fields.Many2one('account.account', string='Start Account',domain=[('internal_type','!=','view')])
    #end_account = fields.Many2one('account.account', string='End Account',domain=[('internal_type','!=','view')])
    #target_move = fields.Selection([('posted', 'All Posted Entries'),('all', 'All Entries')], string='Target Moves', required=True, default='posted')
    file_type = fields.Selection([('xlsx', 'xlsx'),('pdf', 'PDF')], 'File Type', default='xlsx',required=True)
    file = fields.Binary('File')
    #opening_movements = fields.Selection([('include', 'Include opening movements'), ('exclude', 'Exclude opening movements')],string='Opening Movements', default='exclude',required=True)
    #partner_id = fields.Many2one('res.partner', string='Partner')
    #account_ids = fields.Many2many('account.account', string='Accounts',domain=[('internal_type','!=','view')])
    #own_page = fields.Boolean('Skip Page', default=False)

    '''@api.onchange('start_account')
    def _onchange_start_account(self):
        for rec in self:
            if rec.start_account:
                rec.account_ids = [(5, 0, 0)]
            else:
                rec.account_ids = rec.account_ids'''

    def action_print_report(self):
        for wiz in self:
            context = self.env.context
            if wiz.file_type == 'xlsx':
                datas = {'ids': context.get('active_ids', [])}
                datas['model'] = 'journal.statement.report'
                datas['form'] = self.read()[0]
                for field in datas['form'].keys():
                    if isinstance(datas['form'][field], tuple):
                        datas['form'][field] = datas['form'][field][0]

                return self.env.ref('primeerp_account_reports.journal_statement_report_xlsx').report_action(self, data=datas)
            else:
                return self.env.ref('primeerp_account_reports.action_report_prime_journal_statement').report_action(self)

    def get_current_time(self):
        d = datetime.today() - timedelta(hours=1)
        time_corrected = d.strftime('%H:%M')
        return time_corrected
        
    def get_journal_movements(self,journal_id):

        return_rows = ''

            
        domain = []
        domain += [('journal_id','=',journal_id)]
        domain += [('state','=','posted')]
        domain += [('date','>=',self.date_from)]
        domain += [('date','<=',self.date_to)]

        account_movements = self.env['account.move'].search(domain,order='date')

        _logger.info("LEN MOVEMENTS:::::::::::::::: - %s"%(len(account_movements)))

        if len(account_movements) > 0:
            total_amount_untaxed, total_amount_tax, total_amount_total = 0,0,0
            for rec in account_movements:
                return_rows +="""<tr>"""
                
                amount_untaxed = self.get_printable_data(rec.amount_untaxed)
                amount_tax = self.get_printable_data(rec.amount_tax)
                amount_total = self.get_printable_data(rec.amount_total)
                
                date_string = rec.date.strftime("%d/%m/%Y")
                
                return_rows += """<td>""" + date_string + """</td>"""
                return_rows += """<td>""" + rec.name + """</td>"""
                return_rows += """<td style="text-align:right;">""" + str(amount_untaxed) + """</td>"""
                return_rows += """<td style="text-align:right;">""" + str(amount_tax) + """</td>"""
                return_rows += """<td style="text-align:right;">""" + str(amount_total) + """</td>"""
                return_rows += """</tr>"""

                total_amount_untaxed += rec.amount_untaxed
                total_amount_tax += rec.amount_tax
                total_amount_total += rec.amount_total

            prt_total_amount_untaxed = self.get_printable_data(total_amount_untaxed)
            prt_total_amount_tax = self.get_printable_data(total_amount_tax)
            prt_total_amount_total = self.get_printable_data(total_amount_total)
                
            return_rows +="""<tr>"""
            return_rows += """<td></td>"""
            return_rows += """<td style="text-align:right;font-weight:bold;">""" + _('Total') + """</td>"""
            return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_amount_untaxed) + """</td>"""
            return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_amount_tax) + """</td>"""
            return_rows += """<td style="text-align:right;font-weight:bold;">""" + str(prt_total_amount_total) + """</td>"""
            return_rows += """</tr>"""
                
        return return_rows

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
