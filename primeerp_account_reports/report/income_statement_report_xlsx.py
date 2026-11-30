# -*- coding: utf-8 -*-

import datetime
from datetime import date,timedelta
import pytz
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)


class AccountIncomeStatementReportXlsx(models.AbstractModel):
    _name = 'report.primeerp_account_reports.inc_statement_report_xlsx.xlsx'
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

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','!=','0'))
        start_date = lines.start_date
        end_date = lines.end_date

        _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

        accounts = self.env['account.account'].search(domain,order='sequence')
        sheet_title = _('Trial Balance')
        sheet = workbook.add_worksheet(sheet_title)

        row = 1
        
        sheet.set_column(7, 0, 50)
        sheet.set_column(7, 1, 10)
        sheet.set_column(7, 2, 15)
        sheet.set_column(7, 3, 15)

        sheet.merge_range('A1:E1', _('Income Statement'), format0)

        row += 3

        column = 1
        
        start_date_str = _('Start Date: ') + str(start_date)
        end_date_str = _('End Date: ') + str(end_date)
        
        sheet.write(row, 0, start_date_str, format2)
        row += 1
        sheet.write(row, 0, end_date_str, format2)

        row += 2

        sheet.write(row, 0, _('Rubric'), format2)
        sheet.write(row, 1, _('Notes'), format2)
        sheet.write(row, 2, _('Period N'), format2)
        sheet.write(row, 3, _('Period N-1'), format2)

        row += 1
        
        sheet.write(row, 0, _('Vendas e Prestação de serviços'), format7)
