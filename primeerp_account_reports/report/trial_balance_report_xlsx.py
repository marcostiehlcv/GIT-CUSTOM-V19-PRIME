# -*- coding: utf-8 -*-

import datetime
from datetime import date,timedelta
import pytz
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)


class AccountTrialBalanceReportXlsx(models.AbstractModel):
    _name = 'report.primeerp_account_reports.trial_balance_report_xlsx.xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, lines):
        comp = self.env.company.name

        format0 = workbook.add_format({'font_size': 16, 'align': 'center', 'bold': True})
        format1 = workbook.add_format({'font_size': 12, 'align': 'right', 'bold': True})
        format11 = workbook.add_format({'font_size': 10, 'align': 'center'})
        format21 = workbook.add_format({'font_size': 8, 'align': 'center'})
        format2 = workbook.add_format({'font_size': 12, 'align': 'left', 'bold': True})
        format3 = workbook.add_format({'bottom': True, 'top': True, 'font_size': 12})
        format4 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True})
        format5 = workbook.add_format({'font_size': 10, 'align': 'center', 'bold': True})
        format6 = workbook.add_format({'font_size': 10, 'align': 'right', 'bold': True})
        format7 = workbook.add_format({'font_size': 10, 'align': 'left'})
        format7_1 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True})
        format8 = workbook.add_format({'font_size': 10, 'align': 'right'})
        format8_1 = workbook.add_format({'font_size': 10, 'align': 'right', 'bold': True})
        font_size_8 = workbook.add_format({'font_size': 8, 'align': 'center'})
        font_size_8_l = workbook.add_format({'font_size': 8, 'align': 'left'})
        font_size_8_r = workbook.add_format({'font_size': 8, 'align': 'right'})
        red_mark = workbook.add_format({'font_size': 8, 'bg_color': 'red'})
        red_mark = workbook.add_format({'font_size': 8, 'bg_color': 'red'})
        cell_style_blue = workbook.add_format({'font_size': 8, 'bg_color': 'blue','font_color': 'white', 'align': 'center'})
        cell_style_green = workbook.add_format({'font_size': 8, 'bg_color': 'green','font_color': 'white', 'align': 'center'})
        cell_style_dark_green = workbook.add_format({'font_size': 8, 'bg_color': '#389742','font_color': 'white', 'align': 'center'})
        cell_style_red = workbook.add_format({'font_size': 8, 'bg_color': 'red','font_color': 'white', 'align': 'center'})
        cell_style_orange = workbook.add_format({'font_size': 8, 'bg_color': 'orange','font_color': 'white', 'align': 'center'})
        cell_style_blue_first = workbook.add_format({'font_size': 8, 'bg_color': 'blue','font_color': 'white', 'align': 'center'})
        cell_style_green_first = workbook.add_format({'font_size': 8, 'bg_color': 'green','font_color': 'white', 'align': 'center'})
        cell_style_dark_green_first = workbook.add_format({'font_size': 8, 'bg_color': '#389742','font_color': 'white', 'align': 'center'})
        cell_style_red_first = workbook.add_format({'font_size': 8, 'bg_color': 'red','font_color': 'white', 'align': 'center'})
        cell_style_orange_first = workbook.add_format({'font_size': 8, 'bg_color': 'orange','font_color': 'white', 'align': 'center'})
        table_title_style = workbook.add_format({'font_size': 10, 'align': 'center', 'bold': True, 'left':2, 'left_color':'#000000'})
        data_style_align_centre_first_day = workbook.add_format({'font_size': 8, 'align': 'center', 'left':2, 'left_color':'#000000'})
        data_style_left_align_first = workbook.add_format({'font_size': 8, 'align': 'center', 'left':2, 'left_color':'#000000'})
        justify = workbook.add_format({'font_size': 10})
        format3.set_align('center')
        justify.set_align('justify')

        amount_format = workbook.add_format({'num_format': '#,##0.00'})

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','!=','0'))
        start_date = lines.start_date
        end_date = lines.end_date
        opening_movements = lines.opening_movements

        _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

        accounts = self.env['account.account'].search(domain,order='sequence')
        sheet_title = _('Trial Balance')
        sheet = workbook.add_worksheet(sheet_title)

        row = 1
        
        sheet.set_column(7, 0, 20)
        sheet.set_column(7, 1, 50)
        sheet.set_column(7, 2, 15)
        sheet.set_column(7, 3, 15)
        sheet.set_column(7, 4, 20)
        sheet.set_column(7, 5, 20)
        sheet.set_column(7, 6, 20)
        #sheet.write(row, 1, _('Trial Balance'), format1)
        sheet.merge_range('A1:E1', _('Trial Balance'), format0)

        row += 3

        column = 1
        
        start_date_str = _('Start Date: ') + str(start_date)
        end_date_str = _('End Date: ') + str(end_date)
        
        sheet.write(row, 0, start_date_str, format2)
        row += 1
        sheet.write(row, 0, end_date_str, format2)

        row += 2

        sheet.write(row, 0, _('Account Number'), format2)
        sheet.write(row, 1, _('Account'), format2)
        sheet.write(row, 2, _('Debit'), format2)
        sheet.write(row, 3, _('Credit'), format2)
        if lines.balance_type == 'balance':
            sheet.write(row, 4, _('Balance'), format2)
        else:
            sheet.write(row, 4, _('Debit Balance'), format2)
            sheet.write(row, 5, _('Credit Balance'), format2)
        row += 1
        
        total_account_debit_balance, total_account_credit_balance = 0.0,0.0
        for rec in accounts:
            account_debit, account_credit, account_balance, account_debit_balance, account_credit_balance = 0.0,0.0,0.0,0.0,0.0
            account_debit, account_credit, account_balance = self.get_account_data(rec.id,start_date,end_date,opening_movements)
            if account_debit > 0 or account_credit > 0 or account_balance > 0:
                if account_debit > account_credit:
                    account_debit_balance = round(account_debit,2) - round(account_credit,2)
                if account_credit > account_debit:
                    account_credit_balance = round(account_credit,2) - round(account_debit,2)

                account_debit_prt = self.get_printable_data(account_debit)
                account_credit_prt = self.get_printable_data(account_credit)
                account_balance_prt = self.get_printable_data(account_balance)
                account_debit_balance_prt = self.get_printable_data(account_debit_balance)
                account_credit_balance_prt = self.get_printable_data(account_credit_balance)

                if lines.accounts_types == 'all':
                    if rec.user_type_id.type == 'view':
                        sheet.write(row, 0, rec.code, format7_1)
                        sheet.write(row, 1, rec.name, format7_1)
                        sheet.write(row, 2, account_debit_prt, amount_format)
                        sheet.write(row, 3, account_credit_prt, amount_format)
                        if lines.balance_type == 'balance':
                            sheet.write(row, 4, account_balance_prt, amount_format)
                        else:
                            sheet.write(row, 4, account_debit_balance_prt, amount_format)
                            sheet.write(row, 5, account_credit_balance_prt, amount_format)
                    else:
                        total_account_debit_balance += account_debit_balance
                        total_account_credit_balance += account_credit_balance
                        sheet.write(row, 0, rec.code, format7)
                        sheet.write(row, 1, rec.name, format7)
                        sheet.write(row, 2, account_debit_prt, amount_format)
                        sheet.write(row, 3, account_credit_prt, amount_format)
                        if lines.balance_type == 'balance':
                            sheet.write(row, 4, account_balance_prt, amount_format)
                        else:
                            sheet.write(row, 4, account_debit_balance_prt, amount_format)
                            sheet.write(row, 5, account_credit_balance_prt, amount_format)
                    row += 1
                elif lines.accounts_types == 'accounts':
                    if rec.user_type_id.type == 'view':
                        sheet.write(row, 0, rec.code, format7_1)
                        sheet.write(row, 1, rec.name, format7_1)
                        sheet.write(row, 2, account_debit_prt, amount_format)
                        sheet.write(row, 3, account_credit_prt, amount_format)
                        if lines.balance_type == 'balance':
                            sheet.write(row, 4, account_balance_prt, amount_format)
                        else:
                            sheet.write(row, 4, account_debit_balance_prt, amount_format)
                            sheet.write(row, 5, account_credit_balance_prt, amount_format)
                        row += 1
                    else:
                        total_account_debit_balance += account_debit_balance
                        total_account_credit_balance += account_credit_balance
                elif lines.accounts_types == 'subaccounts':
                    if rec.user_type_id.type != 'view':
                        total_account_debit_balance += account_debit_balance
                        total_account_credit_balance += account_credit_balance
                        sheet.write(row, 0, rec.code, format7)
                        sheet.write(row, 1, rec.name, format7)
                        sheet.write(row, 2, account_debit_prt, amount_format)
                        sheet.write(row, 3, account_credit_prt, amount_format)
                        if lines.balance_type == 'balance':
                            sheet.write(row, 4, account_balance_prt, amount_format)
                        else:
                            sheet.write(row, 4, account_debit_balance_prt, amount_format)
                            sheet.write(row, 5, account_credit_balance_prt, amount_format)
                        row += 1

        first_account = self.env['account.account'].search([('code','=','0')],limit=1)
        for rec in first_account:
            account_debit, account_credit, account_balance, account_debit_balance, account_credit_balance  = 0.0,0.0,0.0,0.0,0.0
            account_debit, account_credit, account_balance = self.get_account_data(rec.id,start_date,end_date,opening_movements)
            if account_debit > 0 or account_credit > 0 or account_balance > 0:
                if account_debit > account_credit:
                    account_debit_balance = round(account_debit,2) - round(account_credit,2)
                if account_credit > account_debit:
                    account_credit_balance = round(account_credit,2) - round(account_debit,2)

                account_debit_prt = self.get_printable_data(account_debit)
                account_credit_prt = self.get_printable_data(account_credit)
                account_balance_prt = self.get_printable_data(account_balance)
                total_account_debit_balance_prt = self.get_printable_data(total_account_debit_balance)
                total_account_credit_balance_prt = self.get_printable_data(total_account_credit_balance)

                sheet.write(row, 1, _('Total'), format2)
                sheet.write(row, 2, account_debit_prt, amount_format)
                sheet.write(row, 3, account_credit_prt, amount_format)
                if lines.balance_type == 'balance':
                    sheet.write(row, 4, account_balance_prt, amount_format)
                else:
                    sheet.write(row, 4, total_account_debit_balance_prt, amount_format)
                    sheet.write(row, 5, total_account_credit_balance_prt, amount_format)
                row += 1

    def get_printable_data(self,amount):
        amount = round(amount,2)
        formatted_amount = ''
        if amount == 0.0:
            formatted_amount = ''
        else:
            formatted_amount = amount
        return formatted_amount

    def get_account_data(self,account_id, start_date, end_date,opening_movements):
        balance = 0.0
        credit = 0.0
        debit = 0.0

        account = self.env['account.account'].browse(account_id)
        default_domain = account._move_domain_get()
        
        sub_accounts = account.with_context({'show_parent_account':True}).search([('id','child_of',[account_id])])
        search_domain = default_domain[:]
        search_domain.insert(0,('account_id','in',sub_accounts.ids))
        search_domain.insert(0,('parent_state','!=','draft'))
        search_domain.insert(0,('parent_state','!=','cancel'))
        search_domain.insert(0,('date','>=',start_date))
        search_domain.insert(0,('date','<=',end_date))
        if opening_movements == 'exclude':
            search_domain.insert(0,('journal_code','!=','AB'))

        for aml in self.env['account.move.line'].search(search_domain):
            balance += aml.debit - aml.credit
            credit += aml.credit
            debit += aml.debit
        
        return debit, credit, balance
