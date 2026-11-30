# -*- coding: utf-8 -*-

from odoo.tools.float_utils import float_round as round
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo.tools.misc import formatLang, get_lang
from odoo import api, fields, models, _
import time
import datetime

class TMSBookingFolio(models.Model):
    _name = 'tms.booking.folio'
    _description = 'Booking Folios'
    _inherits = {'sale.order': 'order_id'}
    _rec_name = "order_id"

    name = fields.Char('Folio Number', readonly=True, index=True,default='New')
    order_id = fields.Many2one(
        "sale.order", "Order", delegate=True, required=True, ondelete="cascade"
    )
    folio_lines = fields.One2many('tms.booking.folio.line', 'folio_id',
                                 readonly=True,
                                 help="Booking folio lines.")
    property_id = fields.Many2one('tms.property', 'Property',required=True,index=True)
    booking_id = fields.Many2one('tms.booking',string='Booking',index=True)
    booking_line_id = fields.Many2one('tms.booking.line',string='Booking Line',index=True)
    invoice_count = fields.Integer("Number of Invoices", compute='_compute_invoice_count')
    room_id = fields.Many2one('tms.room',related='booking_line_id.room_id',string='Room', index=True, store=True)

    @api.model
    def default_get(self, fields):
        res = super(TMSBookingFolio, self).default_get(fields)
        context = self.env.context
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id})
        if 'default_booking_line_id' in context:
            booking_line = self.env['tms.booking.line'].browse(context['default_booking_line_id'])
            res.update({'booking_id': booking_line.booking_id.id})

        return res

    def _compute_invoice_count(self):
        for folio in self:
            folio_id = False
            try:
                folio_id = folio.id
            except Exception:
                pass

            if folio_id:
                self.env.cr.execute("""select count(*) from tms_invoice_folio_rel where folio_id=%s"""%(folio.id))
                res = self.env.cr.fetchone()
                print("NUM INVOICES:::::::::::::::::::::::::::: ",res[0])
                folio.invoice_count = res[0]
            else:
                folio.invoice_count = 0

    def _action_confirm(self):
        """ Implementation of additionnal mecanism of Sales Order confirmation.
            This method should be extended when the confirmation should generated
            other documents. In this method, the SO are in 'sale' state (not yet 'done').
        """
        # create an analytic account if at least an expense product
        for folio in self:
            if any(expense_policy not in [False, 'no'] for expense_policy in folio.order_id.order_line.mapped('product_id.expense_policy')):
                if not folio.order_id.analytic_account_id:
                    folio.order_id._create_analytic_account()

        return True

    def _prepare_confirmation_values(self):
        return {
            'state': 'sale',
            'date_order': fields.Datetime.now()
        }

    def action_confirm(self):
        if self.order_id._get_forbidden_state_confirm() & set(self.mapped('state')):
            raise UserError(_(
                'It is not allowed to confirm an order in the following states: %s'
            ) % (', '.join(self.order_id._get_forbidden_state_confirm())))

        for folio in self.filtered(lambda folio: folio.order_id.partner_id not in folio.order_id.message_partner_ids):
            folio.order_id.message_subscribe([folio.order_id.partner_id.id])
        self.write(self.order_id._prepare_confirmation_values())
        self._action_confirm()
        if self.env.user.has_group('sale.group_auto_done_setting'):
            self.order_id.action_done()
        return True

    @api.depends('folio_lines.price_subtotal')
    def _amount_all(self):
        print("AMOUNT ALL::::::::::::::::::::::::::::::::::::::::::::::::")
        """
        Compute the total amounts of the Folio.
        """
        for folio in self:
            amount_untaxed = amount_tax = 0.0
            for line in folio.folio_lines:
                amount_untaxed += line.price_subtotal
                amount_tax += line.price_tax
            folio.update({
                'amount_untaxed': amount_untaxed,
                'amount_tax': amount_tax,
                'amount_total': amount_untaxed + amount_tax,
            })

    @api.onchange('folio_lines')
    def onchange_folio_lines(self):
        print("ONCHANGE FOLIO LINES::::::::::::::::::::::::::::::::::::::::::::::::")
        """
        Compute the total amounts of the Folio.
        """
        for folio in self:
            amount_untaxed = amount_tax = 0.0
            for line in folio.folio_lines:
                amount_untaxed += line.price_subtotal
                amount_tax += line.price_tax
            folio.update({
                'amount_untaxed': amount_untaxed,
                'amount_tax': amount_tax,
                'amount_total': amount_untaxed + amount_tax,
            })

    @api.model_create_multi
    def create(self, vals_list):
        """
        Overrides orm create method.
        @param self: The object pointer
        @param vals: dictionary of fields value.
        @return: new record set for hotel folio.
        """
        for vals in vals_list:
            if not vals:
                vals = {}
            #get sequence:
            property_id = vals.get('property_id', False)
            name_sequence = self.create_uid.tms_get_next_sequence('F', self._name, 'name', property_id)
            #print("NAME SEQUENCE:::::::::::::::::::::::::::::::: ",name_sequence)
            vals['name'] = name_sequence

        res = super(TMSBookingFolio, self).create(vals_list)
        
        return res

    def write(self, vals):
        print("WRITE FOLIO: ", vals)

        return super(TMSBookingFolio, self).write(vals)

    def unlink(self):
        """
        Overrides orm unlink method.
        @param self: The object pointer
        @return: True/False.
        """
        for rec in self:
            folio_room_lines = self.env["tms.folio.room.line"].search(
                [
                    ("folio_id", "=", rec.id),
                ]
            )
            folio_room_lines.unlink()
            rec.order_id.unlink()
        return super(TMSBookingFolio, self).unlink()

    def float_to_integer(self,number):
        x = number % 1
        if x == 0:
            rec_number = int(number)
        else:
            rec_number = number
        return rec_number

    def action_invoice(self):
        print("ACTION INVOICE:::::::::::::::::::::::")
        for folio in self:
            if folio.folio_lines:
                ctx = dict(
                    default_folio_id=folio.id,
                    default_origin='folio',
                )
                return {
                'name': _('Folio lines'),
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'tms.booking.invoice.wizard',
                'view_id': False,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'context': ctx,
                }

        return True

class TMSBookingFolioLine(models.Model):
    _name = 'tms.booking.folio.line'
    _description = 'Booking folio lines'
    _inherits = {'sale.order.line': 'order_line_id'}

    order_line_id = fields.Many2one('sale.order.line', string='Order Line',
                                    required=True, delegate=True,
                                    ondelete='cascade')
    folio_id = fields.Many2one('tms.booking.folio', string='Folio',ondelete='cascade',index=True)
    booking_line_id = fields.Many2one('tms.booking.line',string='Booking Line',index=True)
    room_id = fields.Many2one('tms.room', string='Room',ondelete='cascade',index=True)
    is_reserved = fields.Boolean('Is Reserved',help='True when folio line created from Booking')
    is_room = fields.Boolean('Is Room')
    is_tourist_tax = fields.Boolean('Is Tourist Tax')
    status = fields.Selection([('not_invoiced', 'Not Invoiced'),('invoiced', 'Invoiced')], 'Status', default='not_invoiced')
    booking_id = fields.Many2one('tms.booking', string='Booking', index=True)

    @api.onchange('product_id')
    def folio_product_id(self):
        print("MY CHANGE PRODUCT ID:::::::::::::::::::::::::::::::")
        if not self.product_id:
            return
        valid_values = self.product_id.product_tmpl_id.valid_product_template_attribute_line_ids.product_template_value_ids
        # remove the is_custom values that don't belong to this template
        for pacv in self.product_custom_attribute_value_ids:
            if pacv.custom_product_template_attribute_value_id not in valid_values:
                self.product_custom_attribute_value_ids -= pacv

        # remove the no_variant attributes that don't belong to this template
        for ptav in self.product_no_variant_attribute_value_ids:
            if ptav._origin not in valid_values:
                self.product_no_variant_attribute_value_ids -= ptav

        vals = {}
        if not self.product_uom or (self.product_id.uom_id.id != self.product_uom.id):
            vals['product_uom'] = self.product_id.uom_id
            vals['product_uom_qty'] = self.product_uom_qty or 1.0

        product = self.product_id.with_context(
            lang=get_lang(self.env, self.folio_id.order_id.partner_id.lang).code,
            partner=self.folio_id.order_id.partner_id,
            quantity=vals.get('product_uom_qty') or self.product_uom_qty,
            date=self.folio_id.order_id.date_order,
            pricelist=self.folio_id.order_id.pricelist_id.id,
            uom=self.product_uom.id
        )

        vals.update(name=self.get_sale_order_line_multiline_description_sale(product))

        self._compute_tax_id()

        if self.folio_id.order_id.pricelist_id and self.folio_id.order_id.partner_id:
            #print("PRINT NO IF:::::::::::::::::::::::::::::::::::::")
            vals['price_unit'] = self.env['account.tax']._fix_tax_included_price_company(self._get_display_price(product), product.taxes_id, self.tax_id, self.company_id)
        #print("VALS:::::::::::::::::::::::::::::::::::::::: ",vals)
        self.update(vals)

        title = False
        message = False
        result = {}
        warning = {}
        if product.sale_line_warn != 'no-message':
            title = _("Warning for %s", product.name)
            message = product.sale_line_warn_msg
            warning['title'] = title
            warning['message'] = message
            result = {'warning': warning}
            if product.sale_line_warn == 'block':
                self.product_id = False

        return result

    @api.onchange('product_uom', 'product_uom_qty')
    def product_uom_change(self):
        print("MY CHANGE UOM:::::::::::::::::::::::::::::::")
        if not self.product_uom or not self.product_id:
            self.price_unit = 0.0
            return
        if self.order_id.pricelist_id and self.order_id.partner_id:
            product = self.product_id.with_context(
                lang=self.order_id.partner_id.lang,
                partner=self.order_id.partner_id,
                quantity=self.product_uom_qty,
                date=self.order_id.date_order,
                pricelist=self.order_id.pricelist_id.id,
                uom=self.product_uom.id,
                fiscal_position=self.env.context.get('fiscal_position')
            )
            self.price_unit = self.env['account.tax']._fix_tax_included_price_company(self._get_display_price(product), product.taxes_id, self.tax_id, self.company_id)

    @api.onchange('product_id', 'price_unit', 'product_uom', 'product_uom_qty', 'tax_id')
    def _onchange_discount(self):
        print("MY CHANGE DISCOUNT ID:::::::::::::::::::::::::::::::")
        if not (self.product_id and self.product_uom and
                self.folio_id.order_id.partner_id and self.folio_id.order_id.pricelist_id and
                self.folio_id.order_id.pricelist_id.discount_policy == 'without_discount' and
                self.env.user.has_group('product.group_discount_per_so_line')):
            print("WITHOUT DISCOUNT::::::::::::::::::::::::::::::")
            return

        self.discount = 0.0
        product = self.product_id.with_context(
            lang=self.folio_id.order_id.partner_id.lang,
            partner=self.folio_id.order_id.partner_id,
            quantity=self.product_uom_qty,
            date=self.folio_id.order_id.date_order,
            pricelist=self.folio_id.order_id.pricelist_id.id,
            uom=self.product_uom.id,
            fiscal_position=self.env.context.get('fiscal_position')
        )

        product_context = dict(self.env.context, partner_id=self.folio_id.order_id.partner_id.id, date=self.folio_id.order_id.date_order, uom=self.product_uom.id)

        price, rule_id = self.folio_id.order_id.pricelist_id.with_context(product_context).get_product_price_rule(self.product_id, self.product_uom_qty or 1.0, self.folio_id.order_id.partner_id)
        new_list_price, currency = self.with_context(product_context)._get_real_price_currency(product, rule_id, self.product_uom_qty, self.product_uom, self.folio_id.order_id.pricelist_id.id)

        if new_list_price != 0:
            if self.folio_id.order_id.pricelist_id.currency_id != currency:
                # we need new_list_price in the same currency as price, which is in the SO's pricelist's currency
                new_list_price = currency._convert(
                    new_list_price, self.folio_id.order_id.pricelist_id.currency_id,
                    self.folio_id.order_id.company_id or self.env.company, self.folio_id.order_id.date_order or fields.Date.today())
            discount = (new_list_price - price) / new_list_price * 100
            if (discount > 0 and new_list_price > 0) or (discount < 0 and new_list_price < 0):
                self.discount = discount

    @api.onchange('product_uom_qty', 'discount', 'price_unit', 'tax_id')
    def change_amount(self):
        print("COMPUTE AMOUNT:::::::::::::::::::::::::::::::::::::::::::::")
        """
        Compute the amounts of the SO line.
        """
        price = self.price_unit * (1 - (self.discount or 0.0) / 100.0)
        taxes = self.tax_id.compute_all(price, self.folio_id.order_id.currency_id, self.product_uom_qty, product=self.product_id, partner=self.folio_id.order_id.partner_shipping_id)
        print("TAXES::::::::::::::::::::::::::::::::::::::::::::::::::::")
        print(taxes)
        self.update({
            'price_tax': sum(t.get('amount', 0.0) for t in taxes.get('taxes', [])),
            'price_total': taxes['total_included'],
            'price_subtotal': taxes['total_excluded'],
        })
        if self.env.context.get('import_file', False) and not self.env.user.user_has_groups('account.group_account_manager'):
            line.tax_id.invalidate_cache(['invoice_repartition_line_ids'], [self.tax_id.id])

    def get_sale_order_line_multiline_description_sale(self, product):
        """ Compute a default multiline description for this sales order line.

        In most cases the product description is enough but sometimes we need to append information that only
        exists on the sale order line itself.
        e.g:
        - custom attributes and attributes that don't create variants, both introduced by the "product configurator"
        - in event_sale we need to know specifically the sales order line as well as the product to generate the name:
          the product is not sufficient because we also need to know the event_id and the event_ticket_id (both which belong to the sale order line).
        """
        return product.get_product_multiline_description_sale()

    def _compute_tax_id(self):
        for line in self:
            line = line.with_company(line.company_id)
            fpos = line.folio_id.order_id.fiscal_position_id or line.folio_id.order_id.fiscal_position_id.get_fiscal_position(line.order_partner_id.id)
            # If company_id is set, always filter taxes by the company
            taxes = line.product_id.taxes_id.filtered(lambda t: t.company_id == line.env.company)
            line.tax_id = fpos.map_tax(taxes, line.product_id, line.folio_id.order_id.partner_shipping_id)

    def _get_display_price(self, product):
        # TO DO: move me in master/saas-16 on sale.order
        # awa: don't know if it's still the case since we need the "product_no_variant_attribute_value_ids" field now
        # to be able to compute the full price

        # it is possible that a no_variant attribute is still in a variant if
        # the type of the attribute has been changed after creation.
        no_variant_attributes_price_extra = [
            ptav.price_extra for ptav in self.product_no_variant_attribute_value_ids.filtered(
                lambda ptav:
                    ptav.price_extra and
                    ptav not in product.product_template_attribute_value_ids
            )
        ]
        if no_variant_attributes_price_extra:
            product = product.with_context(
                no_variant_attributes_price_extra=tuple(no_variant_attributes_price_extra)
            )

        if self.folio_id.order_id.pricelist_id.discount_policy == 'with_discount':
            return product.with_context(pricelist=self.folio_id.order_id.pricelist_id.id).price
        product_context = dict(self.env.context, partner_id=self.folio_id.order_id.partner_id.id, date=self.folio_id.order_id.date_order, uom=self.product_uom.id)

        final_price, rule_id = self.folio_id.order_id.pricelist_id.with_context(product_context).get_product_price_rule(product or self.product_id, self.product_uom_qty or 1.0, self.order_id.partner_id)
        base_price, currency = self.with_context(product_context)._get_real_price_currency(product, rule_id, self.product_uom_qty, self.product_uom, self.folio_id.order_id.pricelist_id.id)
        if currency != self.folio_id.order_id.pricelist_id.currency_id:
            base_price = currency._convert(
                base_price, self.order_id.pricelist_id.currency_id,
                self.folio_id.order_id.company_id or self.env.company, self.folio_id.order_id.date_order or fields.Date.today())
        # negative discounts (= surcharge) are included in the display price
        return max(base_price, final_price)

    @api.model_create_multi
    def create(self, vals_list):
        """
        Overrides orm create method.
        @param self: The object pointer
        @param vals: dictionary of fields value.
        @return: new record set for hotel folio line.
        """
        print("CREATE FOLIO LINE::::::::::::::::::::::::::::")
        print(vals_list)
        context = self.env.context
        print(context)
        
        for vals in vals_list:
            if "folio_id" in vals:
                folio = self.env["tms.booking.folio"].browse(vals["folio_id"])
                vals.update({"order_id": folio.order_id.id,"booking_id":folio.booking_id.id,"booking_line_id":folio.booking_line_id.id,"room_id":folio.room_id.id})
            if "default_booking_id" in context:
                vals['booking_id'] = context['default_booking_id']
            print(vals)
        
        #raise UserError(_("Test!!!!"))
        return super(TMSBookingFolioLine, self).create(vals_list)

    def write(self, vals):
        print("WRITE FOLIO LINE: ", vals)

        return super(TMSBookingFolioLine, self).write(vals)

    def unlink(self):
        """
        Overrides orm unlink method.
        @param self: The object pointer
        @return: True/False.
        """
        for line in self:                
            if line.room_id:
                folio_room_lines = self.env["tms.folio.room.line"].search(
                    [
                        ("folio_id", "=", line.folio_id.id),
                        ("room_id", "=", line.room_id.id),
                    ]
                )
                folio_room_lines.unlink()
            line.order_line_id.unlink()
        return super(TMSBookingFolioLine, self).unlink()

    def float_to_integer(self,number):
        x = number % 1
        if x == 0:
            rec_number = int(number)
        else:
            rec_number = number
        return rec_number

class TMSFolioRoomLine(models.Model):
    _name = 'tms.folio.room.line'
    _description = 'Hotel Room Booking'
    _rec_name = 'room_id'

    room_id = fields.Many2one('tms.room', string='Room id',index=True)
    check_in = fields.Datetime('Check In Date', required=True)
    check_out = fields.Datetime('Check Out Date', required=True)
    folio_id = fields.Many2one('tms.booking.folio', string='Folio Number')
    status = fields.Selection(string='State', related='folio_id.state')
