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

class TMSBookingCancel(models.TransientModel):
    _name = 'tms.booking.cancel.wizard'
    _description = 'Open Booking Cancel Wizard'

    @api.model
    def default_get(self, fields):
        context = self.env.context
        res = super(TMSBookingCancel, self).default_get(fields)
        booking = self.env['tms.booking'].browse(context.get('active_ids'))
        lines = []
        temp = [lines.append(line.id) for line in booking.booking_line if line.state in ('request', 'confirmed', 'pending')]

        res.update(booking_ids=[[6,0, lines]])
        return res

    booking_id = fields.Many2one('tms.booking', string='Booking')
    booking_ids = fields.Many2many('tms.booking.line', 'booking_group_cancel_bookings')
    num_bookings = fields.Integer(string='Num Bookings')
    cancellation_reason_id = fields.Many2one('tms.booking.cancellation.reason', 'Reason for cancellation')
    history_booking = fields.Boolean(related="booking_id.history_booking", string='History?')

    def action_cancel(self):
        for booking in self:
            booking_id=booking.booking_id
            booking_lines = self.env['tms.booking.line']
            cancel_ids =[]
            if booking.booking_ids:
                for bk in booking.booking_ids:
                    print("BOOKING::::::::::::: ",bk.id)
                    cancel_ids.append(bk.id)
                    bk.write({'state': 'cancelled'})
                    if booking.cancellation_reason_id:
                        bk.write({'cancellation_reason_id':booking.cancellation_reason_id.id})
            bk_not_selected = booking_lines.sudo().search([('id', 'not in', cancel_ids), ('state', '!=', 'cancelled'), ('booking_id', '=', booking_id.id)])

            if len(bk_not_selected) == 0:
                booking_id.write({'state': 'cancelled'})
                if booking.cancellation_reason_id:
                    booking_id.write({'cancellation_reason_id':booking.cancellation_reason_id.id})
