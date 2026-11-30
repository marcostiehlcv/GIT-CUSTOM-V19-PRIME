# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import copy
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

class TMSReservationPlanningConfig(models.TransientModel):
    _name = 'tms.reservation.planning.config.wizard'
    _description = 'Reservation Planning Config Wizard'

    booking_date = fields.Datetime(string='Checkin/Checkout Date')
    property_id = fields.Many2one('tms.property', 'Property', index=True)

    def action_config_planning(self):
        print("CONFIG PLANNING::::::::::::")
        for rec in self:
            property_has_planning_config = self.env['tms.booking'].sudo().search([('property_id', '=', rec.property_id.id), ('reservation_planning_config', '=', 1)],limit=1)
            if property_has_planning_config:
                print("#1:::::::::::::::::::::::::: ")
                booking = self.env['tms.booking'].sudo().search([('property_id', '=', rec.property_id.id), ('reservation_planning_config', '=', 1)],limit=1)
            else:
                print("#2:::::::::::::::::::::::::: ")
                booking_vals = {
                    'property_id': rec.property_id.id,
                    'booking_date': rec.booking_date,
                    'checkin':rec.booking_date,
                    'checkout':rec.booking_date,
                    'customer_id': rec.property_id.partner_id.id,
                    'reservation_no': 'CONFIG_PLANNING_'+ str(rec.booking_date),
                    'day_use': 1,
                    'reservation_planning_config': 1,
                }
                booking = self.env['tms.booking'].sudo().create(booking_vals)
                booking.sudo().write({'state': 'done', })

            print("BOOKING ID:::::::::::::::::::::::::: ",booking.id)
            rooms = self.env['tms.room'].sudo().search([('property_id', '=', rec.property_id.id)])
            print("LEN ROOMS:::::::::::::::::::::::::: ")
            print(len(rooms))
            
            for room in rooms:
                print("PROPERTY ID:::::::::::::::::::::::::: ",rec.property_id.id)
                room_has_planning_config = self.env['tms.booking.line'].sudo().search([('property_id', '=', rec.property_id.id), ('booking_id', '=', booking.id), ('room_id', '=', room.id)])
                print("LEN ROOM HAS PLANNING CONFIG:::::::::::::::::::::::::: ")
                print(len(room_has_planning_config))
                if not room_has_planning_config:
                    pricelist = self.env['product.pricelist'].sudo().search(
                        [('property_id', '=', rec.property_id.id), ('pricelist_config', '=', True)], limit=1)
                    print("LEN PRICELIST:::::::::::::::::::::::::: ")
                    print(len(pricelist))
                    print(pricelist.id)
                    pricelist_item = self.env['product.pricelist.item'].sudo().search(
                        [('pricelist_id', '=', pricelist.id)], limit=1)

                    print("LEN PRICELIST ITEM:::::::::::::::::::::::::: ")
                    print(len(pricelist_item))

                    booking_line_vals = {
                        'property_id': rec.property_id.id,
                        'booking_id':booking.id,
                        'booking_date': booking.booking_date,
                        'checkin': booking.checkin,
                        'checkout': booking.checkout,
                        'room_id': room.id,
                        'pricelist_id': pricelist.id,
                        'pricelist_item_id': pricelist_item.id,
                        'num_adults': 1,
                        #'max_adults': 1,
                        'day_use': 1,
                        'state': 'checkout',
                        'reservation_planning_config': 1,
                        'guest_folio_id': self.env.user.partner_id.id,
                        'guests_names':self.env.user.partner_id.name,
                    }
                    print("BOOKING LINE VALS:::::::::::::::::::::::::: ")
                    print(len(booking_line_vals))
                    
                    self.env['tms.booking.line'].sudo().create(booking_line_vals)