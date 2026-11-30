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

_logger = logging.getLogger(__name__)

class account_income_statement_report(models.TransientModel):
    _name = "account.income.statement.report"
    _description = "Income Statement Report"

    name = fields.Char('Name')
    start_date = fields.Date('Start Date',required=True)
    end_date = fields.Date('End Date',required=True)
    file_type = fields.Selection([('xlsx', 'xlsx'),('pdf', 'PDF')], 'File Type', default='xlsx',required=True)
    file = fields.Binary('File')

    def action_print_report(self):
        for wiz in self:
            context = self.env.context
            if wiz.file_type == 'xlsx':
                datas = {'ids': context.get('active_ids', [])}
                datas['model'] = 'account.income.statement.report'
                datas['form'] = self.read()[0]
                for field in datas['form'].keys():
                    if isinstance(datas['form'][field], tuple):
                        datas['form'][field] = datas['form'][field][0]

                return self.env.ref('primeerp_account_reports.inc_statement_report_xlsx').report_action(self, data=datas)
            else:
                return self.env.ref('primeerp_account_reports.action_report_prime_account_income_statement').report_action(self)

    def get_current_time(self):
        d = datetime.today() - timedelta(hours=1)
        time_corrected = d.strftime('%H:%M')
        return time_corrected

    def get_vendas_prestacao_servicos(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','in',('71','72')))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        return total

    def get_subsidio_exploracao(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','=','74'))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        return total

    def get_ganhos_perdas_imputados(self,start_date,end_date):

        total,total_785,total_685 = 0.0,0.0,0.0

        total_785 = self.get_account_balance('785',start_date,end_date)
        total_685 = self.get_account_balance('685',start_date,end_date)
        total = total_785 - total_685

        return total

    def get_variacao_inventarios_producao(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','=','614'))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        return total

    def get_trabalhos_propria_entidade(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','=','73'))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        return total

    def get_gastos_mercadorias_vendidas_consumidas(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','in',('611','612','613')))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        return total

    def get_fornecimento_servicos_externos(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','=','62'))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        total = total * -1

        return total

    def get_gastos_pessoal(self,start_date,end_date):

        domain = []
        domain.append(('old_account','!=',True))
        domain.append(('code','=','63'))

        accounts = self.env['account.account'].search(domain,order='sequence')

        total = 0.0
        for rec in accounts:

            account_balance = 0.0
            account_balance = self.get_account_data(rec.id,start_date,end_date)
            total += account_balance
            _logger.info("TOTAL:::::::::::::::: - %s"%(total))

        total = total * -1

        return total

    def get_imparidade_inventarios(self,start_date,end_date):

        total,total_652,total_7622 = 0.0,0.0,0.0

        total_652 = self.get_account_balance('652',start_date,end_date)
        total_7622 = self.get_account_balance('7622',start_date,end_date)
        total = -total_652 + total_7622

        return total

    def get_imparidade_dividas(self,start_date,end_date):

        total,total_651,total_7621 = 0.0,0.0,0.0

        total_651 = self.get_account_balance('651',start_date,end_date)
        total_7621 = self.get_account_balance('7621',start_date,end_date)
        total = -total_651 + total_7621

        return total

    def get_provisoes(self,start_date,end_date):

        total,total_67,total_763 = 0.0,0.0,0.0

        total_67 = self.get_account_balance('67',start_date,end_date)
        total_763 = self.get_account_balance('763',start_date,end_date)
        total = -total_67 + total_763

        return total

    def get_imparidade_investimentos_nao_depreciaveis(self,start_date,end_date):

        total,total_653,total_657,total_658,total_7623,total_7627,total_7628 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_653 = self.get_account_balance('653',start_date,end_date)
        total_657 = self.get_account_balance('657',start_date,end_date)
        total_658 = self.get_account_balance('658',start_date,end_date)
        total_7623 = self.get_account_balance('7623',start_date,end_date)
        total_7627 = self.get_account_balance('7627',start_date,end_date)
        total_7628 = self.get_account_balance('7628',start_date,end_date)
        total = -total_653 - total_657 - total_658 + total_7623 + total_7627 + total_7628

        return total

    def get_aumento_reducoes_justo_valor(self,start_date,end_date):

        total,total_77,total_66 = 0.0,0.0,0.0

        total_77 = self.get_account_balance('77',start_date,end_date)
        total_66 = self.get_account_balance('66',start_date,end_date)
        total = +total_77 - total_66

        return total

    def get_outros_rendimentos_ganhos(self,start_date,end_date):

        total,total_781,total_782,total_783,total_784,total_786,total_787,total_788,total_7918,total_7928,total_7988 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_781 = self.get_account_balance('781',start_date,end_date)
        total_782 = self.get_account_balance('782',start_date,end_date)
        total_783 = self.get_account_balance('783',start_date,end_date)
        total_784 = self.get_account_balance('784',start_date,end_date)
        total_786 = self.get_account_balance('786',start_date,end_date)
        total_787 = self.get_account_balance('787',start_date,end_date)
        total_788 = self.get_account_balance('788',start_date,end_date)
        total_7918 = self.get_account_balance('7918',start_date,end_date)
        total_7928 = self.get_account_balance('7928',start_date,end_date)
        total_7988 = self.get_account_balance('7988',start_date,end_date)
        total = +total_781 + total_782 + total_783 + total_784 + total_786 + total_787 + total_788 + total_7918 + total_7928 + total_7988

        return total

    def get_outros_gastos_perdas(self,start_date,end_date):

        total,total_681,total_682,total_683,total_684,total_686,total_687,total_688,total_6918,total_6928,total_6988 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_681 = self.get_account_balance('681',start_date,end_date)
        total_682 = self.get_account_balance('682',start_date,end_date)
        total_683 = self.get_account_balance('683',start_date,end_date)
        total_684 = self.get_account_balance('684',start_date,end_date)
        total_686 = self.get_account_balance('686',start_date,end_date)
        total_687 = self.get_account_balance('687',start_date,end_date)
        total_688 = self.get_account_balance('688',start_date,end_date)
        total_6918 = self.get_account_balance('6918',start_date,end_date)
        total_6928 = self.get_account_balance('6928',start_date,end_date)
        total_6988 = self.get_account_balance('6988',start_date,end_date)
        total = +total_681 + total_682 + total_683 + total_684 + total_686 + total_687 + total_688 + total_6918 + total_6928 + total_6988

        return total

    def get_gastos_reversoes_depreciacao_amortizacao(self,start_date,end_date):

        total,total_64,total_761 = 0.0,0.0,0.0

        total_64 = self.get_account_balance('64',start_date,end_date)
        total_761 = self.get_account_balance('761',start_date,end_date)
        total = -total_64 + total_761

        return total

    def get_imparidade_investimentos_depreciaveis(self,start_date,end_date):

        total,total_654,total_655,total_656,total_7624,total_7625,total_7626 = 0.0,0.0,0.0,0.0,0.0,0.0,0.0

        total_654 = self.get_account_balance('654',start_date,end_date)
        total_655 = self.get_account_balance('655',start_date,end_date)
        total_656 = self.get_account_balance('656',start_date,end_date)
        total_7624 = self.get_account_balance('7624',start_date,end_date)
        total_7625 = self.get_account_balance('7625',start_date,end_date)
        total_7626 = self.get_account_balance('7626',start_date,end_date)
        total = -total_654 - total_655 - total_656 + total_7624 + total_7625 + total_7626

        return total

    def get_juros_rendimentos_similares_obtidos(self,start_date,end_date):

        total,total_7911,total_7921,total_7981 = 0.0,0.0,0.0,0.0

        total_7911 = self.get_account_balance('7911',start_date,end_date)
        total_7921 = self.get_account_balance('7921',start_date,end_date)
        total_7981 = self.get_account_balance('7981',start_date,end_date)
        total = total_7911 + total_7921 + total_7981

        return total

    def get_juros_gastos_similares_suportados(self,start_date,end_date):

        total,total_6911,total_6921,total_6981 = 0.0,0.0,0.0,0.0

        total_6911 = self.get_account_balance('6911',start_date,end_date)
        total_6921 = self.get_account_balance('6921',start_date,end_date)
        total_6981 = self.get_account_balance('6981',start_date,end_date)
        total = total_6911 + total_6921 + total_6981

        return total

    def get_imposto_rendimento_periodo(self,start_date,end_date):

        total,total_2413 = 0.0,0

        total_2413 = self.get_account_balance('2413',start_date,end_date)
        total = total_2413

        return total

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

    def get_total_to_print(self,total):
        
        if total > 0:
            total_return = str(total)
        elif total < 0:
            total_return = '(' + str(total * -1) + ')'
        else:
            total_return = '-'
        
        return total_return

    def get_dm_data(self,start_date,end_date,rubric):

        _logger.info("RUBRIC:::::::::::::::: - %s"%(rubric))
        
        total,total_return = 0.0,''
        if rubric == 'vendas_prestacao_servicos':
            total = self.get_vendas_prestacao_servicos(start_date,end_date)
        elif rubric == 'subsidio_exploracao':
            total = self.get_subsidio_exploracao(start_date,end_date)
        elif rubric == 'ganhos_perdas_imputados':
            total = self.get_ganhos_perdas_imputados(start_date,end_date)
        elif rubric == 'variacao_inventarios_producao':
            total = self.get_variacao_inventarios_producao(start_date,end_date)
        elif rubric == 'trabalhos_propria_entidade':
            total = self.get_trabalhos_propria_entidade(start_date,end_date)
        elif rubric == 'gastos_mercadorias_vendidas_consumidas':
            total = self.get_gastos_mercadorias_vendidas_consumidas(start_date,end_date)
        elif rubric == 'fornecimento_servicos_externos':
            total = self.get_fornecimento_servicos_externos(start_date,end_date)
        elif rubric == 'gastos_pessoal':
            total = self.get_gastos_pessoal(start_date,end_date)
        elif rubric == 'imparidade_inventarios':
            total = self.get_imparidade_inventarios(start_date,end_date)
        elif rubric == 'imparidade_dividas':
            total = self.get_imparidade_dividas(start_date,end_date)
        elif rubric == 'provisoes':
            total = self.get_provisoes(start_date,end_date)
        elif rubric == 'imparidade_investimentos_nao_depreciaveis':
            total = self.get_imparidade_investimentos_nao_depreciaveis(start_date,end_date)
        elif rubric == 'aumento_reducoes_justo_valor':
            total = self.get_aumento_reducoes_justo_valor(start_date,end_date)
        elif rubric == 'outros_rendimentos_ganhos':
            total = self.get_outros_rendimentos_ganhos(start_date,end_date)
        elif rubric == 'outros_gastos_perdas':
            total = self.get_outros_gastos_perdas(start_date,end_date)
        elif rubric == 'gastos_reversoes_depreciacao_amortizacao':
            total = self.get_gastos_reversoes_depreciacao_amortizacao(start_date,end_date)
        elif rubric == 'imparidade_investimentos_depreciaveis':
            total = self.get_imparidade_investimentos_depreciaveis(start_date,end_date)
        elif rubric == 'juros_rendimentos_similares_obtidos':
            total = self.get_juros_rendimentos_similares_obtidos(start_date,end_date)
        elif rubric == 'juros_gastos_similares_suportados':
            total = self.get_juros_gastos_similares_suportados(start_date,end_date)
        elif rubric == 'imposto_rendimento_periodo':
            total = self.get_imposto_rendimento_periodo(start_date,end_date)

        total_return = self.get_total_to_print(total)

        return total_return
