# -*- coding: utf-8 -*-
###############################################################################
##
###############################################################################

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)

class TMSRoom(models.Model):
    _inherit = 'tms.room'

    room_line_ids = fields.One2many(
        "tms.folio.room.line", "room_id", string="Room Reservation Line"
    )

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100):        
        _logger.info("ROOM NAME SEARCH:::::::::::::::::::::::::::::::::::::::::")
        #print("ROOM NAME SEARCH:::::::::::::::::::::::::::::::::::::::::")
        """ This function filters Rooms on Etoursim Booking Lines based on Property, Checkin & Checkout
        """
        context = self.env.context or {}
        if context and 'filter_property_id' in context and 'filter_checkin' in context and 'filter_checkout' in context:
            rooms = []

            if context['filter_property_id']:
                property_id = context['filter_property_id']
                checkin_date=context['filter_checkin']
                checkout_date=context['filter_checkout']
                self.env.cr.execute("""select v.id from (select r.id,rooms_availability('%s', '%s', r.id) as availability 
                                from tms_room r 
                                where r.property_id=%s) v where v.availability > 0;"""%(checkin_date, checkout_date, property_id)
                            )
                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        rooms.append(res[0])

                stop_all_sales = False
                rooms_to_remove,room_stop_sales = [],[]
                self.env.cr.execute("""select room_id from tms_stop_sales 
                                where property_id=%s and '%s' between start_date and end_date"""%(property_id,checkin_date)
                            )

                result = self.env.cr.fetchall()
                if result:
                    for res in result:
                        if not res[0]:
                            stop_all_sales = True
                        else:
                            self.env.cr.execute("""select id from tms_room 
                                where property_id=%s and id=%s"""%(property_id,res[0])
                            )
                            result2 = self.env.cr.fetchall()
                            for res2 in result2:
                                rooms_to_remove.append(res2[0])

                counter = 0
                if rooms_to_remove:
                    while counter < len(rooms_to_remove):
                        #print "COUNTER:::::::::::::::::::::::::::",counter
                        rooms = [x for x in rooms if x != rooms_to_remove[counter]]
                        counter += 1

                if stop_all_sales:
                    rooms = []

            _logger.info("CONTEXT::::::::::::::::::::::::::::::::::::::::: %s" % (context))
            if 'filter_booking_id' in context:
                if context['filter_booking_id']:
                    booking_id=context['filter_booking_id']
                    if isinstance(booking_id, int):
                        booking = self.env['tms.booking.line'].search([('id', '=', booking_id)], limit=1)
                        if booking:
                            room_id = booking.room_id.id
                            rooms.append(room_id)
            args += ([('id','in', rooms)])
            _logger.info("ARGS::::::::::::::::::::::::::::::::::::::::: %s" % (args))
        return super(TMSRoom, self).name_search(name, args, operator=operator, limit=limit)

