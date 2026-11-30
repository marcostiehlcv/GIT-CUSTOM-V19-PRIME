# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################

from odoo.tools.float_utils import float_round as round
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _

class SaleOrder(models.Model):
    _inherit = "sale.order"

    booking_id = fields.Many2one('tms.booking', 'Booking')
    reservation_no = fields.Char(string='Reservation No', related='booking_id.reservation_no',store=True)
    booking_line_id = fields.Many2one('tms.booking.line', 'Booking Line')

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    price_extra_bed = fields.Float('Extra Beds Price', required=True,default=0.0)
    booking_line_id = fields.Many2one('tms.booking.line', 'Booking Line')
    customer_id = fields.Many2one('res.partner', 'Customer')
