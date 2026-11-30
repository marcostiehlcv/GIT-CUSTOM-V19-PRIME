# See LICENSE file for full copyright and licensing details.

from datetime import datetime

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.addons.website.models import ir_http
from odoo.tools.translate import html_translate

import logging

_logger = logging.getLogger(__name__)

class ProductPricelist(models.Model):
    _inherit = "product.pricelist"

    @api.model
    def search(self, args, offset=0, limit=None, order=None, count=False):
        """ This function filters Pricelists on TMS Booking Lines based on Property, Checkin & Checkout
        """
        context = self.env.context

        if context and 'filter_property_id' in context and 'filter_checkin' in context and 'filter_checkout' in context and 'filter_day_use' in context:
            pricelists = []
            company_id = self.env.company.id
            if context['filter_property_id']:
                property_id = context['filter_property_id']
                checkin_date=context['filter_checkin']
                checkout_date=context['filter_checkout']
                query = """select id from product_pricelist where (start_date,end_date) overlaps ( '%s','%s' ) and property_id=%s and company_id=%s and pricelist_config is not true"""%(checkin_date, checkout_date, property_id,company_id)
                if context['filter_day_use']:
                    query += " and day_use is true"
                else:
                    query += " and (day_use is null or day_use is false)"
                self.env.cr.execute(query)
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        pricelists.append(res[0])
                    
            args += ([('id','in', pricelists)])

        if count:
            return super(ProductPricelist, self).search_count(args)
        else:
            return super(ProductPricelist, self).search(args, offset=offset, limit=limit, order=order)

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        _logger.info("PRICELIST NAME SEARCH::::::::::::::::::::::::::::::::::::::::: ")
        """ This function filters Pricelist Items on TMS Booking Lines based on Property, Checkin & Checkout and room category
        """
        context = self.env.context

        if context and 'filter_property_id' in context and 'filter_checkin' in context and 'filter_checkout' in context and 'filter_day_use' in context:
            pricelists = []
            company_id = self.env.company.id
            if context['filter_property_id']:
                property_id = context['filter_property_id']
                checkin_date=context['filter_checkin']
                checkout_date=context['filter_checkout']
                query = """select id from product_pricelist where (start_date,end_date) overlaps ( '%s','%s' ) and property_id=%s and company_id=%s and pricelist_config is not true"""%(checkin_date, checkout_date, property_id,company_id)
                if context['filter_day_use']:
                    query += " and day_use is true"
                else:
                    query += " and (day_use is null or day_use is false)"
                self.env.cr.execute(query)
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        pricelists.append(res[0])
                    
            args += ([('id','in', pricelists)])

        _logger.info("ARGS::::::::::::::::::::::::::::::::::::::::: - %s ",args)
        return super(ProductPricelist, self).name_search(name, args, operator=operator, limit=limit)

    pricelist_config = fields.Boolean(string='Pricelist Config', default=False)

class ProductPricelistItems(models.Model):
    _inherit = 'product.pricelist.item'
    _description = "Pricelist items"

    booking_condition_id = fields.Many2one('tms.booking.condition', 'Booking Condition')
    pricelist_config = fields.Boolean(string='Pricelist Config', default=False)

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):
        print("PRICELIST ITEM NAME SEARCH:::::::::::::::::::::::::::::::::::::::::")
        """ This function filters Pricelist Items on TMS Booking Lines based on Property, Checkin & Checkout and room category
        """
        context = self.env.context
        print("CONTEXT::::::::::::::::::::::::::::::::::::::::: ",context)
        if context and 'filter_property_id' in context and 'filter_checkin' in context and 'filter_checkout' in context and 'filter_room_id' in context and 'filter_pricelist_id' in context:
            room_pricelists, pricelists = [], []
            if context['filter_room_id'] and context['filter_pricelist_id']:
                room_id = context['filter_room_id']
                pricelist_id = context['filter_pricelist_id']
                room = self.env['tms.room'].search([('id','=',room_id)])
                if room:
                    print("IF ROOM:::::::::::::::::::::: ",room[0].room_type_id.id)
                    room_categ = room[0].room_type_id.id
                    r_pricelists = self.env['product.pricelist.item'].search([('categ_id','=',room_categ),('pricelist_id','=',pricelist_id)])
                    for pl in r_pricelists:
                        room_pricelists.append(pl.id)

                    if r_pricelists:
                        args = [('id','in', room_pricelists)]
                    else:
                        args = [('id', 'in', [])]
                else:
                    args = [('id', 'in', [])]

        _logger.info("ARGS::::::::::::::::::::::::::::::::::::::::: - %s ",args)
        return super(ProductPricelistItems, self).name_search(name, args, operator=operator, limit=limit)

    def name_get(self):
        result = []
        for pritem in self:
            name = ' - '.join(filter(bool, [pritem.categ_id.name, pritem.booking_condition_id.name, str(pritem.fixed_price)]))
            result.append((pritem.id, name))
        return result
