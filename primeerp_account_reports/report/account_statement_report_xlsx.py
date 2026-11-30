# -*- coding: utf-8 -*-

import datetime
from datetime import date,timedelta
import pytz
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)


class AccountAccountStatementReportXlsx(models.AbstractModel):
    _name = 'report.primeerp_account_reports.ac_statement_report_xlsx.xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def generate_xlsx_report(self, workbook, data, lines):
        comp = self.env.company.name

        format12_left_bold = workbook.add_format({'font_size': 12, 'align': 'left', 'bold': True})
        format12_center_bold = workbook.add_format({'font_size': 12, 'align': 'center', 'bold': True})
        format10_left_bold = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True})
        format10_center_bold = workbook.add_format({'font_size': 10, 'align': 'center', 'bold': True})
        format10_left_normal = workbook.add_format({'font_size': 10, 'align': 'left'})
        format10_center_bold = workbook.add_format({'font_size': 10, 'align': 'center', 'bold': True})
        format10_center_normal = workbook.add_format({'font_size': 10, 'align': 'center'})
        format10_right_bold = workbook.add_format({'font_size': 10, 'align': 'right', 'bold': True})
        format10_right_normal = workbook.add_format({'font_size': 10, 'align': 'right'})

        #amount_format = workbook.add_format({'font_size': 10, 'align': 'right', 'num_format': '#,##0.00'})
        amount_format = workbook.add_format({'num_format': '#,##0.00'})
        amount_format_bold = workbook.add_format({'font_size': 10, 'bold': True, 'align': 'right','num_format': '#,##0.00'})

        start_date = lines.date_from
        end_date = lines.date_to
        opening_movements = lines.opening_movements
        
        domain = []
        domain += [('old_account','!=',True)]
        domain += [('code','!=','0')]
        domain += [('internal_type','!=','view')]
        if lines.start_account:
            domain += [('code', '>=', lines.start_account.code)]
        if lines.end_account:
            domain += [('code', '<=', lines.end_account.code)]

        _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

        accounts = self.env['account.account'].search(domain,order='sequence')

        sheet_title = _('Account Statement')
        sheet = workbook.add_worksheet(sheet_title)

        row = 1
        
        sheet.set_column(8, 0, 20)
        sheet.set_column(8, 1, 50)
        sheet.set_column(8, 2, 15)
        sheet.set_column(8, 3, 15)
        sheet.set_column(8, 4, 20)
        sheet.set_column(8, 5, 20)
        sheet.set_column(8, 6, 20)
        sheet.merge_range('A1:E1', _('Account Statement'), format12_center_bold)

        row += 1

        column = 1
        
        start_date_str = _('Start Date: ') + str(start_date)
        end_date_str = _('End Date: ') + str(end_date)
        
        sheet.write(row, 0, start_date_str, format10_left_bold)
        row += 1
        sheet.write(row, 0, end_date_str, format10_left_bold)

        '''if lines.partner_id:
            row += 1
            sheet.write(row, 0, _('Partner'), format10_left_bold)
            sheet.merge_range('B5:E5',lines.partner_id.name, format10_left_bold)'''

        if lines.account_ids:
            row += 1
            sheet.write(row, 0, _('Accounts'), format10_left_bold)
            account_names = ', '.join(lines.account_ids.mapped('name'))
            sheet.merge_range('B5:E5',account_names, format10_left_bold)

        if lines.journal_ids:
            row += 1
            sheet.write(row, 0, _('Jounals'), format10_left_bold)
            journal_names = ', '.join(lines.journal_ids.mapped('name'))
            sheet.merge_range('B6:E6',journal_names, format10_left_bold)

        row += 3

        sheet.write(row, 0, _('Date'), format10_left_bold)
        sheet.write(row, 1, _('Move'), format10_left_bold)
        sheet.write(row, 2, _('Debit'), format10_left_bold)
        sheet.write(row, 3, _('Credit'), format10_left_bold)
        sheet.write(row, 4, _('Balance'), format10_left_bold)

        row += 1

        for ac in accounts:
            account_id = ac.id            
            ac_balance = 0.0
            
            domain = []
            domain += [('account_id','=',account_id)]
            domain += [('date','>=',start_date)]
            domain += [('date','<=',end_date)]
            domain += [('parent_state','=','posted')]

            '''partner_id = False
            if lines.partner_id:
                partner_id = lines.partner_id.id
                domain += [('partner_id','=',lines.partner_id.id)]'''

            if lines.account_ids:
                domain += [('account_id','in',lines.account_ids.ids)]

            if lines.journal_ids:
                domain += [('journal_id','in',lines.journal_ids.ids)]

            if not opening_movements:
                domain += [('journal_code','!=','AB')]

            _logger.info("ACCOUNT:::::::::::::::: - %s"%(account_id))
            _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

            account_movements = self.env['account.move.line'].search(domain,order='date')

            _logger.info("LEN MOVEMENTS:::::::::::::::: - %s"%(len(account_movements)))

            if len(account_movements) > 0:

                sheet.write(row, 0, ac.code, format10_left_bold)
                sheet.write(row, 1, ac.name, format10_left_bold)
                sheet.write(row, 4, _('Current Balance'), format10_right_bold)
                row += 1

                for rec in account_movements:

                    account_debit = self.get_printable_data(rec.debit)
                    account_credit = self.get_printable_data(rec.credit)
                    ac_balance += rec.debit - rec.credit
                    account_balance = self.get_printable_data(ac_balance)

                    date_string = rec.date.strftime("%d/%m/%Y")

                    sheet.write(row, 0, date_string, format10_left_normal)
                    sheet.write(row, 1, rec.move_name, format10_left_normal)
                    sheet.write(row, 2, account_debit, amount_format)
                    sheet.write(row, 3, account_credit, amount_format)
                    sheet.write(row, 4, account_balance, amount_format)
                    row += 1

                total_account_debit, total_account_credit, total_account_balance = self.get_account_data(ac.id,start_date,end_date,opening_movements,lines.account_ids,lines.journal_ids)

                prt_total_account_debit = self.get_printable_data(total_account_debit)
                prt_total_account_credit = self.get_printable_data(total_account_credit)
                prt_total_account_balance = self.get_printable_data(total_account_balance)

                sheet.write(row, 0, '', format10_left_normal)
                sheet.write(row, 1, _('Total Subaccount'), format10_right_bold)
                sheet.write(row, 2, prt_total_account_debit, amount_format_bold)
                sheet.write(row, 3, prt_total_account_credit, amount_format_bold)
                sheet.write(row, 4, prt_total_account_balance, amount_format_bold)
                row += 1

    def get_printable_data(self,amount):
        amount = round(amount,2)
        formatted_amount = ''
        if amount == 0.0:
            formatted_amount = ''
        else:
            formatted_amount = amount
        return formatted_amount

    def get_account_data(self,account_id, start_date, end_date,opening_movements,account_ids,journal_ids):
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

        '''if partner_id:
            search_domain.insert(0,('partner_id','=',partner_id))'''

        if account_ids:
            search_domain.insert(0,('account_id','in',account_ids.ids))

        if journal_ids:
            search_domain.insert(0,('journal_id','in',journal_ids.ids))

        for aml in self.env['account.move.line'].search(search_domain):
            balance += aml.debit - aml.credit
            credit += aml.credit
            debit += aml.debit
        
        return debit, credit, balance
