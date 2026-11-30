# -*- coding: utf-8 -*-
# Copyright 2016 Onestein (<http://www.onestein.eu>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from lxml import etree

from odoo import api, fields, models, tools, SUPERUSER_ID, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval
from odoo.tools.translate import _
from datetime import datetime, date

class TMSBooking(models.Model):
    _inherit = 'tms.booking'

    def action_print(self):
        return self.env.ref('tms_reports.action_report_tms_booking').report_action(self)

