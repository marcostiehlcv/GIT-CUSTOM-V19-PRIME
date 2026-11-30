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

class account_trial_balance_report(models.TransientModel):
    _name = "account.trial.balance.report"
    _description = "Trial Balance Report"

    name = fields.Char('Name')
    start_date = fields.Date('Start Date',required=True)
    end_date = fields.Date('End Date',required=True)
    file_type = fields.Selection([('xlsx', 'xlsx'),('pdf', 'PDF')], 'File Type', default='xlsx',required=True)
    file = fields.Binary('File')
    balance_type = fields.Selection([('balance', 'Balance'), ('debit_credit', 'Debit/Credit Balance')],string='Balance Type', default='debit_credit',required=True)
    opening_movements = fields.Selection([('include', 'Include opening movements'), ('exclude', 'Exclude opening movements')],string='Opening Movements', default='exclude',required=True)
    accounts_types = fields.Selection([('all', 'All'), ('accounts', 'Accounts'), ('subaccounts', 'Subaccounts')],string='Accounts Types', default='all',required=True)

    def action_print_report(self):
        for wiz in self:
            context = self.env.context
            if wiz.file_type == 'xlsx':
                datas = {'ids': context.get('active_ids', [])}
                datas['model'] = 'account.trial.balance.report'
                datas['form'] = self.read()[0]
                for field in datas['form'].keys():
                    if isinstance(datas['form'][field], tuple):
                        datas['form'][field] = datas['form'][field][0]

                return self.env.ref('primeerp_account_reports.trial_balance_report_xlsx').report_action(self, data=datas)
            else:
                return self.env.ref('primeerp_account_reports.action_report_prime_account_trial_balance').report_action(self)

    def get_current_time(self):
        d = datetime.today() - timedelta(hours=1)
        time_corrected = d.strftime('%H:%M')
        return time_corrected

    def get_trial_balance_accounts(self, start_date,end_date,balance_type,opening_movements,accounts_types):
        num,i = 0,0

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','!=','0'))
        #domain.append(('code','=','21111'))

        _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))
        _logger.info("BALANCE TYPE:::::::::::::::: - %s"%(balance_type))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total_account_debit_balance, total_account_credit_balance = 0.0,0.0
        return_rows = ''
        for rec in accounts:
            #_logger.info("ACCOUNT:::::::::::::::: - %s"%(rec.id))

            account_debit, account_credit, account_balance, account_debit_balance, account_credit_balance = 0.0,0.0,0.0,0.0,0.0
            account_debit, account_credit, account_balance = self.get_account_data(rec.id,start_date,end_date,opening_movements)

            #_logger.info("ACCOUNT DEBIT:::::::::::::::: - %s"%(account_debit))
            #_logger.info("ACCOUNT CREDIT:::::::::::::::: - %s"%(account_credit))
            #_logger.info("ACCOUNT BALANCE:::::::::::::::: - %s"%(account_balance))

            if account_debit > 0 or account_credit > 0 or account_balance > 0:
                if account_debit > account_credit:
                    account_debit_balance = round(account_debit,2) - round(account_credit,2)
                if account_credit > account_debit:
                    account_credit_balance = round(account_credit,2) - round(account_debit,2)

                if accounts_types == 'all':
                    if rec.user_type_id.type == 'view':
                        return_rows +="""<tr style="font-weight:bold;">"""
                    else:
                        total_account_debit_balance += account_debit_balance
                        total_account_credit_balance += account_credit_balance
                        return_rows +="""<tr>"""
                    
                    account_debit = self.get_printable_data(account_debit)
                    account_credit = self.get_printable_data(account_credit)
                    account_balance = self.get_printable_data(account_balance)
                    account_debit_balance = self.get_printable_data(account_debit_balance)
                    account_credit_balance = self.get_printable_data(account_credit_balance)
                                    
                    return_rows += """<td>""" + rec.code + """</td>"""
                    return_rows += """<td>""" + rec.name + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_debit) + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(account_credit) + """</td>"""

                    if balance_type == 'balance':
                        return_rows += """<td style="text-align:right;">""" + str(account_balance) + """</td>"""
                    else:
                        return_rows += """<td style="text-align:right;">""" + str(account_debit_balance) + """</td>"""
                        return_rows += """<td style="text-align:right;">""" + str(account_credit_balance) + """</td>"""

                    return_rows += """</tr>"""
                elif accounts_types == 'accounts':
                    if rec.user_type_id.type == 'view':
                        return_rows +="""<tr style="font-weight:bold;">"""
                    else:
                        total_account_debit_balance += account_debit_balance
                        total_account_credit_balance += account_credit_balance

                    if rec.user_type_id.type == 'view':
                        account_debit = self.get_printable_data(account_debit)
                        account_credit = self.get_printable_data(account_credit)
                        account_balance = self.get_printable_data(account_balance)
                        account_debit_balance = self.get_printable_data(account_debit_balance)
                        account_credit_balance = self.get_printable_data(account_credit_balance)
                                        
                        return_rows += """<td>""" + rec.code + """</td>"""
                        return_rows += """<td>""" + rec.name + """</td>"""
                        return_rows += """<td style="text-align:right;">""" + str(account_debit) + """</td>"""
                        return_rows += """<td style="text-align:right;">""" + str(account_credit) + """</td>"""

                        if balance_type == 'balance':
                            return_rows += """<td style="text-align:right;">""" + str(account_balance) + """</td>"""
                        else:
                            return_rows += """<td style="text-align:right;">""" + str(account_debit_balance) + """</td>"""
                            return_rows += """<td style="text-align:right;">""" + str(account_credit_balance) + """</td>"""

                        return_rows += """</tr>"""
                
                elif accounts_types == 'subaccounts':
                    if rec.user_type_id.type != 'view':
                        total_account_debit_balance += account_debit_balance
                        total_account_credit_balance += account_credit_balance
                        return_rows +="""<tr>"""

                        account_debit = self.get_printable_data(account_debit)
                        account_credit = self.get_printable_data(account_credit)
                        account_balance = self.get_printable_data(account_balance)
                        account_debit_balance = self.get_printable_data(account_debit_balance)
                        account_credit_balance = self.get_printable_data(account_credit_balance)
                                        
                        return_rows += """<td>""" + rec.code + """</td>"""
                        return_rows += """<td>""" + rec.name + """</td>"""
                        return_rows += """<td style="text-align:right;">""" + str(account_debit) + """</td>"""
                        return_rows += """<td style="text-align:right;">""" + str(account_credit) + """</td>"""

                        if balance_type == 'balance':
                            return_rows += """<td style="text-align:right;">""" + str(account_balance) + """</td>"""
                        else:
                            return_rows += """<td style="text-align:right;">""" + str(account_debit_balance) + """</td>"""
                            return_rows += """<td style="text-align:right;">""" + str(account_credit_balance) + """</td>"""

                        return_rows += """</tr>"""

        first_account = self.env['account.account'].search([('code','=','0')],limit=1)
        for rec in first_account:
            account_debit, account_credit, account_balance, account_debit_balance, account_credit_balance  = 0.0,0.0,0.0,0.0,0.0
            account_debit, account_credit, account_balance = self.get_account_data(rec.id,start_date,end_date,opening_movements)
            if account_debit > 0 or account_credit > 0 or account_balance > 0:
                if account_debit > account_credit:
                    account_debit_balance = round(account_debit,2) - round(account_credit,2)
                if account_credit > account_debit:
                    account_credit_balance = round(account_credit,2) - round(account_debit,2)

                account_debit = self.get_printable_data(account_debit)
                account_credit = self.get_printable_data(account_credit)
                account_balance = self.get_printable_data(account_balance)
                total_account_debit_balance = self.get_printable_data(total_account_debit_balance)
                total_account_credit_balance = self.get_printable_data(total_account_credit_balance)

                return_rows +="""<tr style="font-weight:bold;">"""

                return_rows += """<td colspan="2" style="text-align:right;">""" + _('Total') + """</td>"""
                return_rows += """<td style="text-align:right;">""" + str(account_debit) + """</td>"""
                return_rows += """<td style="text-align:right;">""" + str(account_credit) + """</td>"""

                if balance_type == 'balance':
                    return_rows += """<td style="text-align:right;">""" + str(account_balance) + """</td>"""
                else:
                    return_rows += """<td style="text-align:right;">""" + str(total_account_debit_balance) + """</td>"""
                    return_rows += """<td style="text-align:right;">""" + str(total_account_credit_balance) + """</td>"""
                

                return_rows += """</tr>"""

        return return_rows

    def get_account_data(self,account_id, start_date, end_date,opening_movements):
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

        _logger.info("DOMAIN:::::::::::::::: - %s"%(search_domain))
        for aml in self.env['account.move.line'].search(search_domain):
            #_logger.info("ACCOUNT CODE:::::::::::::::: - %s"%(aml.account_id.code))
            balance += aml.debit - aml.credit
            credit += aml.credit
            debit += aml.debit
        
        return debit, credit, balance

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
