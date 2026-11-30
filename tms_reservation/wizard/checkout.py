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

class TMSBookingCheckout(models.TransientModel):
    _name = 'tms.booking.checkout.wizard'
    _description = 'Open Booking Checkout Wizard'

    @api.model
    def default_get(self, fields):
        context = self.env.context
        res = super(TMSBookingCheckout, self).default_get(fields)
        booking = self.env['tms.booking'].browse(context.get('active_ids'))
        lines = []
        
        if booking.history_booking:
            temp = [lines.append(line.id) for line in booking.booking_line if line.state not in ('checkout')]
        else:
            temp = [lines.append(line.id) for line in booking.booking_line if line.state in ('hosted')]

        res.update(booking_ids=[[6,0, lines]])
        return res

    booking_id = fields.Many2one('tms.booking', string='Booking')
    booking_ids = fields.Many2many('tms.booking.line', 'booking_group_checkout_bookings')
    num_bookings = fields.Integer(string='Num Bookings')

    def action_checkout(self):
        print("LET'S CHECKOUT::::::::::::")
        for booking in self:
            booking_id=booking.booking_id
            booking_lines = self.env['tms.booking.line']
            checkout_ids =[]
            if booking.booking_ids:
                for bk in booking.booking_ids:
                    print("BOOKING::::::::::::: ",bk.id)
                    checkout_ids.append(bk.id)
                    bk.write({'state': 'checkout'})
            bk_not_selected = booking_lines.sudo().search([('id', 'not in', checkout_ids), ('state', '!=', 'checkout'), ('booking_id', '=', booking_id.id)])
            for a in booking_id.booking_line:
                print("STATES:::::::::::::", a.state)
            print("NOT SELECTED:::::::::::", len(bk_not_selected))
            if len(bk_not_selected) == 0:
                booking_id.write({'state': 'done'})
