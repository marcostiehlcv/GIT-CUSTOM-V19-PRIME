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

from datetime import date

class TMSBookingCheckin(models.TransientModel):
    _name = 'tms.booking.checkin.wizard'
    _description = 'Open Booking Checkin Wizard'

    @api.model
    def default_get(self, fields):
        context = self.env.context
        res = super(TMSBookingCheckin, self).default_get(fields)
        booking = self.env['tms.booking'].browse(context.get('active_ids'))
        lines = []
        temp = [lines.append(line.id) for line in booking.booking_line if line.state in ('confirmed') and line.checkin_valid]

        res.update(booking_ids=[[6,0, lines]])
        return res

    booking_id = fields.Many2one('tms.booking', string='Booking')
    booking_ids = fields.Many2many('tms.booking.line', 'booking_group_bookings')

    def action_checkin(self):
        for booking in self:
            booking_id=booking.booking_id
            booking_folio_obj = self.env['tms.booking.folio']
            sale_order_obj = self.env['sale.order']
            sale_order_line_obj = self.env["sale.order.line"]
            if booking.booking_ids:
                for bk in booking.booking_ids:
                    print("BOOKING::::::::::::: ",bk.id)
                    folio_lines = []
                    checkin_date = bk.checkin.strftime('%Y-%m-%d %H:%M:%S')
                    checkout_date = bk.checkout.strftime('%Y-%m-%d %H:%M:%S')
                    if not booking_id.checkin < booking_id.checkout:
                        raise ValidationError(_('Checkout date should be greater than the Checkin date'))
                    
                    bk.write({'state': 'hosted'})
