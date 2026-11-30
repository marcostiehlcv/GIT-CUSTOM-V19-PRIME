# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################
import time

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
import time
import datetime
		
class TMSStopSales(models.Model):
    _name = 'tms.stop.sales'
    _order = 'start_date DESC'

    property_id = fields.Many2one('tms.property', string='Property', required=True)
    start_date = fields.Datetime('Start Date')
    end_date = fields.Datetime('End Date')
    #room_type_id = fields.Many2one('product.category', 'Room Type')
    room_id = fields.Many2one('tms.room', 'Room')

    @api.model
    def default_get(self, fields):
        res = super(TMSStopSales, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id})
        return res

    @api.constrains('start_date', 'end_date')
    def start_end_dates(self):
        """
        End date should be greater than the start date.
        """
        if self.start_date and self.end_date:
            start_date = self.start_date.date()
            end_date = self.end_date.date()
            if self.end_date < self.start_date:
                raise ValidationError(_('End date should be equal or greater than Start date.'))

    @api.onchange('start_date')
    def onchange_start_date(self):
        if not (self.start_date):
            return {'value': {}}
        else:
            start_dt = self.start_date
            start_date = start_dt.replace(hour=15, minute=00, second=00)
            self.start_date=start_date
            if self.end_date:
                end_dt = self.end_date
                end_date = end_dt.replace(hour=13, minute=00, second=00)
                if end_date <= start_date:
                    end_date = start_date + datetime.timedelta(days=1)
                self.end_date=end_date


    @api.onchange('end_date')
    def onchange_end_date(self):
        if not (self.end_date):
            return {'value': {}}
        else:
            if self.start_date:
                start_dt = self.start_date
                start_date = start_dt.replace(hour=15, minute=00, second=00)
                end_dt = self.end_date
                end_date = end_dt.replace(hour=13, minute=00, second=00)
                if start_dt >= end_date:
                    end_dt = start_dt + datetime.timedelta(days=1)
                    end_date = end_dt.replace(hour=13, minute=00, second=00)
                end_date_compare = end_dt.replace(hour=15, minute=00, second=00)
                end_date_dur = end_dt.replace(hour=15, minute=00, second=00)
                if start_date >= end_date_compare:
                    start_date = end_date_dur - datetime.timedelta(days=1)
                self.start_date=start_date
            else:
                end_dt = self.end_date
                end_date = end_dt.replace(hour=13, minute=00, second=00)
            self.end_date=end_date

    @api.model_create_multi
    def create(self, vals_list):
        new_stop_sales = super().create(vals_list)
        
        # Preparar dados em batch
        property_ids = [int(v['property_id']) for v in vals_list]
        room_ids = [int(v['room_id']) for v in vals_list]
        
        # Buscar todos os properties e rooms de uma vez
        properties = self.env['tms.property'].sudo().browse(property_ids)
        rooms = self.env['tms.room'].sudo().browse(room_ids)
        
        # Mapear para acesso rápido
        property_map = {p.id: p for p in properties}
        room_map = {r.id: r for r in rooms}
        
        booking_vals_list = []
        booking_line_vals_list = []
        
        for vals, new_stop_sale in zip(vals_list, new_stop_sales):
            property_id = property_map[int(vals['property_id'])]
            room = room_map[int(vals['room_id'])]
            
            reservation_no = f"STOP_SALE_{vals['start_date']}_{new_stop_sale.id}"
            
            booking_vals_list.append({
                'property_id': int(vals['property_id']),
                'booking_date': vals['start_date'],
                'checkin': vals['start_date'],
                'checkout': vals['end_date'],
                'customer_id': property_id.partner_id.id,
                'reservation_no': reservation_no,
                'stop_sale': 1,
                'day_use': 0,
                'state': 'stop_sale',
                'stop_sale_id': new_stop_sale.id,
            })
        
        # Criar todos os bookings de uma vez
        bookings = self.env['tms.booking'].sudo().create(booking_vals_list)
        
        # Preparar booking lines
        for vals, new_stop_sale, booking in zip(vals_list, new_stop_sales, bookings):
            property_id = property_map[int(vals['property_id'])]
            room = room_map[int(vals['room_id'])]
            
            pricelist = self.env['product.pricelist'].sudo().search(
                [('property_id', '=', property_id.id), ('pricelist_config', '=', 1)], 
                limit=1
            )
            
            pricelist_item = self.env['product.pricelist.item'].sudo().search(
                [('pricelist_id', '=', pricelist.id), ('categ_id', '=', room.room_type_id.id)], 
                limit=1
            )
            
            booking_line_vals_list.append({
                'property_id': property_id.id,
                'booking_id': booking.id,
                'booking_date': vals['start_date'],
                'checkin': vals['start_date'],
                'checkout': vals['end_date'],
                'room_id': int(vals['room_id']),
                'pricelist_id': pricelist.id,
                'pricelist_item_id': pricelist_item.id,
                'num_adults': 1,
                'state': 'stop_sale',
                'stop_sale': 1,
                'day_use': 0,
            })
        
        # Criar todas as booking lines de uma vez
        self.env['tms.booking.line'].sudo().create(booking_line_vals_list)
        
        return new_stop_sales

    def write(self, vals):
        # Update booking line (stop date) start date
        booking = self.env['tms.booking'].sudo().search([('stop_sale_id', '=', self.id)], limit=1)
        booking_line = self.env['tms.booking.line'].sudo().search([('booking_id', '=', booking.id)], limit=1)

        if 'start_date' in vals:
            start_date = datetime.datetime.strptime(vals['start_date'], '%Y-%m-%d %H:%M:%S')
            checkin = start_date.replace(hour=15, minute=00, second=00)
            booking_line.sudo().write({'checkin': checkin,})
        if 'end_date' in vals:
            end_date = datetime.datetime.strptime(vals['end_date'], '%Y-%m-%d %H:%M:%S')
            checkout = end_date.replace(hour=13, minute=00, second=00)
            booking_line.sudo().write({'checkout': checkout, })
        return super(TMSStopSales, self).write(vals)


    def unlink(self):
        """
        Overrides orm unlink method.
        @param self: The object pointer
        @return: True/False.
        """
        for rec in self:
            booking = self.env['tms.booking'].sudo().search([('stop_sale_id', '=', rec.id)],limit=1)
            booking_line = self.env['tms.booking.line'].sudo().search([('booking_id', '=', booking.id)], limit=1)
            booking_line.sudo().unlink()
            booking.sudo().unlink()
        return super(TMSStopSales, self).unlink()