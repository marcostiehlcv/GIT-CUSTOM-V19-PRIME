# See LICENSE file for full copyright and licensing details.

from datetime import datetime

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from odoo.addons.website.models import ir_http
from odoo.tools.translate import html_translate

class ProductCategory(models.Model):
    _inherit = "product.category"

    num_adults = fields.Integer("Number of adults")
    num_children = fields.Integer("Number of children")
    num_rooms = fields.Integer("Number of rooms")
    isroomtype = fields.Boolean(string='Is room type?', default=False, index=True)
    isservicetype = fields.Boolean(string='Is service type?', default=False, index=True)
    is_standard = fields.Boolean(string='Is Standard?', default=False, index=True)

class ProductTemplate(models.Model):
    _inherit = "product.template"

    property_id = fields.Many2one('tms.property', string='Property',index=True)
    tourist_tax = fields.Boolean(
        'Type tourist tax', default=False,
        help="Specify if the product is a tourist tax.")
    is_room = fields.Boolean('Is Room', default=False)
    extra_bed = fields.Boolean(
        'Extra Bed', default=False,
        help="Specify if the product is an extra bed.")

    @api.model
    def default_get(self, fields):
        res = super(ProductTemplate, self).default_get(fields)
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
        if property_id:
            res.update({'property_id': property_id.id})
        return res

class ProductProduct(models.Model):
    _inherit = "product.product"

    isroom = fields.Boolean("Is Room")
    isroom_available = fields.Boolean('Is Room Available?', default=False)
    iscategid = fields.Boolean("Is Categ")
    isservice = fields.Boolean("Is Service")

    @api.model
    def default_get(self, fields):
        res = super(ProductProduct, self).default_get(fields)
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
        if property_id:
            res.update({'property_id': property_id.id})
        return res

class ProductPricelist(models.Model):
    _inherit = "product.pricelist"

    property_id = fields.Many2one('tms.property', 'Property')
    start_date = fields.Date(string='Start date',required=True)
    end_date = fields.Date(string='End date',required=True)
    publish_online = fields.Boolean(string='Publish Online?',default=True)
    pricelist_description = fields.Text(string='Pricelist Description')
    online_pricelist = fields.Boolean(string='Online Pricelist',default=False)
    day_use = fields.Boolean(string='Day Use',default=False)
    type_code = fields.Char(related="property_id.type_id.code", string='Ebusiness Type Code',store=True)
    has_default_property = fields.Boolean('Has Default Property', help="True, if User creating pricelist has related property.")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company,index=True)
    name_original = fields.Char(string='Name Original', compute='_get_name_original', store=True)

    @api.depends('name')
    def _get_name_original(self):
        name_original=''
        for rec in self:
            rec.name_original = rec.name

    @api.onchange('day_use')
    def onchange_day_use(self):
        if self.day_use:
            self.online_pricelist = False

    @api.onchange('online_pricelist')
    def onchange_online_pricelist(self):
        if self.online_pricelist:
            if self.day_use:
                self.online_pricelist = False

    @api.model
    def default_get(self, fields):
        res = super(ProductPricelist, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id, 'has_default_property': True})
        return res

class ProductPricelistItems(models.Model):
    _inherit = 'product.pricelist.item'
    _description = "Pricelist items"

    applied_on = fields.Selection([
        ('3_global', 'Global'),
        ('2_product_category', ' Product Category'),
        ('1_product', 'Product'),
        ('0_product_variant', 'Product Variant')], "Apply On",
        default='2_product_category', required=True,
        help='Pricelist Item applicable on selected option')
    property_id = fields.Many2one('tms.property', related="pricelist_id.property_id", string='Property', store=True, readonly=True)
    max_adults = fields.Integer(string='Included Occupancy',required=True)
    max_occupancy = fields.Integer(string='Maximum Occupancy',required=True)
    max_children = fields.Integer(string='Number of children',required=False)
    additional_price = fields.Float('Additional Price')
    fixed_price_euros = fields.Float('Price (Euros)')
    additional_price_euros = fields.Float('Additional Price (Euros)')
