# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
#import base64
import logging

from odoo import api, fields, models, _

_logger = logging.getLogger(__name__)

class EfaturaDomainType(models.Model):
    _name = 'efatura.domain.type'
    _description = "Domain Type"

    name = fields.Char(string='Name', required=True)
    code = fields.Char(string='Code')

class EfaturaDomain(models.Model):
    _name = 'efatura.domain'
    _description = "Domain"
    _order = 'domain_type_id,ordering'

    name = fields.Char(string='Name', required=True)
    shortcut = fields.Char(string='Shortcut')
    shortdesc = fields.Char(string='Short description')
    domain_type_id = fields.Many2one('efatura.domain.type', 'Domain Type', index=True)
    domain = fields.Char(related='domain_type_id.code',string='Domain',store=True)
    ordering = fields.Integer(string='Ordering',default=0)
    active = fields.Boolean(string='Active',default=True)

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):        
        """ This function filters Journals list 
        """
        """ Below section is to filter Journals
        """
        context = self.env.context or {}

        if context and 'debit_note_issue_reasons' in context:
            reasons = []

            self.env.cr.execute("""select id from efatura_domain where domain = 'razao_emissao_dfe' and shortcut in ('2','3','4','6','8','9','DD')""")
            result = self.env.cr.fetchall()
            if result:
                for res in result:
                    reasons.append(res[0])

            args += [('id','in', reasons)]

        if context and 'credit_note_issue_reasons' in context:
            reasons = []

            self.env.cr.execute("""select id from efatura_domain where domain = 'razao_emissao_dfe' and shortcut in ('2','3','6','7','8','9')""")
            result = self.env.cr.fetchall()
            if result:
                for res in result:
                    reasons.append(res[0])

            args += [('id','in', reasons)]

        if context and 'return_note_issue_reasons' in context:
            reasons = []

            self.env.cr.execute("""select id from efatura_domain where domain = 'razao_emissao_dfe' and shortcut in ('2','3','6','7','8','9','0')""")
            result = self.env.cr.fetchall()
            if result:
                for res in result:
                    reasons.append(res[0])

            args += [('id','in', reasons)]

        if context and 'contingency_reasons' in context:
            reasons = []
            transmission_offline = self.env.ref('account_edi_efatura.transmission_mode_2').id
            transmission_off = self.env.ref('account_edi_efatura.transmission_mode_3').id
            if int(context['dfe_transmission_mode']) == int(transmission_offline):
                self.env.cr.execute("""select id from efatura_domain where domain = 'motivo_emissao_contingencia' and shortcut in ('0','1','4','5')""")
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        reasons.append(res[0])
                args += [('id','in', reasons)]
            elif int(context['dfe_transmission_mode']) == int(transmission_off):
                self.env.cr.execute("""select id from efatura_domain where domain = 'motivo_emissao_contingencia' and shortcut in ('0','2','3')""")
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        reasons.append(res[0])

                args += [('id','in', reasons)]

        return super(EfaturaDomain, self).name_search(name, args, operator=operator, limit=limit)

