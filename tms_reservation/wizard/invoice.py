# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import time
import datetime
from dateutil.relativedelta import relativedelta
import math

from odoo.tools.float_utils import float_round as round
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
from odoo.tools.misc import formatLang
import uuid

from datetime import date

class TMSBookingInvoice(models.TransientModel):
    _name = 'tms.booking.invoice.wizard'
    _description = 'Open Booking Invoice Wizard'

    booking_id = fields.Many2one('tms.booking', string='Booking')
    folio_line_ids = fields.Many2many('tms.booking.folio.line', 'booking_group_folio_lines')
    partner_id = fields.Many2one('res.partner', string='Customer')
    origin = fields.Selection([('wizard', 'Wizard'),
                              ('booking', 'Booking'),('folio', 'Folio')], 'Origin', default='wizard')
    folio_id = fields.Many2one('tms.booking.folio', string='Folio')

    @api.onchange('booking_id')
    def onchange_booking_id(self):
        for booking in self:
            folio_lines_list = []
            if booking.booking_id.id:
                folio_lines = self.env['tms.booking.folio.line'].search([('booking_id','=',booking.booking_id.id),('status','=','not_invoiced')])
                for line in folio_lines:
                    folio_lines_list.append(line.id)
            if booking.folio_id.id:
                folio_lines = self.env['tms.booking.folio.line'].search([('folio_id','=',booking.folio_id.id),('status','=','not_invoiced')])
                for line in folio_lines:
                    folio_lines_list.append(line.id)
                booking.booking_id = booking.folio_id.booking_id.id
            print("FOLIO LINES LIST:::::::::::::::::::::::::::::::: ",folio_lines_list)
            booking.folio_line_ids = [(6, 0, folio_lines_list)]
            print("Booking Customer::::::::::::::::::::::::::::: ",booking.booking_id.customer_id.id)
            booking.partner_id = booking.booking_id.customer_id.id
            
    def action_invoice(self, grouped=False, final=False):
        for booking in self:
            booking_id=booking.booking_id
            partner_id=booking.partner_id
            inv_obj = self.env['account.move']
            booking_obj = self.env['tms.booking']
            folio_lines,folios = [],[]
            property_id=booking_id.property_id.id
            invoice_lines = []
            if booking.folio_line_ids:
                folio_list = []
                for line in booking.folio_line_ids:
                    folio_list.append(line.folio_id.id)

                    invoice_line = (0, 0, {
                        'quantity': line.product_uom_qty,
                        'price_unit': line.price_unit,
                        'discount': line.discount,
                        'exclude_from_invoice_tab': False,
                        'product_id': line.product_id,
                        'tax_ids': line.tax_id,
                        'product_uom_id': line.product_uom,
                        'folio_line_id': line.id,
                    })
                    invoice_lines.append(invoice_line)
                    line.write({'status':'invoiced'})
                
                folio_list = list(set(folio_list))
                vals = {
                    'partner_id': booking.partner_id.id,
                    'booking_id': booking.booking_id.id,
                    'commercial_partner_id': booking.partner_id.id,
                    'move_type': 'out_invoice',
                    'state': 'draft',
                    'invoice_line_ids': invoice_lines,
                    'folio_ids': [(6, 0, folio_list)],
                }
                print(vals)
                new_invoice = self.env["account.move"].sudo().create(vals)

                action = {
                    'name': _('Invoices'),
                    'type': 'ir.actions.act_window',
                    'res_model': 'account.move',
                    'context': {'create': False},
                }
                action.update({
                    'view_mode': 'form',
                    'view_id': self.env.ref('account.view_move_form').id,
                    'target': 'current',
                    'res_id': new_invoice.id,
                })
                return action
                    