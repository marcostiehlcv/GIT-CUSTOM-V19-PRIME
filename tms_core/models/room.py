# -*- coding: utf-8 -*-
###############################################################################

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)

class TMSRoom(models.Model):
    _name = 'tms.room'
    _description = "Room"
    _inherits = {'product.product': 'product_id'}

    @api.model
    def default_get(self, fields):
        res = super(TMSRoom, self).default_get(fields)
        print("COMPANY ID::::::::::::::::::::::::::::::::::::::::::: ",self.env.company.id)
        
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id,'isroom': True, 'is_room': True,'isroom_available':True})
            else:
                res.update({'isroom': True, 'is_room': True,'isroom_available':True})
        return res

    product_id = fields.Many2one(
        "product.product",
        "Product_id",
        required=True,
        delegate=True,
        ondelete="restrict"
    )
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    status = fields.Selection(
        [("available", "Available"), ("occupied", "Occupied")],
        "Status",
        default="available",
    )
    property_id = fields.Many2one(
        "tms.property", "Property", required=True, ondelete="restrict"
    )
    room_type_id = fields.Many2one(
        "product.category", "Room Type", required=True, ondelete="restrict", domain=[('isroomtype', '=',True)]
    )
    max_adult = fields.Integer("Max adult")
    max_child = fields.Integer("Max child")
    capacity = fields.Integer("Capacity", required=True)
    start_date = fields.Date(string='Start date unavailability', track_visibility='onchange')
    end_date = fields.Date(string='End date unavailability', track_visibility='onchange')
    reason_unavailability = fields.Char(string='Reason for unavailability', track_visibility='onchange')
    amenities_ids = fields.Many2many('tms.amenity', string='Room Amenities')
    room_images = fields.One2many('tms.room.image', 'room_id',string='Room Images')
    main_image = fields.Binary('Main Image')
    name_original = fields.Char(string='Name Original', compute='_get_name_original', store=True)

    @api.depends('product_id')
    def _get_name_original(self):
        name_original=''
        for rec in self:
            rec.name_original = rec.product_id.product_tmpl_id.name

    def name_get(self):
        result = []
        for rec in self:
            name = rec.name
            result.append((rec.id, name))
        return result

    @api.constrains("capacity")
    def _check_capacity(self):
        for room in self:
            if room.capacity <= 0:
                raise ValidationError(_("Room capacity must be more than 0"))


    def set_room_status_occupied(self):
        """
        This method is used to change the state
        to occupied of the hotel room.
        ---------------------------------------
        @param self: object pointer
        """
        return self.write({"isroom": False, "color": 2})

    def set_room_status_available(self):
        """
        This method is used to change the state
        to available of the hotel room.
        ---------------------------------------
        @param self: object pointer
        """
        return self.write({"isroom": True, "color": 5})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "room_type_id" in vals:
                vals["categ_id"] = vals.get("room_type_id")
        return super().create(vals_list)
        
    def write(self, vals):
        """
        Overrides orm write method.
        @param self: The object pointer
        @param vals: dictionary of fields value.
        """
        print("WRITE VALS:::::::::::::::::::::::::::::::")
        print(vals)
        #raise ValidationError(_("Test!!!!"))
        if "room_type_id" in vals:
            vals.update({"categ_id":vals.get("room_type_id")})
        return super(TMSRoom, self).write(vals)

    def update_room_images(self):
        properties = self.env['tms.property'].sudo().search([])
        
        for rec in properties:
            for room in rec.room_line:
                self.env['tms.room.image'].create({"name":room.name,"image": room.image_1920,"image_small": room.image_128,"room_id": room.id})

class TMSRoomImage(models.Model):
    _name = 'tms.room.image'
    _description = "Room images"
    _order = 'sequence, id DESC'

    name = fields.Char('Name')
    description = fields.Text('Description')
    sequence = fields.Integer('Sequence')
    image_alt = fields.Text('Image Label')
    image = fields.Binary('Image')
    image_small = fields.Binary('Small Image')
    room_id = fields.Many2one('tms.room', 'Room', index=True)
    from_main_image = fields.Boolean('From Main Image', default=False)
