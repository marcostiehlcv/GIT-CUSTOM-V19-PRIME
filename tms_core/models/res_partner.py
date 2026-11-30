# -*- coding: utf-8 -*-
###############################################################################
##
###############################################################################
import time

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _

from datetime import datetime, date

class ResPartner(models.Model):
    _inherit = ['res.partner']

    @api.depends('birth_date')
    def _get_age(self):
        today = date.today()
        age = None
        if self.birth_date:
            birth_date = self.birth_date
            age = int(today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day)))
        self.age = age

    def _search_age(self, operator, value):
        partner_list = []
        if value and operator:
            query = """select id from res_partner where date_part('year',age(birth_date)) %s %s;"""%(operator,value)
            self.env.cr.execute(query)
            result = self.env.cr.fetchall()
            for res in result:
                partner_list.append(res[0])

        return [('id', 'in', partner_list)]

    id_number = fields.Char(string='ID Number')
    gender = fields.Selection(
        [('m', 'Male'), ('f', 'Female'), ('o', 'Other')], 'Gender')
    birth_date = fields.Date('Birth Date')
    age = fields.Integer(string='Age', compute='_get_age', search='_search_age')
    document_type = fields.Selection(
        [('id', 'ID'),
         ('passport', 'Passport')], string='Type of ID')
    partner_type = fields.Selection(
        [('guest', 'Particular'),
         ('agency', 'Agency'),
         ('company', 'Company')], string='Type of Partner',
        default='guest')

    @api.depends('vat', 'company_id', 'company_registry', 'country_id')
    def _compute_same_vat_partner_id(self):
        """
        Override core check: only warn about duplicated VAT inside the
        partner's company (or the current company when not set), so that
        contacts belonging to other companies are ignored.
        """
        Partner = self.with_context(active_test=False).sudo()
        for partner in self:
            partner_id = partner._origin.id
            company = partner.company_id or self.env.company
            domain = [
                ('vat', '=', partner.vat),
                ('company_id', 'in', [False, company.id]),
            ]
            if partner_id:
                domain += [('id', '!=', partner_id), '!', ('id', 'child_of', partner_id)]
            partner.same_vat_partner_id = bool(partner.vat) and not partner.parent_id and Partner.search(domain, limit=1)
