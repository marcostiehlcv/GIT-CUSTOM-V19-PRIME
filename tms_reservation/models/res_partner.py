# -*- coding: utf-8 -*-
import time

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _

from datetime import datetime, date
import logging
_logger = logging.getLogger(__name__)

class ResPartner(models.Model):
    _inherit = ['res.partner']

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        _logger.info("SEARCH NAME SEARCH:::::::::::::::::::::::::::::::::::::::::")
        """ This function filters Pricelist Items on TMS Booking Lines based on Property, Checkin & Checkout and room category
        """
        context = self.env.context or {}
        _logger.info("CONTEXT::::::::::::::::::::::::::::::::::::::::: %s" % (context))
        guests_list = []
        if context and 'filter_booking_guests' in context and 'guest_ids' in context and 'customer_id' in context:
            if context['filter_booking_guests']:
                guests_ids = context['guest_ids']
                _logger.info("GUESTS IDS::::::::::::::::::::::::::::::::::::::::: %s" % (guests_ids))
                for guest in guests_ids:
                    _logger.info("GUEST ID::::::::::::::::::::::::::::::::::::::::: %s" % (guest))
                    guests_list.append(guest)
                guests_list.append(context['customer_id'])
            args = [('id', 'in', guests_list)]

        _logger.info("ARGS::::::::::::::::::::::::::::::::::::::::: %s" % (args))
        return super(ResPartner, self).name_search(name, args, operator=operator, limit=limit)
