# -*- coding: utf-8 -*-
import locale
import babel.dates
from datetime import datetime, timedelta
from datetime import date
import pytz
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _
import logging

_logger = logging.getLogger(__name__)


class AccountBalanceSheetReportXlsx(models.AbstractModel):
    _name = 'report.primeerp_account_reports.balance_sheet_report_xlsx.xlsx'
    _inherit = 'report.report_xlsx.abstract'

    def get_date_previous_year(self,date):
        previous_year = date.year - 1
        try:
            return date.replace(year=previous_year)
        except ValueError:
            # Handle leap year edge case
            if date.month == 2 and date.day == 29:
                return date.replace(year=previous_year, day=28)
            else:
                raise

    def generate_xlsx_report(self, workbook, data, lines):
        comp = self.env.company.name

        padding_left = 5
        padding_left_total = 10

        format0 = workbook.add_format({'font_size': 16, 'align': 'center', 'bold': True})
        format1 = workbook.add_format({'font_size': 12, 'align': 'right', 'bold': True})
        format2 = workbook.add_format({'font_size': 12, 'align': 'left', 'bold': True})
        format3 = workbook.add_format({'bottom': True, 'top': True, 'font_size': 12})
        format4 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True,'left':1})
        format5 = workbook.add_format({'font_size': 10, 'align': 'center', 'bold': True,'left':1})
        format6 = workbook.add_format({'font_size': 10, 'align': 'right', 'bold': True,'left':1})
        format7 = workbook.add_format({'font_size': 10, 'align': 'left','left':1})
        format8 = workbook.add_format({'font_size': 10, 'align': 'right','left':1})
        font_size_8 = workbook.add_format({'font_size': 8, 'align': 'center'})
        font_size_8_l = workbook.add_format({'font_size': 8, 'align': 'left'})
        font_size_8_r = workbook.add_format({'font_size': 8, 'align': 'right'})
        red_mark = workbook.add_format({'font_size': 8, 'bg_color': 'red'})
        red_mark = workbook.add_format({'font_size': 8, 'bg_color': 'red'})

        format9 = workbook.add_format({'font_size': 10, 'align': 'center'})

        format2_1 = workbook.add_format({'font_size': 12, 'align': 'left','left':1,'top':1, 'bold': True})
        format2_2 = workbook.add_format({'font_size': 12, 'align': 'center','left':1,'top':1,'bottom': 1, 'bold': True})
        format2_3 = workbook.add_format({'font_size': 12, 'align': 'center','left':1,'top':1,'bottom': 1,'right': 1, 'bold': True})

        format4_1 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True,'left':1,'top':1,'bottom': 1})
        format4_2 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True,'left':1,'bottom': 1})

        format7_1 = workbook.add_format({'font_size': 10, 'align': 'left','left':1,'right': 1})
        format7_2 = workbook.add_format({'font_size': 10, 'align': 'left','left':1,'bottom': 1})
        format7_3 = workbook.add_format({'font_size': 10, 'align': 'left','left':1,'bottom': 1,'top':1})

        format8_1 = workbook.add_format({'font_size': 10, 'align': 'right','left':1,'right': 1})
        format8_2 = workbook.add_format({'font_size': 10, 'align': 'right','left':1,'right': 1,'top':1,'bottom': 1})
        format8_3 = workbook.add_format({'font_size': 10, 'align': 'right','left':1,'top':1,'bottom': 1})
        format8_4 = workbook.add_format({'font_size': 10, 'align': 'right','left':1,'bottom': 1})
        format8_5 = workbook.add_format({'font_size': 10, 'align': 'right','left':1,'bottom': 1,'right': 1})

        positive_format = workbook.add_format({'num_format': '#,##0.00','left':1})
        negative_format = workbook.add_format({'num_format': '(#,##0.00)','left':1})

        positive_format_1 = workbook.add_format({'num_format': '#,##0.00','left':1,'top':1,'bottom': 1})
        negative_format_1 = workbook.add_format({'num_format': '(#,##0.00)','left':1,'top':1,'bottom': 1})

        positive_format_2 = workbook.add_format({'num_format': '#,##0.00','left':1,'top':1,'bottom': 1,'right': 1})
        negative_format_2 = workbook.add_format({'num_format': '(#,##0.00)','left':1,'top':1,'bottom': 1,'right': 1})

        positive_format_3 = workbook.add_format({'num_format': '#,##0.00','left':1,'bottom': 1})
        negative_format_3 = workbook.add_format({'num_format': '(#,##0.00)','left':1,'bottom': 1})

        positive_format_4 = workbook.add_format({'num_format': '#,##0.00','left':1,'bottom': 1,'right': 1})
        negative_format_4 = workbook.add_format({'num_format': '(#,##0.00)','left':1,'bottom': 1,'right': 1})

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','!=','0'))
        start_date = lines.start_date
        end_date = lines.end_date

        _logger.info("DOMAIN:::::::::::::::: - %s"%(domain))

        accounts = self.env['account.account'].search(domain,order='sequence')
        sheet_title = _('Balance Sheet')
        sheet = workbook.add_worksheet(sheet_title)

        row = 1
        
        sheet.set_column(4, 0, 70)
        sheet.set_column(4, 1, 10)
        sheet.set_column(4, 2, 15)
        sheet.set_column(4, 3, 15)

        locale = 'pt_PT'
        formatted_date = babel.dates.format_date(end_date, format="d 'de' MMMM 'de' y", locale=locale)
        formatted_date = formatted_date[0].capitalize() + formatted_date[1:]
        report_title = _('Balance Sheet on') + ' ' + formatted_date
        sheet.merge_range('A1:D1',report_title, format0)

        row += 1

        sheet.merge_range('A2:D2',_('(Valores expressos em escudos)') , format9)

        column = 1
        
        row += 2

        sheet.write(row, 0, _('Rubric'), format2_1)
        sheet.write(row, 1, _('Notes'), format2_2)
        sheet.write(row, 2, _('Period N'), format2_2)
        sheet.write(row, 3, _('Period N-1'), format2_3)

        row += 1
        
        sheet.write(row, 0, _('ATIVO'), format5)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1

        sheet.write(row, 0, _('ATIVO NÃO CORRENTE'), format4)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1
        
        sheet.write(row, 0, _('Ativos fixos tangíveis'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ativos_fixos_tangiveis','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ativos_fixos_tangiveis','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1

        rubric_name = ' ' * padding_left + 'Terrenos e recursos naturais'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'terrenos_recursos_naturais','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'terrenos_recursos_naturais','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Edifícios e outras construções'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'edificios_outras_construcoes','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'edificios_outras_construcoes','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Equipamento básico'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'equipamento_basico','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'equipamento_basico','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Equipamento de transporte'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'equipamento_transporte','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'equipamento_transporte','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Equipamento administrativo'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'equipamento_administrativo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'equipamento_administrativo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Equipamentos biológicos'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'equipamento_biologico','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'equipamento_biologico','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Outros activos fixos tangíveis'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outros_ativos_fixos_tangiveis','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outros_ativos_fixos_tangiveis','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Propriedades de investimento'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'propridades_investimento','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'propridades_investimento','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Terrenos e recursos naturais'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'prop_terrenos_recursos_naturais','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'prop_terrenos_recursos_naturais','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Edifícios e outras construções'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'prop_edificios_outras_construcoes','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'prop_edificios_outras_construcoes','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Outras propriedades de investimento'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'prop_outras_propriedades_investimento','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'prop_outras_propriedades_investimento','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Ativos intangíveis'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ativos_intangiveis','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ativos_intangiveis','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Trespasse (goodwill)'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'trespasse_goodwill','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'trespasse_goodwill','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Projetos de desenvolvimento'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'projetos_desenvolvimento','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'projetos_desenvolvimento','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Propriedade industrial'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'propriedade_industrial','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'propriedade_industrial','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Programas de computador'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'programas_computador','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'programas_computador','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Outros ativos intangíveis'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outros_ativos_fixos_intangiveis','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outros_ativos_fixos_intangiveis','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Participações financeiras - método da equivalência patrimonial'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'part_financeiras_metodo_equivalencia','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'part_financeiras_metodo_equivalencia','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Participações financeiras — outros métodos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'part_financeiras_outros_metodos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'part_financeiras_outros_metodos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Accionistas! sócios'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'at_nao_cor_acionistas_socios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'at_nao_cor_acionistas_socios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outros ativos financeiros'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'at_nao_cor_outros_ativos_financeiros','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'at_nao_cor_outros_ativos_financeiros','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Ativos por impostos diferidos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ativos_por_impostos_diferidos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ativos_por_impostos_diferidos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Ativos não correntes detidos para venda'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ativos_nao_correntes_detidos_venda','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ativos_nao_correntes_detidos_venda','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Total do ativo não corrente'), format6)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_ativo_nao_corrente','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_ativo_nao_corrente','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_1)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_1)

        row += 1

        sheet.write(row, 0, _('ATIVO CORRENTE'), format4)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1
        
        sheet.write(row, 0, _('Inventários'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'inventarios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'inventarios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Ativos biológicos'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ativos_biologicos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ativos_biologicos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Mercadorias'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'mercadorias','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'mercadorias','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Produtos acabados e intermédios'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'produtos_acabados_intermedios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'produtos_acabados_intermedios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Subprodutos, desperdícios, resíduos e refugos'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'subprodutos_desperdicio_residuos_refugos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'subprodutos_desperdicio_residuos_refugos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Produtos e trabalhos em curso'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'produtos_trabalhos_curso','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'produtos_trabalhos_curso','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Matérias-primas, subsidiárias e de consumo'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'materias_primas_subsidiarias_consumo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'materias_primas_subsidiarias_consumo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left + 'Outros produtos de consumo'       
        sheet.write(row, 0, rubric_name, format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outros_produtos_consumo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outros_produtos_consumo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Clientes'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'clientes','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'clientes','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Adiantamentos a fornecedores'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'adiantamentos_fornecedores','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'adiantamentos_fornecedores','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Estado e outros entes públicos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'at_cor_estado_e_outros_entes_publicos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'at_cor_estado_e_outros_entes_publicos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Accionistas! sócios'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'at_cor_acionistas_socios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'at_cor_acionistas_socios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outras contas a receber'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outras_contas_receber','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outras_contas_receber','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Diferimentos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'at_cor_diferimentos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'at_cor_diferimentos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Ativos financeiros detidos para negociação'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ativos_financeiros_detidos_negociacao','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ativos_financeiros_detidos_negociacao','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outros ativos financeiros'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'at_cor_outros_ativos_financeiros','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'at_cor_outros_ativos_financeiros','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Caixa e depósitos bancários'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'caixa_depositos_bancarios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'caixa_depositos_bancarios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Total do ativo corrente'), format6)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_ativo_corrente','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_ativo_corrente','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_1)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_1)

        row += 1
        
        rubric_name = ' ' * padding_left_total + 'Total do ativo'       
        sheet.write(row, 0, rubric_name, format4_1)
        sheet.write(row, 1, '', format7_3)

        amount_period_n = self.get_data(start_date,end_date,'total_ativo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_ativo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_2)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_2)

        row += 1
        
        sheet.write(row, 0, _('CAPITAL PRÓPRIO E PASSIVO'), format5)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1

        sheet.write(row, 0, _('Capital próprio'), format4)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1
        
        sheet.write(row, 0, _('Capital realizado'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'capital_realizado','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'capital_realizado','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Acções (quotas) próprias'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'acoes_proprias','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'acoes_proprias','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Prestações suplementares e outros instrumentos de capital próprio'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'prestacoes_suplementares','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'prestacoes_suplementares','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Prémios de emissão'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'premios_emissao','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'premios_emissao','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Reservas legais'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'reservas_legais','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'reservas_legais','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outras reservas'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outras_reservas','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outras_reservas','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Excedentes de revalorização'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'excedentes_revalorizacao','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'excedentes_revalorizacao','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Ajustamentos em activos financeiros'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'ajustamentos_ativos_financeiros','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'ajustamentos_ativos_financeiros','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outras variações no capital próprio'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outras_variacoes_capital_proprio','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outras_variacoes_capital_proprio','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Resultados transitados'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'resultados_transitados','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'resultados_transitados','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Resultado líquido do período'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'resultados_liquidos_periodo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'resultados_liquidos_periodo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Total do capital próprio (antes de interesses minoritários)'), format6)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_capital_proprio_antes_interesses','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_capital_proprio_antes_interesses','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_1)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_1)

        row += 1
        
        sheet.write(row, 0, _('Interesses minoritários'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'interesses_minoritarios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'interesses_minoritarios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        rubric_name = ' ' * padding_left_total + 'Total do capital próprio'       
        sheet.write(row, 0, rubric_name, format4)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_capital_proprio','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_capital_proprio','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_1)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_1)

        row += 1
        
        sheet.write(row, 0, _('PASSIVO'), format5)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1

        sheet.write(row, 0, _('PASSIVO NÃO CORRENTE'), format4)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1
        
        sheet.write(row, 0, _('Provisões'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'provisoes','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'provisoes','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Financiamentos obtidos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_nao_cor_financiamentos_obtidos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_nao_cor_financiamentos_obtidos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Responsabilidades por benefícios pós—emprego'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'responsabilidades_beneficios_pos_emprego','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'responsabilidades_beneficios_pos_emprego','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Passivos por impostos diferidos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'passivos_impostos_diferidos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'passivos_impostos_diferidos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outras contas a pagar'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_nao_cor_outras_contas_pagar','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_nao_cor_outras_contas_pagar','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Total do passivo não corrente'), format6)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_passivo_nao_corrente','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_passivo_nao_corrente','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_1)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_1)

        row += 1

        sheet.write(row, 0, _('PASSIVO CORRENTE'), format4)
        sheet.write(row, 1, '',format7)
        sheet.write(row, 2, '',format7)
        sheet.write(row, 3, '',format7_1)

        row += 1
        
        sheet.write(row, 0, _('Fornecedores'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_cor_fornecedores','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_cor_fornecedores','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Adiantamentos de clientes'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'adiantamento_clientes','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'adiantamento_clientes','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Estado e outros entes públicos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_cor_estado_outros_entes_publicos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_cor_estado_outros_entes_publicos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Accionistas/sócios'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_cor_acionistas_socios','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_cor_acionistas_socios','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Financiamentos obtidos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_cor_financiamentos_obtidos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_cor_financiamentos_obtidos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outras contas a pagar'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_cor_outras_contas_pagar','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_cor_outras_contas_pagar','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Passivos financeiros detidos para negociação'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'passivos_financeiros_detidos_negociacao','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'passivos_financeiros_detidos_negociacao','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Outros passivos financeiros'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'outros_passivos_financeiros','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'outros_passivos_financeiros','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Diferimentos'), format7)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'pas_cor_diferimentos','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'pas_cor_diferimentos','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_1)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format)

        row += 1
        
        sheet.write(row, 0, _('Total do passivo corrente'), format6)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_passivo_corrente','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_passivo_corrente','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_1)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_3)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_1)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_1)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_2)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_1)

        row += 1
        
        rubric_name = ' ' * padding_left_total + 'Total do passivo'       
        sheet.write(row, 0, rubric_name, format4)
        sheet.write(row, 1, '', format7)

        amount_period_n = self.get_data(start_date,end_date,'total_passivo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_passivo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_3)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_4)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_3)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_4)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_5)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_4)

        row += 1
        
        sheet.write(row, 0, _('Total do capital próprio e do passivo'), format4_1)
        sheet.write(row, 1, '', format7_2)

        amount_period_n = self.get_data(start_date,end_date,'total_capital_proprio_e_passivo','1')
        amount_period_n_1 = self.get_data(start_date,end_date,'total_capital_proprio_e_passivo','2')
        if amount_period_n > 0:
            sheet.write(row, 2, amount_period_n, positive_format_3)
        elif amount_period_n == 0:
            sheet.write(row, 2, '-', format8_4)
        else:
            sheet.write(row, 2, -amount_period_n, negative_format_3)

        if amount_period_n_1 > 0:
            sheet.write(row, 3, amount_period_n_1, positive_format_4)
        elif amount_period_n_1 == 0:
            sheet.write(row, 3, '-', format8_5)
        else:
            sheet.write(row, 3, -amount_period_n_1, negative_format_4)

    def get_ativos_fixos_tangiveis(self,start_date,end_date):

        total,total_43,total_452,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0

        total_43 = self.get_account_balance('43',start_date,end_date)
        total_452 = self.get_account_balance('452',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_43) + abs(total_452) + abs(total_454) - abs(total_459)

        return total

    def get_terrenos_recursos_naturais(self,start_date,end_date):

        total,total_431,total_4381,total_4391,total_4521,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_431 = self.get_account_balance('431',start_date,end_date)
        total_4381 = self.get_account_balance('4381',start_date,end_date)
        total_4391 = self.get_account_balance('4391',start_date,end_date)
        total_4521 = self.get_account_balance('4521',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_431) - abs(total_4381) - abs(total_4391) + abs(total_4521) + abs(total_454) - abs(total_459)

        return total

    def get_edificios_outras_construcoes(self,start_date,end_date):

        total,total_432,total_4382,total_4392,total_4522,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_432 = self.get_account_balance('432',start_date,end_date)
        total_4382 = self.get_account_balance('4382',start_date,end_date)
        total_4392 = self.get_account_balance('4392',start_date,end_date)
        total_4522 = self.get_account_balance('4522',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_432) - abs(total_4382) - abs(total_4392) + abs(total_4522) + abs(total_454) - abs(total_459)

        return total

    def get_equipamento_basico(self,start_date,end_date):

        total,total_433,total_4383,total_4393,total_4523,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_433 = self.get_account_balance('433',start_date,end_date)
        total_4383 = self.get_account_balance('4383',start_date,end_date)
        total_4393 = self.get_account_balance('4393',start_date,end_date)
        total_4523 = self.get_account_balance('4523',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_433) - abs(total_4383) - abs(total_4393) + abs(total_4523) + abs(total_454) - abs(total_459)

        return total

    def get_equipamento_transporte(self,start_date,end_date):

        total,total_434,total_4384,total_4394,total_4524,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_434 = self.get_account_balance('434',start_date,end_date)
        total_4384 = self.get_account_balance('4384',start_date,end_date)
        total_4394 = self.get_account_balance('4394',start_date,end_date)
        total_4524 = self.get_account_balance('4524',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_434) - abs(total_4384) - abs(total_4394) + abs(total_4524) + abs(total_454) - abs(total_459)

        return total

    def get_equipamento_administrativo(self,start_date,end_date):

        total,total_435,total_4385,total_4395,total_4525,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_435 = self.get_account_balance('435',start_date,end_date)
        total_4385 = self.get_account_balance('4385',start_date,end_date)
        total_4395 = self.get_account_balance('4395',start_date,end_date)
        total_4525 = self.get_account_balance('4525',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_435) - abs(total_4385) - abs(total_4395) + abs(total_4525) + abs(total_454) - abs(total_459)

        return total

    def get_equipamento_biologico(self,start_date,end_date):

        total,total_436,total_4386,total_4396,total_4526,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_436 = self.get_account_balance('436',start_date,end_date)
        total_4386 = self.get_account_balance('4386',start_date,end_date)
        total_4396 = self.get_account_balance('4396',start_date,end_date)
        total_4526 = self.get_account_balance('4526',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_436) - abs(total_4386) - abs(total_4396) + abs(total_4526) + abs(total_454) - abs(total_459)

        return total

    def get_outros_ativos_fixos_tangiveis(self,start_date,end_date):

        total,total_437,total_4387,total_4397,total_4527,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_437 = self.get_account_balance('437',start_date,end_date)
        total_4387 = self.get_account_balance('4387',start_date,end_date)
        total_4397 = self.get_account_balance('4397',start_date,end_date)
        total_4527 = self.get_account_balance('4527',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_437) - abs(total_4387) - abs(total_4397) + abs(total_4527) + abs(total_454) - abs(total_459)

        return total

    def get_propridades_investimento(self,start_date,end_date):

        total,total_42,total_454,total_459 = 0.0,0.0,0.0,0.0

        total_42 = self.get_account_balance('42',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_42) + abs(total_454) - abs(total_459)

        return total

    def get_prop_terrenos_recursos_naturais(self,start_date,end_date):

        total,total_421,total_4281,total_4291,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0

        total_421 = self.get_account_balance('421',start_date,end_date)
        total_4281 = self.get_account_balance('4281',start_date,end_date)
        total_4291 = self.get_account_balance('4291',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_421) - abs(total_4281) - abs(total_4291) + abs(total_454) - abs(total_459)

        return total

    def get_prop_edificios_outras_construcoes(self,start_date,end_date):

        total,total_422,total_4282,total_4292,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0

        total_422 = self.get_account_balance('422',start_date,end_date)
        total_4282 = self.get_account_balance('4282',start_date,end_date)
        total_4292 = self.get_account_balance('4292',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_422) - abs(total_4282) - abs(total_4292) + abs(total_454) - abs(total_459)

        return total

    def get_prop_outras_propriedades_investimento(self,start_date,end_date):

        total,total_426,total_4286,total_4296,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0

        total_426 = self.get_account_balance('426',start_date,end_date)
        total_4286 = self.get_account_balance('4286',start_date,end_date)
        total_4296 = self.get_account_balance('4296',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_426) - abs(total_4286) - abs(total_4296) + abs(total_454) - abs(total_459)

        return total

    def get_ativos_intangiveis(self,start_date,end_date):

        total,total_44,total_453,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0

        total_44 = self.get_account_balance('444',start_date,end_date)
        total_453 = self.get_account_balance('453',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_44) + abs(total_453) + abs(total_454) - abs(total_459)

        return total

    def get_trespasse_goodwill(self,start_date,end_date):

        total,total_441,total_4481,total_4491 = 0.0,0.0,0.0,0.0

        total_441 = self.get_account_balance('441',start_date,end_date)
        total_4481 = self.get_account_balance('4481',start_date,end_date)
        total_4491 = self.get_account_balance('4491',start_date,end_date)
        total = abs(total_441) - abs(total_4481) - abs(total_4491) 

        return total

    def get_projetos_desenvolvimento(self,start_date,end_date):

        total,total_437,total_4387,total_4397,total_4527,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        '''total_437 = self.get_account_balance('437',start_date,end_date)
        total_4387 = self.get_account_balance('4387',start_date,end_date)
        total_4397 = self.get_account_balance('4397',start_date,end_date)
        total_4527 = self.get_account_balance('4527',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_437) - abs(total_4387) - abs(total_4397) + abs(total_4527) + abs(total_454) - abs(total_459)'''
        total = 0
        return total

    def get_propriedade_industrial(self,start_date,end_date):

        total,total_442,total_4482,total_4492,total_453,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_442 = self.get_account_balance('442',start_date,end_date)
        total_4482 = self.get_account_balance('4482',start_date,end_date)
        total_4492 = self.get_account_balance('4492',start_date,end_date)
        total_453 = self.get_account_balance('453',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_442) - abs(total_4482) - abs(total_4492) + abs(total_453) + abs(total_454) - abs(total_459)

        return total

    def get_programas_computador(self,start_date,end_date):

        total,total_443,total_4483,total_4493,total_453,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_443 = self.get_account_balance('443',start_date,end_date)
        total_4483 = self.get_account_balance('4483',start_date,end_date)
        total_4493 = self.get_account_balance('4493',start_date,end_date)
        total_453 = self.get_account_balance('453',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_443) - abs(total_4483) - abs(total_4493) + abs(total_453) + abs(total_454) - abs(total_459)

        return total

    def get_outros_ativos_fixos_intangiveis(self,start_date,end_date):

        total,total_446,total_4486,total_4496,total_453,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_446 = self.get_account_balance('446',start_date,end_date)
        total_4486 = self.get_account_balance('4486',start_date,end_date)
        total_4496 = self.get_account_balance('4496',start_date,end_date)
        total_453 = self.get_account_balance('453',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_446) - abs(total_4486) - abs(total_4496) + abs(total_453) + abs(total_454) - abs(total_459)

        return total

#####################################
    def get_part_financeiras_metodo_equivalencia(self,start_date,end_date):

        total,total_4111,total_4121,total_4496,total_419 = 0.0,0.0,0.0,0.0,0.0

        total_4111 = self.get_account_balance('4111',start_date,end_date)
        total_4121 = self.get_account_balance('4121',start_date,end_date)
        total_4131 = self.get_account_balance('4131',start_date,end_date)
        total_419 = self.get_account_balance('419',start_date,end_date)

        total = abs(total_4111) + abs(total_4121) + abs(total_4131) - abs(total_419)

        return total

    def get_part_financeiras_outros_metodos(self,start_date,end_date):

        total,total_4112,total_4122,total_4132,total_4141,total_419 = 0.0,0.0,0.0,0.0,0.0,0.0

        total_4112 = self.get_account_balance('4112',start_date,end_date)
        total_4122 = self.get_account_balance('4122',start_date,end_date)
        total_4132 = self.get_account_balance('4132',start_date,end_date)
        total_4141 = self.get_account_balance('4141',start_date,end_date)
        total_419 = self.get_account_balance('419',start_date,end_date)
        total = abs(total_4112) + abs(total_4122) + abs(total_4132) + abs(total_4141) - abs(total_419)

        return total

    def get_at_nao_cor_acionistas_socios(self,start_date,end_date):

        total,total_256,total_258,total_269 = 0.0,0.0,0.0,0.0

        total_256 = self.get_account_balance('256',start_date,end_date)
        total_258 = self.get_account_balance('258',start_date,end_date)
        total_269 = self.get_account_balance('269',start_date,end_date)

        total = abs(total_256) + abs(total_258) + abs(total_269)

        return total

    def get_at_nao_cor_outros_ativos_financeiros(self,start_date,end_date):

        total,total_446,total_4486,total_4496,total_453,total_454,total_459 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        '''total_446 = self.get_account_balance('446',start_date,end_date)
        total_4486 = self.get_account_balance('4486',start_date,end_date)
        total_4496 = self.get_account_balance('4496',start_date,end_date)
        total_453 = self.get_account_balance('453',start_date,end_date)
        total_454 = self.get_account_balance('454',start_date,end_date)
        total_459 = self.get_account_balance('459',start_date,end_date)
        total = abs(total_446) - abs(total_4486) - abs(total_4496) + abs(total_453) + abs(total_454) - abs(total_459)'''
        total = 0

        return total

    def get_ativos_por_impostos_diferidos(self,start_date,end_date):

        total,total_2641 = 0.0,0.0

        total_2641 = self.get_account_balance('2641',start_date,end_date)

        total = abs(total_2641)

        return total

    def get_ativos_nao_correntes_detidos_venda(self,start_date,end_date):

        total,total_46 = 0.0,0.0

        total_46 = self.get_account_balance('46',start_date,end_date)

        total = abs(total_46)

        return total

    def get_total_ativo_nao_corrente(self,start_date,end_date):

        total,total_ativos_fixos,total_prop_investimento,total_ativos_intangiveis = 0.0,0.0,0.0,0.0
        total_part_financeiras_metodo_equivalencia,total_part_financeiras_outros_metodos,total_at_nao_cor_acionistas_socios,total_at_nao_cor_outros_ativos_financeiros = 0.0,0.0,0.0,0.0
        total_ativos_por_impostos_diferidos,total_ativos_nao_correntes_detidos_venda = 0.0,0.0
        
        total_ativos_fixos = self.get_ativos_fixos_tangiveis(start_date,end_date)
        total_prop_investimento = self.get_propridades_investimento(start_date,end_date)
        total_ativos_intangiveis = self.get_ativos_intangiveis(start_date,end_date)
        total_part_financeiras_metodo_equivalencia = self.get_part_financeiras_metodo_equivalencia(start_date,end_date)
        total_part_financeiras_outros_metodos = self.get_part_financeiras_outros_metodos(start_date,end_date)
        total_at_nao_cor_acionistas_socios = self.get_at_nao_cor_acionistas_socios(start_date,end_date)
        total_at_nao_cor_outros_ativos_financeiros = self.get_at_nao_cor_outros_ativos_financeiros(start_date,end_date)
        total_ativos_por_impostos_diferidos = self.get_ativos_por_impostos_diferidos(start_date,end_date)
        total_ativos_nao_correntes_detidos_venda = self.get_ativos_nao_correntes_detidos_venda(start_date,end_date)
        total = abs(total_ativos_fixos) + abs(total_prop_investimento) + abs(total_ativos_intangiveis) + abs(total_part_financeiras_metodo_equivalencia) + abs(total_part_financeiras_outros_metodos) + abs(total_at_nao_cor_acionistas_socios) + abs(total_at_nao_cor_outros_ativos_financeiros) + abs(total_ativos_por_impostos_diferidos) + abs(total_ativos_nao_correntes_detidos_venda)

        return total

    def get_inventarios(self,start_date,end_date):

        total,total_31,total_32,total_33,total_34,total_35,total_36,total_37 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_31 = self.get_account_balance('31',start_date,end_date)
        total_32 = self.get_account_balance('32',start_date,end_date)
        total_33 = self.get_account_balance('33',start_date,end_date)
        total_34 = self.get_account_balance('34',start_date,end_date)
        total_35 = self.get_account_balance('35',start_date,end_date)
        total_36 = self.get_account_balance('36',start_date,end_date)
        total_37 = self.get_account_balance('37',start_date,end_date)
        total = abs(total_31) + abs(total_32) + abs(total_33) + abs(total_34) + abs(total_35) + abs(total_36) + abs(total_37)

        return total

    def get_ativos_biologicos(self,start_date,end_date):

        total,total_31 = 0.0,0.0

        total_31 = self.get_account_balance('31',start_date,end_date)

        total = abs(total_31)

        return total

    def get_mercadorias(self,start_date,end_date):

        total,total_32 = 0.0,0.0

        total_32 = self.get_account_balance('32',start_date,end_date)

        total = abs(total_32)

        return total

    def get_produtos_acabados_intermedios(self,start_date,end_date):

        total,total_33 = 0.0,0.0

        total_33 = self.get_account_balance('33',start_date,end_date)

        total = abs(total_33)

        return total

    def get_subprodutos_desperdicio_residuos_refugos(self,start_date,end_date):

        total,total_34 = 0.0,0.0

        total_34 = self.get_account_balance('34',start_date,end_date)

        total = abs(total_34)

        return total

    def get_produtos_trabalhos_curso(self,start_date,end_date):

        total,total_35 = 0.0,0.0

        total_35 = self.get_account_balance('35',start_date,end_date)

        total = abs(total_35)

        return total

    def get_materias_primas_subsidiarias_consumo(self,start_date,end_date):

        total,total_36 = 0.0,0.0

        total_36 = self.get_account_balance('36',start_date,end_date)

        total = abs(total_36)

        return total

    def get_outros_produtos_consumo(self,start_date,end_date):

        total,total_37 = 0.0,0.0

        total_37 = self.get_account_balance('37',start_date,end_date)

        total = abs(total_37)

        return total

    def get_clientes(self,start_date,end_date):

        total,total_211,total_212,total_216,total_219 = 0.0,0.0,0.0,0.0,0.0

        total_211 = self.get_account_balance('211',start_date,end_date)
        total_212 = self.get_account_balance('212',start_date,end_date)
        total_216 = self.get_account_balance('216',start_date,end_date)
        total_219 = self.get_account_balance('219',start_date,end_date)

        total = abs(total_211) + abs(total_212) + abs(total_216) + abs(total_219)

        return total

    def get_adiantamentos_fornecedores(self,start_date,end_date):

        total,total_228,total_229,total_2613,total_269 = 0.0,0.0,0.0,0.0,0.0

        total_228 = self.get_account_balance('228',start_date,end_date)
        total_229 = self.get_account_balance('229',start_date,end_date)
        total_2613 = self.get_account_balance('2613',start_date,end_date)
        total_269 = self.get_account_balance('269',start_date,end_date)

        total = abs(total_228) - abs(total_229) + abs(total_2613) - abs(total_269)

        return total

    def get_at_cor_estado_e_outros_entes_publicos(self,start_date,end_date):

        total,total_24 = 0.0,0.0

        total_24 = self.get_account_balance('24',start_date,end_date)

        total = abs(total_24)

        return total

    def get_at_cor_acionistas_socios(self,start_date,end_date):

        total,total_253,total_258,total_259 = 0.0,0.0,0.0,0.0

        total_253 = self.get_account_balance('253',start_date,end_date)
        total_258 = self.get_account_balance('258',start_date,end_date)
        total_259 = self.get_account_balance('259',start_date,end_date)

        total = abs(total_253) + abs(total_258) - abs(total_259)

        return total

    def get_outras_contas_receber(self,start_date,end_date):

        total,total_272,total_273,total_278,total_279,total_2621,total_268,total_269 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_272 = self.get_account_balance('272',start_date,end_date)
        total_273 = self.get_account_balance('273',start_date,end_date)
        total_278 = self.get_account_balance('278',start_date,end_date)
        total_279 = self.get_account_balance('279',start_date,end_date)
        total_2621 = self.get_account_balance('2621',start_date,end_date)
        total_268 = self.get_account_balance('268',start_date,end_date)
        total_269 = self.get_account_balance('269',start_date,end_date)
        total = abs(total_272) + abs(total_273) + abs(total_278) + abs(total_279) + abs(total_2621) + abs(total_268) - abs(total_269)

        return total

    def get_at_cor_diferimentos(self,start_date,end_date):

        total,total_281 = 0.0,0.0

        total_281 = self.get_account_balance('281',start_date,end_date)

        total = abs(total_281)

        return total

    def get_ativos_financeiros_detidos_negociacao(self,start_date,end_date):

        total,total_1511,total_1521 = 0.0,0.0,0.0

        total_1511 = self.get_account_balance('1511',start_date,end_date)
        total_1521 = self.get_account_balance('1521',start_date,end_date)

        total = abs(total_1511) + abs(total_1521)

        return total

    def get_at_cor_outros_ativos_financeiros(self,start_date,end_date):

        total,total_1531 = 0.0,0.0

        total_1531 = self.get_account_balance('1531',start_date,end_date)

        total = abs(total_1531)

        return total

    def get_caixa_depositos_bancarios(self,start_date,end_date):

        total,total_11,total_12,total_13,total_14 = 0.0,0.0,0.0,0.0,0.0

        total_11 = self.get_account_balance('11',start_date,end_date)
        total_12 = self.get_account_balance('12',start_date,end_date)
        total_13 = self.get_account_balance('13',start_date,end_date)
        total_14 = self.get_account_balance('14',start_date,end_date)

        total = abs(total_11) + abs(total_12) + abs(total_13) + abs(total_14)

        return total

    def get_total_ativo_corrente(self,start_date,end_date):

        total,total_inventarios,total_clientes,total_adiantamentos_fornecedores,total_at_cor_estado_e_outros_entes_publicos = 0.0,0.0,0.0,0.0,0.0
        total_at_cor_acionistas_socios,total_outras_contas_receber,total_at_cor_diferimentos,total_ativos_financeiros_detidos_negociacao = 0.0,0.0,0.0,0.0
        total_at_cor_outros_ativos_financeiros,total_caixa_depositos_bancarios = 0.0,0.0
        
        total_inventarios = self.get_inventarios(start_date,end_date)
        total_clientes = self.get_clientes(start_date,end_date)
        total_adiantamentos_fornecedores = self.get_adiantamentos_fornecedores(start_date,end_date)
        total_at_cor_estado_e_outros_entes_publicos = self.get_at_cor_estado_e_outros_entes_publicos(start_date,end_date)
        total_at_cor_acionistas_socios = self.get_at_cor_acionistas_socios(start_date,end_date)
        total_outras_contas_receber = self.get_outras_contas_receber(start_date,end_date)
        total_at_cor_diferimentos = self.get_at_cor_diferimentos(start_date,end_date)
        total_ativos_financeiros_detidos_negociacao = self.get_ativos_financeiros_detidos_negociacao(start_date,end_date)
        total_at_cor_outros_ativos_financeiros = self.get_at_cor_outros_ativos_financeiros(start_date,end_date)
        total_caixa_depositos_bancarios = self.get_caixa_depositos_bancarios(start_date,end_date)
        total = abs(total_inventarios) + abs(total_clientes) + abs(total_adiantamentos_fornecedores) + abs(total_at_cor_estado_e_outros_entes_publicos) + abs(total_at_cor_acionistas_socios) + abs(total_outras_contas_receber) + abs(total_at_cor_diferimentos) + abs(total_ativos_financeiros_detidos_negociacao) + abs(total_at_cor_outros_ativos_financeiros) + abs(total_caixa_depositos_bancarios)

        return total

    def get_total_ativo(self,start_date,end_date):

        total,total_ativo_nao_corrente,total_ativo_corrente = 0.0,0.0,0.0

        total_ativo_nao_corrente = self.get_total_ativo_nao_corrente(start_date,end_date)
        total_ativo_corrente = self.get_total_ativo_corrente(start_date,end_date)

        total = abs(total_ativo_nao_corrente) + abs(total_ativo_corrente)

        return total

########################################################################################################################################

############################################################# CAPITAL PRÓPRIO ##########################################################

    def get_capital_realizado(self,start_date,end_date):

        total,total_51,total_251,total_252 = 0.0,0.0,0.0,0.0

        total_51 = self.get_account_balance('51',start_date,end_date)
        total_251 = self.get_account_balance('251',start_date,end_date)
        total_252 = self.get_account_balance('252',start_date,end_date)

        total = abs(total_51) + abs(total_251) - abs(total_252)

        return total

    def get_acoes_proprias(self,start_date,end_date):

        total,total_52 = 0.0,0.0

        total_52 = self.get_account_balance('52',start_date,end_date)

        total = abs(total_52)

        return total

    def get_prestacoes_suplementares(self,start_date,end_date):

        total,total_53 = 0.0,0.0

        total_53 = self.get_account_balance('53',start_date,end_date)

        total = abs(total_53)

        return total

    def get_premios_emissao(self,start_date,end_date):

        total,total_54 = 0.0,0.0

        total_54 = self.get_account_balance('54',start_date,end_date)

        total = abs(total_54)

        return total

    def get_reservas_legais(self,start_date,end_date):

        total,total_581 = 0.0,0.0

        total_581 = self.get_account_balance('581',start_date,end_date)

        total = abs(total_581)

        return total

    def get_outras_reservas(self,start_date,end_date):

        total,total_588 = 0.0,0.0

        total_588 = self.get_account_balance('588',start_date,end_date)

        total = abs(total_588)

        return total

    def get_excedentes_revalorizacao(self,start_date,end_date):

        total,total_56 = 0.0,0.0

        total_56 = self.get_account_balance('56',start_date,end_date)

        total = abs(total_56)

        return total

    def get_ajustamentos_ativos_financeiros(self,start_date,end_date):

        total,total_55 = 0.0,0.0

        total_55 = self.get_account_balance('55',start_date,end_date)

        total = abs(total_55)

        return total

    def get_outras_variacoes_capital_proprio(self,start_date,end_date):

        total,total_57 = 0.0,0.0

        total_57 = self.get_account_balance('57',start_date,end_date)

        total = abs(total_57)

        return total

    def get_resultados_transitados(self,start_date,end_date):

        total,total_591 = 0.0,0.0

        total_591 = self.get_account_balance('591',start_date,end_date)

        total = total_591

        return total

    def get_resultados_liquidos_periodo(self,start_date,end_date):

        total,total_593 = 0.0,0.0

        total_593 = self.get_account_balance('593',start_date,end_date)

        total = total_593

        return total

    def get_total_capital_proprio_antes_interesses(self,start_date,end_date):

        total,total_capital_realizado,total_acoes_proprias,total_prestacoes_suplementares,total_premios_emissao = 0.0,0.0,0.0,0.0,0.0
        total_reservas_legais,total_outras_reservas,total_excedentes_revalorizacao,total_ativos_ajustamentos_ativos_financeiros = 0.0,0.0,0.0,0.0
        total_outras_variacoes_capital_proprio,total_resultados_transitados,total_resultados_liquidos_periodo = 0.0,0.0,0.0
        
        total_capital_realizado = self.get_capital_realizado(start_date,end_date)
        total_acoes_proprias = self.get_acoes_proprias(start_date,end_date)
        total_prestacoes_suplementares = self.get_prestacoes_suplementares(start_date,end_date)
        total_premios_emissao = self.get_premios_emissao(start_date,end_date)
        total_reservas_legais = self.get_reservas_legais(start_date,end_date)
        total_outras_reservas = self.get_outras_reservas(start_date,end_date)
        total_excedentes_revalorizacao = self.get_excedentes_revalorizacao(start_date,end_date)
        total_ativos_ajustamentos_ativos_financeiros = self.get_ajustamentos_ativos_financeiros(start_date,end_date)
        total_outras_variacoes_capital_proprio = self.get_outras_variacoes_capital_proprio(start_date,end_date)
        total_resultados_transitados = self.get_resultados_transitados(start_date,end_date)
        total_resultados_liquidos_periodo = self.get_resultados_liquidos_periodo(start_date,end_date)
        total = abs(total_capital_realizado) + abs(total_acoes_proprias) + abs(total_prestacoes_suplementares) + abs(total_premios_emissao) + abs(total_reservas_legais) + abs(total_outras_reservas) + abs(total_excedentes_revalorizacao) + abs(total_ativos_ajustamentos_ativos_financeiros) + abs(total_outras_variacoes_capital_proprio) + total_resultados_transitados + total_resultados_liquidos_periodo

        return total

    def get_interesses_minoritarios(self,start_date,end_date):

        total,total_1531 = 0.0,0.0

        total_1531 = self.get_account_balance('1531',start_date,end_date)

        total = 0

        return total

    def get_total_capital_proprio(self,start_date,end_date):

        total,total_capital_proprio_antes_interesses,total_interesses_minoritarios = 0.0,0.0,0.0
        
        total_capital_proprio_antes_interesses = self.get_total_capital_proprio_antes_interesses(start_date,end_date)
        total_interesses_minoritarios = self.get_interesses_minoritarios(start_date,end_date)

        total = total_capital_proprio_antes_interesses + total_interesses_minoritarios

        return total

########################################################################################################################################

############################################################## PASSIVO #################################################################

    def get_provisoes(self,start_date,end_date):

        total,total_29 = 0.0,0.0

        total_29 = self.get_account_balance('29',start_date,end_date)

        total = abs(total_29)

        return total

    def get_pas_nao_cor_financiamentos_obtidos(self,start_date,end_date):

        total,total_23 = 0.0,0.0

        total_23 = self.get_account_balance('23',start_date,end_date)

        total = abs(total_23)

        return total

    def get_responsabilidades_beneficios_pos_emprego(self,start_date,end_date):

        total,total_263 = 0.0,0.0

        total_263 = self.get_account_balance('263',start_date,end_date)

        total = abs(total_263)

        return total

    def get_passivos_impostos_diferidos(self,start_date,end_date):

        total,total_2642 = 0.0,0.0

        total_2642 = self.get_account_balance('2642',start_date,end_date)

        total = abs(total_2642)

        return total

    def get_pas_nao_cor_outras_contas_pagar(self,start_date,end_date):

        total,total_277,total_2611,total_2612,total_265 = 0.0,0.0,0.0,0.0,0.0

        total_277 = self.get_account_balance('277',start_date,end_date)
        total_2611 = self.get_account_balance('2611',start_date,end_date)
        total_2612 = self.get_account_balance('2612',start_date,end_date)
        total_265 = self.get_account_balance('265',start_date,end_date)

        total = abs(total_277) + abs(total_2611) + abs(total_2612) + abs(total_265)

        return total

    def get_total_passivo_nao_corrente(self,start_date,end_date):

        total,total_provisoes,total_pas_nao_cor_financiamentos_obtidos,total_responsabilidades_beneficios_pos_emprego,total_passivos_impostos_diferidos,total_pas_nao_cor_outras_contas_pagar = 0.0,0.0,0.0,0.0,0.0,0.0

        total_provisoes = self.get_provisoes(start_date,end_date)
        total_pas_nao_cor_financiamentos_obtidos = self.get_pas_nao_cor_financiamentos_obtidos(start_date,end_date)
        total_responsabilidades_beneficios_pos_emprego = self.get_responsabilidades_beneficios_pos_emprego(start_date,end_date)
        total_passivos_impostos_diferidos = self.get_passivos_impostos_diferidos(start_date,end_date)
        total_pas_nao_cor_outras_contas_pagar = self.get_pas_nao_cor_outras_contas_pagar(start_date,end_date)

        total = abs(total_provisoes) + abs(total_pas_nao_cor_financiamentos_obtidos) + abs(total_responsabilidades_beneficios_pos_emprego) + abs(total_passivos_impostos_diferidos) + abs(total_pas_nao_cor_outras_contas_pagar)

        return total

    def get_pas_cor_fornecedores(self,start_date,end_date):

        total,total_221,total_222,total_225,total_226 = 0.0,0.0,0.0,0.0,0.0

        total_221 = self.get_account_balance('221',start_date,end_date)
        total_222 = self.get_account_balance('222',start_date,end_date)
        total_225 = self.get_account_balance('225',start_date,end_date)
        total_226 = self.get_account_balance('226',start_date,end_date)

        total = abs(total_221) + abs(total_222) + abs(total_225) + abs(total_226)

        return total

    def get_adiantamento_clientes(self,start_date,end_date):

        total,total_218,total_266 = 0.0,0.0,0.0

        total_218 = self.get_account_balance('218',start_date,end_date)
        total_266 = self.get_account_balance('266',start_date,end_date)

        total = abs(total_218) + abs(total_266)

        return total

    def get_pas_cor_estado_outros_entes_publicos(self,start_date,end_date):

        total,total_24 = 0.0,0.0

        total_24 = self.get_account_balance('24',start_date,end_date)

        total = abs(total_24)

        return total

    def get_pas_cor_acionistas_socios(self,start_date,end_date):

        total,total_254,total_255,total_258 = 0.0,0.0,0.0,0.0

        total_254 = self.get_account_balance('254',start_date,end_date)
        total_255 = self.get_account_balance('255',start_date,end_date)
        total_258 = self.get_account_balance('258',start_date,end_date)

        total = abs(total_254) + abs(total_255) + abs(total_258)

        return total

    def get_pas_cor_financiamentos_obtidos(self,start_date,end_date):

        total,total_23 = 0.0,0.0

        total_23 = self.get_account_balance('23',start_date,end_date)

        total = abs(total_23)

        return total

    def get_pas_cor_outras_contas_pagar(self,start_date,end_date):

        total,total_271,total_276,total_278,total_2611,total_2612,total_2622,total_268 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_271 = self.get_account_balance('271',start_date,end_date)
        total_276 = self.get_account_balance('276',start_date,end_date)
        total_278 = self.get_account_balance('278',start_date,end_date)
        total_2611 = self.get_account_balance('2611',start_date,end_date)
        total_2612 = self.get_account_balance('2612',start_date,end_date)
        total_2622 = self.get_account_balance('2622',start_date,end_date)
        total_268 = self.get_account_balance('268',start_date,end_date)

        total = abs(total_271) + abs(total_276) + abs(total_278) + abs(total_2611) + abs(total_2612) + abs(total_2622) + abs(total_268)

        return total

    def get_passivos_financeiros_detidos_negociacao(self,start_date,end_date):

        total,total_1512,total_1522 = 0.0,0.0,0.0

        total_1512 = self.get_account_balance('1512',start_date,end_date)
        total_1522 = self.get_account_balance('1522',start_date,end_date)

        total = abs(total_1512) + abs(total_1522)

        return total

    def get_outros_passivos_financeiros(self,start_date,end_date):

        total,total_1532 = 0.0,0.0

        total_1532 = self.get_account_balance('1532',start_date,end_date)

        total = abs(total_1532)

        return total

    def get_pas_cor_diferimentos(self,start_date,end_date):

        total,total_1511,total_1521 = 0.0,0.0,0.0

        total_1511 = self.get_account_balance('1511',start_date,end_date)
        total_1521 = self.get_account_balance('1521',start_date,end_date)

        total = 0

        return total

    def get_total_passivo_corrente(self,start_date,end_date):

        total,total_pas_cor_fornecedores,total_adiantamento_clientes,total_pas_cor_estado_outros_entes_publicos,total_pas_cor_acionistas_socios = 0.0,0.0,0.0,0.0,0.0
        total_pas_cor_financiamentos_obtidos,total_pas_cor_outras_contas_pagar,total_passivos_financeiros_detidos_negociacao,total_outros_passivos_financeiros = 0.0,0.0,0.0,0.0
        total_pas_cor_diferimentos = 0.0
        
        total_pas_cor_fornecedores = self.get_pas_cor_fornecedores(start_date,end_date)
        total_adiantamento_clientes = self.get_adiantamento_clientes(start_date,end_date)
        total_pas_cor_estado_outros_entes_publicos = self.get_pas_cor_estado_outros_entes_publicos(start_date,end_date)
        total_pas_cor_acionistas_socios = self.get_pas_cor_acionistas_socios(start_date,end_date)
        total_pas_cor_financiamentos_obtidos = self.get_pas_cor_financiamentos_obtidos(start_date,end_date)
        total_pas_cor_outras_contas_pagar = self.get_pas_cor_outras_contas_pagar(start_date,end_date)
        total_passivos_financeiros_detidos_negociacao = self.get_passivos_financeiros_detidos_negociacao(start_date,end_date)
        total_outros_passivos_financeiros = self.get_outros_passivos_financeiros(start_date,end_date)
        total_pas_cor_diferimentos = self.get_pas_cor_diferimentos(start_date,end_date)

        total = abs(total_pas_cor_fornecedores) + abs(total_adiantamento_clientes) + abs(total_pas_cor_estado_outros_entes_publicos) + abs(total_pas_cor_acionistas_socios) + abs(total_pas_cor_financiamentos_obtidos) + abs(total_pas_cor_outras_contas_pagar) + abs(total_passivos_financeiros_detidos_negociacao) + abs(total_outros_passivos_financeiros) + abs(total_pas_cor_diferimentos)

        return total

    def get_total_passivo(self,start_date,end_date):

        total,total_passivo_nao_corrente,total_passivo_corrente = 0.0,0.0,0.0

        total_passivo_nao_corrente = self.get_total_passivo_nao_corrente(start_date,end_date)
        total_passivo_corrente = self.get_total_passivo_corrente(start_date,end_date)

        total = abs(total_passivo_nao_corrente) + abs(total_passivo_corrente)

        return total

    def get_total_capital_proprio_e_passivo(self,start_date,end_date):

        total,total_capital_proprio,total_passivo = 0.0,0.0,0.0

        total_capital_proprio = self.get_total_capital_proprio(start_date,end_date)
        total_passivo = self.get_total_passivo(start_date,end_date)

        total = abs(total_capital_proprio) + abs(total_passivo)

        return total

########################################################################################################################################

    def get_account_balance(self,code, start_date, end_date):
        balance = 0.0

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','=',code))

        accounts = self.env['account.account'].search(domain,order='sequence')

        for rec in accounts:
            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            balance = account_balance
            _logger.info("BALANCE:::::::::::::::: - %s"%(balance))

        return balance

    def get_account_data(self,account_id, start_date, end_date):
        balance = 0.0

        account = self.env['account.account'].browse(account_id)
        default_domain = account._move_domain_get()
        
        sub_accounts = account.with_context({'show_parent_account':True}).search([('id','child_of',[account_id])])
        search_domain = default_domain[:]
        search_domain.insert(0,('account_id','in',sub_accounts.ids))
        search_domain.insert(0,('parent_state','!=','draft'))
        search_domain.insert(0,('parent_state','!=','cancel'))
        search_domain.insert(0,('date','>=',start_date))
        search_domain.insert(0,('date','<=',end_date))
        for aml in self.env['account.move.line'].search(search_domain):
            balance += aml.debit - aml.credit
        
        return balance

    def get_data(self,start_date,end_date,rubric,type):

        _logger.info("RUBRIC:::::::::::::::: - %s"%(rubric))

        if type=='1':
            start_date = start_date
            end_date = end_date
        else:
            start_date = self.get_date_previous_year(start_date)
            end_date = self.get_date_previous_year(end_date)

        total = 0.0
        if rubric == 'ativos_fixos_tangiveis':
            total = self.get_ativos_fixos_tangiveis(start_date,end_date)
        elif rubric == 'terrenos_recursos_naturais':
            total = self.get_terrenos_recursos_naturais(start_date,end_date)
        elif rubric == 'edificios_outras_construcoes':
            total = self.get_edificios_outras_construcoes(start_date,end_date)
        elif rubric == 'equipamento_basico':
            total = self.get_equipamento_basico(start_date,end_date)
        elif rubric == 'equipamento_transporte':
            total = self.get_equipamento_transporte(start_date,end_date)
        elif rubric == 'equipamento_administrativo':
            total = self.get_equipamento_administrativo(start_date,end_date)
        elif rubric == 'equipamento_biologico':
            total = self.get_equipamento_biologico(start_date,end_date)
        elif rubric == 'outros_ativos_fixos_tangiveis':
            total = self.get_outros_ativos_fixos_tangiveis(start_date,end_date)
        elif rubric == 'propridades_investimento':
            total = self.get_propridades_investimento(start_date,end_date)
        elif rubric == 'prop_terrenos_recursos_naturais':
            total = self.get_prop_terrenos_recursos_naturais(start_date,end_date)
        elif rubric == 'prop_edificios_outras_construcoes':
            total = self.get_prop_edificios_outras_construcoes(start_date,end_date)
        elif rubric == 'prop_outras_propriedades_investimento':
            total = self.get_prop_outras_propriedades_investimento(start_date,end_date)
        elif rubric == 'ativos_intangiveis':
            total = self.get_ativos_intangiveis(start_date,end_date)
        elif rubric == 'trespasse_goodwill':
            total = self.get_trespasse_goodwill(start_date,end_date)
        elif rubric == 'projetos_desenvolvimento':
            total = self.get_projetos_desenvolvimento(start_date,end_date)
        elif rubric == 'propriedade_industrial':
            total = self.get_propriedade_industrial(start_date,end_date)
        elif rubric == 'programas_computador':
            total = self.get_programas_computador(start_date,end_date)
        elif rubric == 'outros_ativos_fixos_intangiveis':
            total = self.get_outros_ativos_fixos_intangiveis(start_date,end_date)

        elif rubric == 'part_financeiras_metodo_equivalencia':
            total = self.get_part_financeiras_metodo_equivalencia(start_date,end_date)
        elif rubric == 'part_financeiras_outros_metodos':
            total = self.get_part_financeiras_outros_metodos(start_date,end_date)
        elif rubric == 'at_nao_cor_acionistas_socios':
            total = self.get_at_nao_cor_acionistas_socios(start_date,end_date)
        elif rubric == 'at_nao_cor_outros_ativos_financeiros':
            total = self.get_at_nao_cor_outros_ativos_financeiros(start_date,end_date)
        elif rubric == 'ativos_por_impostos_diferidos':
            total = self.get_ativos_por_impostos_diferidos(start_date,end_date)
        elif rubric == 'ativos_nao_correntes_detidos_venda':
            total = self.get_ativos_nao_correntes_detidos_venda(start_date,end_date)
        elif rubric == 'total_ativo_nao_corrente':
            total = self.get_total_ativo_nao_corrente(start_date,end_date)
        elif rubric == 'inventarios':
            total = self.get_inventarios(start_date,end_date)
        elif rubric == 'ativos_biologicos':
            total = self.get_ativos_biologicos(start_date,end_date)
        elif rubric == 'mercadorias':
            total = self.get_mercadorias(start_date,end_date)
        elif rubric == 'produtos_acabados_intermedios':
            total = self.get_produtos_acabados_intermedios(start_date,end_date)
        elif rubric == 'subprodutos_desperdicio_residuos_refugos':
            total = self.get_subprodutos_desperdicio_residuos_refugos(start_date,end_date)
        elif rubric == 'produtos_trabalhos_curso':
            total = self.get_produtos_trabalhos_curso(start_date,end_date)
        elif rubric == 'materias_primas_subsidiarias_consumo':
            total = self.get_materias_primas_subsidiarias_consumo(start_date,end_date)
        elif rubric == 'outros_produtos_consumo':
            total = self.get_outros_produtos_consumo(start_date,end_date)
        elif rubric == 'clientes':
            total = self.get_clientes(start_date,end_date)
        elif rubric == 'adiantamentos_fornecedores':
            total = self.get_adiantamentos_fornecedores(start_date,end_date)
        elif rubric == 'at_cor_estado_e_outros_entes_publicos':
            total = self.get_at_cor_estado_e_outros_entes_publicos(start_date,end_date)
        elif rubric == 'at_cor_acionistas_socios':
            total = self.get_at_cor_acionistas_socios(start_date,end_date)
        elif rubric == 'outras_contas_receber':
            total = self.get_outras_contas_receber(start_date,end_date)
        elif rubric == 'at_cor_diferimentos':
            total = self.get_at_cor_diferimentos(start_date,end_date)
        elif rubric == 'ativos_financeiros_detidos_negociacao':
            total = self.get_ativos_financeiros_detidos_negociacao(start_date,end_date)
        elif rubric == 'at_cor_outros_ativos_financeiros':
            total = self.get_at_cor_outros_ativos_financeiros(start_date,end_date)
        elif rubric == 'caixa_depositos_bancarios':
            total = self.get_caixa_depositos_bancarios(start_date,end_date)
        elif rubric == 'total_ativo_corrente':
            total = self.get_total_ativo_corrente(start_date,end_date)
        elif rubric == 'total_ativo':
            total = self.get_total_ativo(start_date,end_date)

        elif rubric == 'capital_realizado':
            total = self.get_capital_realizado(start_date,end_date)
        elif rubric == 'acoes_proprias':
            total = self.get_acoes_proprias(start_date,end_date)
        elif rubric == 'prestacoes_suplementares':
            total = self.get_prestacoes_suplementares(start_date,end_date)
        elif rubric == 'premios_emissao':
            total = self.get_premios_emissao(start_date,end_date)
        elif rubric == 'reservas_legais':
            total = self.get_reservas_legais(start_date,end_date)
        elif rubric == 'outras_reservas':
            total = self.get_outras_reservas(start_date,end_date)
        elif rubric == 'excedentes_revalorizacao':
            total = self.get_excedentes_revalorizacao(start_date,end_date)
        elif rubric == 'ajustamentos_ativos_financeiros':
            total = self.get_ajustamentos_ativos_financeiros(start_date,end_date)
        elif rubric == 'outras_variacoes_capital_proprio':
            total = self.get_outras_variacoes_capital_proprio(start_date,end_date)
        elif rubric == 'resultados_transitados':
            total = self.get_resultados_transitados(start_date,end_date)
        elif rubric == 'resultados_liquidos_periodo':
            total = self.get_resultados_liquidos_periodo(start_date,end_date)
        elif rubric == 'total_capital_proprio_antes_interesses':
            total = self.get_total_capital_proprio_antes_interesses(start_date,end_date)
        elif rubric == 'interesses_minoritarios':
            total = self.get_interesses_minoritarios(start_date,end_date)
        elif rubric == 'total_capital_proprio':
            total = self.get_total_capital_proprio(start_date,end_date)

        elif rubric == 'provisoes':
            total = self.get_provisoes(start_date,end_date)
        elif rubric == 'pas_nao_cor_financiamentos_obtidos':
            total = self.get_pas_nao_cor_financiamentos_obtidos(start_date,end_date)
        elif rubric == 'responsabilidades_beneficios_pos_emprego':
            total = self.get_responsabilidades_beneficios_pos_emprego(start_date,end_date)
        elif rubric == 'passivos_impostos_diferidos':
            total = self.get_passivos_impostos_diferidos(start_date,end_date)
        elif rubric == 'pas_nao_cor_outras_contas_pagar':
            total = self.get_pas_nao_cor_outras_contas_pagar(start_date,end_date)
        elif rubric == 'total_passivo_nao_corrente':
            total = self.get_total_passivo_nao_corrente(start_date,end_date)
        elif rubric == 'pas_cor_fornecedores':
            total = self.get_pas_cor_fornecedores(start_date,end_date)
        elif rubric == 'adiantamento_clientes':
            total = self.get_adiantamento_clientes(start_date,end_date)
        elif rubric == 'pas_cor_estado_outros_entes_publicos':
            total = self.get_pas_cor_estado_outros_entes_publicos(start_date,end_date)
        elif rubric == 'pas_cor_acionistas_socios':
            total = self.get_pas_cor_acionistas_socios(start_date,end_date)
        elif rubric == 'pas_cor_financiamentos_obtidos':
            total = self.get_pas_cor_financiamentos_obtidos(start_date,end_date)
        elif rubric == 'pas_cor_outras_contas_pagar':
            total = self.get_pas_cor_outras_contas_pagar(start_date,end_date)
        elif rubric == 'passivos_financeiros_detidos_negociacao':
            total = self.get_passivos_financeiros_detidos_negociacao(start_date,end_date)
        elif rubric == 'outros_passivos_financeiros':
            total = self.get_outros_passivos_financeiros(start_date,end_date)
        elif rubric == 'pas_cor_diferimentos':
            total = self.get_pas_cor_diferimentos(start_date,end_date)
        elif rubric == 'total_passivo_corrente':
            total = self.get_total_passivo_corrente(start_date,end_date)
        elif rubric == 'total_passivo':
            total = self.get_total_passivo(start_date,end_date)
        elif rubric == 'total_capital_proprio_e_passivo':
            total = self.get_total_capital_proprio_e_passivo(start_date,end_date)

        return total
