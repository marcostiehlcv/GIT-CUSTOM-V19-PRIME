# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)

class TMSDateDimension(models.Model):
    _name = "tms.date.dimension"
    _description = "Date Dimension"

    date_key = fields.Integer(string='Date Key')
    date = fields.Date(string='Date')
    full_day_description = fields.Text(string='Full Day Description')
    day_of_week = fields.Text(string='Day Of Week')
    day_of_week_pt = fields.Text(string='Day Of Week PT')
    day_of_week_pt_short = fields.Text(string='Day Of Week PT Short')
    calendar_month = fields.Text(string='Calendar Month')
    calendar_month_pt = fields.Text(string='Calendar Month PT')
    calendar_year = fields.Integer(string='Calendar Year')
    fiscal_year_month = fields.Text(string='Fiscal Year Month')
    holiday_indicator = fields.Text(string='Holiday Indicator')
    weekday_indicator = fields.Text(string='Weekday Indicator')

