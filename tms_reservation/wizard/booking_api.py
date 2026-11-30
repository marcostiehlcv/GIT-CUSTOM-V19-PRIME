# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import time
import datetime
from dateutil.relativedelta import relativedelta
import math

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
from odoo.tools.misc import formatLang
import uuid

from datetime import date

class tms_booking_api_wizard(models.TransientModel):
    _name = 'tms.booking.api.wizard'
    _description = 'Booking API Wizard'

    @api.model
    def default_get(self, fields):
        res = super(tms_booking_api_wizard, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                chkin_dt = datetime.datetime.now()
                checkin_date = chkin_dt.replace(hour=15, minute=00, second=00)
                chkout_dt = checkin_date + datetime.timedelta(days=1)
                checkout_date = chkout_dt.replace(hour=13, minute=00, second=00)
            
                res.update({'property_id': property_id.id,'checkin':checkin_date,'checkout':checkout_date})
        return res

    property_id = fields.Many2one(
        "tms.property", "Property"
    )
    checkin = fields.Datetime(string='Checkin')
    checkout = fields.Datetime(string='Checkout')

    def action_search_availability(self):
        for rec in self:
            rec.create_uid.enterprise_availability(rec.checkin,rec.checkout,hotelId=rec.property_id.id)