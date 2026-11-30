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

class TMSBookingNoShow(models.TransientModel):
    _name = 'tms.booking.no_show.wizard'
    _description = 'Open Booking No Show Wizard'

    @api.model
    def default_get(self, fields):
        context = self.env.context
        res = super(TMSBookingNoShow, self).default_get(fields)
        booking = self.env['tms.booking'].browse(context.get('active_ids'))
        lines = []
        temp = [lines.append(line.id) for line in booking.booking_line if line.state in ('confirmed')]

        res.update(booking_ids=[[6,0, lines]])
        return res

    booking_id = fields.Many2one('tms.booking', string='Booking')
    booking_ids = fields.Many2many('tms.booking.line', 'booking_group_no_show_bookings')

    def action_noshow(self):
        print("LET'S MARK AS NO SHOW::::::::::::")
        for booking in self:
            booking_id = booking.booking_id
            booking_lines = self.env['tms.booking.line']
            noShowIds = []
            if booking.booking_ids:
                for bk in booking.booking_ids:
                    print("BOOKING::::::::::::: ", bk.id)
                    noShowIds.append(bk.id)
                    bk.write({'state': 'no_show'})
            bk_not_selected = booking_lines.sudo().search([('id', 'not in', noShowIds), ('state', '!=', 'no_show'),
                                                           ('booking_id', '=', booking_id.id)])
            for a in booking_id.booking_line:
                print("STATES:::::::::::::", a.state)
            print("NOT SELECTED:::::::::::", len(bk_not_selected))
            if len(bk_not_selected) == 0:
                booking_id.write({'state': 'done'})
