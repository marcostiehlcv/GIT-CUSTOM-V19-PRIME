# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _


class TMSReasonTravel(models.Model):
    _name = 'tms.reason.travel'
    _description = 'Reasons for travel'

    name = fields.Char(string='Name', required=True)

class TMSNoShowReason(models.Model):
    _name = 'tms.noshow.reason'
		
    name = fields.Char(string='Name', required=True,translate=True)
    code = fields.Char(string='Code')
    name_original = fields.Char(string='Name Original', compute='_get_name_original', store=True)

    @api.depends('name')
    def _get_name_original(self):
        name_original=''
        for booking in self:
            booking.name_original = booking.name

class TMSBookingCancellationReason(models.Model):
    _name = 'tms.booking.cancellation.reason'
    _description = "Cancellation Reasons"

    name = fields.Char(string='Name', required=True,translate=True)
    name_original = fields.Char(string='Name Original', compute='_get_name_original', store=True)

    @api.depends('name')
    def _get_name_original(self):
        name_original=''
        for booking in self:
            booking.name_original = booking.name

class TMSBookingChannelType(models.Model):
    _name = "tms.booking.channel.type"
    _description = "Booking Channel Type"

    name = fields.Char(string='Name', required=True,translate=True)
    code = fields.Char(string='Code')
    name_original = fields.Char(string='Name Original', compute='_get_name_original', store=True)

    @api.depends('name')
    def _get_name_original(self):
        name_original=''
        for booking in self:
            booking.name_original = booking.name


class TMSBookingChannel(models.Model):
    _name = "tms.booking.channel"
    _description = "Booking Channel"

    name = fields.Char(string='Name', required=True,translate=True)
    code = fields.Char(string='Code')
    type_id = fields.Many2one('tms.booking.channel.type','Type', required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    name_original = fields.Char(string='Name Original', compute='_get_name_original', store=True)

    @api.depends('name')
    def _get_name_original(self):
        name_original=''
        for booking in self:
            booking.name_original = booking.name
