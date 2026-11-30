# -*- coding: utf-8 -*-
##############################################################################
#
#    Odoo, Open Source Management Solution
#    Copyright (C) 2016 Prime Consulting SA, Cape Verde (<http://prime.cv>).
#
##############################################################################

from odoo import api, models, fields, tools, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT, float_repr
#from odoo.tests.common import Form
from odoo.exceptions import UserError
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.tools.misc import formatLang, format_date, get_lang

from datetime import datetime, date

import logging
_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = "account.move"

    booking_id = fields.Many2one('tms.booking',string='Booking',index=True)
    folio_ids = fields.Many2many(
        "tms.booking.folio",
        "tms_invoice_folio_rel",
        "invoice_id",
        "folio_id",
        string="Folios",
        help="Related Folios",
    )
    folio_number = fields.Char("Folio Number", compute='_compute_folio_numbers',store=True)
    folio_invoice = fields.Boolean(string='Is folio invoice?', compute="_compute_folio_invoice", search='_search_folio_invoice')

    @api.depends('folio_ids')
    def _compute_folio_numbers(self):
        for move in self:
            folio_number, folio_list = '',[]
            for folio in move.folio_ids:
                folio_list.append(folio.name)
            if folio_list:
                folio_number = ",".join(folio_list)
            move.folio_number = folio_number

    def _compute_folio_invoice(self):
        folio_invoice = False
        context = self.env.context
        for rec in self:
            rec.folio_invoice = folio_invoice

    def _search_folio_invoice(self, operator, value):
        data = []
        context = self.env.context
        if 'default_folio_id' in context:
            self.env.cr.execute("""select invoice_id from tms_invoice_folio_rel where folio_id = %s"""%(context['default_folio_id']))
            result = self.env.cr.fetchall()
            for res in result:
                data.append(res[0])
        return [('id', 'in', data)]
    
class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    folio_line_id = fields.Many2one('tms.booking.folio.line',string='Folio Line',index=True)
