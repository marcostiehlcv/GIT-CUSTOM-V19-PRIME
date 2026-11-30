# -*- coding: utf-8 -*-
##############################################################################
#
#    Odoo, Open Source Management Solution
#    Copyright (C) 2016-TODAY Prime Consulting SA, Cape Verde (<http://prime.cv>).
#
##############################################################################
import json
import logging

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from urllib.parse import urlparse
from datetime import datetime
import sys, os
from bs4 import BeautifulSoup
_logger = logging.getLogger(__name__)

def htmlToText(htmltext):
    soup = BeautifulSoup(htmltext)

    # kill all script and style elements
    for script in soup(["script", "style"]):
        script.extract()    # rip it out

    # get text
    text = soup.get_text()

    # break into lines and remove leading and trailing space on each
    lines = (line.strip() for line in text.splitlines())
    # break multi-headlines into a line each
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    # drop blank lines
    text = '\n'.join(chunk for chunk in chunks if chunk)
    return text

class ResUsers(models.Model):
    _inherit = "res.users"

    def get_image_url(self, model, field, rec_id):
        url = ''
        if model and rec_id:
            base_url = self.env['ir.config_parameter'].get_param('web.base.url')
            #url = "%s" % urlparse.urljoin(base_url, 'web/image/%s/%s/%s'%(model, rec_id, field))
            url = base_url + '/web/image/' + model + '/'+ str(rec_id) + '/' + field
        return url

    @api.model
    def get_fares(self, checkin_date, checkout_date, property_id=0, all_enterprises=False, agency_code=False):
        """Get result from view_fares view
        :params checkin_date: Check In Date
        :params checkout_date: Check Out Date
        :params property_id: ID of the Enterprise (object = tms.property)
        :return: list of dictionaries
        :rtype: list
        """
        context = self.env.context
        result, res2 = [], []
        agency_discount = 0.0
        #_logger.info('FARES HOTEL ID::::::::::::::::::::::::::::::::::::::::::::: %s',property_id)
        #_logger.info('FARES AGENCY CODE::::::::::::::::::::::::::::::::::::::::::::: %s',agency_code)

        if checkin_date and checkout_date and property_id and agency_code =='NONE':
            _logger.info('#1 IF:::::::::::::::::::::::::::::::::::::::::::::')
            self.env.cr.execute("""select v2.*,(select rooms_availability_by_categ('%s','%s',%s,v2.room_type_id)) as num_rooms_categ 
                                    from (select v.*,rooms_availability_no_limit('%s', '%s', %s, v.room_type_id) as num_rooms 
                                from view_fares v 
                                where v.property_id=%s and '%s' between v.start_date and v.end_date) v2 where v2.num_rooms > 0 order by v2.room_type_id;"""%(checkin_date, checkout_date, property_id,checkin_date, checkout_date, property_id, property_id, checkin_date)
                            )
            result = self.env.cr.dictfetchall()
            for res in result:
                for i in res:
                    if res[i] is None:
                        res[i] = False
                    if str(i) == 'additional_price' and res[i] is False:
                        res[i] = '--'
        elif checkin_date and checkout_date and property_id and agency_code !='NONE':
            _logger.info('#2 ELIF:::::::::::::::::::::::::::::::::::::::::::::')
            self.env.cr.execute("""select pa.discount 
from product_pricelist p, etourism_pricelist_agency pa
where p.id=pa.pricelist_id and p.property_id=%s and pa.code='%s' and (p.start_date,p.end_date) overlaps ('%s','%s') limit 1
;"""%(property_id,agency_code,checkin_date, checkout_date)
                            )
            agency = self.env.cr.fetchone()
            if agency:
                agency_discount = agency[0]

            view_query = """select v2.id,v2.property_id,v2.name_enterprise,v2.country_id,v2.island_id,v2.parish_id,v2.island,v2.county,v2.parish,v2.site,v2.ebusiness_id,v2.room_type_id
,v2.name_room_type,v2.condition_id,v2.name_condition,v2.price_item_id,v2.max_adults,v2.max_children,v2.max_occupancy,v2.additional_price,v2.num_adults
,v2.comment,v2.type_id,v2.enterprise_type_id,v2.name_type_ebusiness,v2.name_type_enterprise,v2.start_date,v2.end_date,v2.publish_online,v2.policies
,v2.api_key,v2.rating,v2.local_id,v2.local,v2.neighborhood_id,v2.neighborhood,v2.our_site,v2.comment_en,v2.policies_en,v2.latitude,v2.longitude,v2.featured
,v2.code_island,v2.code_county,v2.comment_fr,v2.policies_fr,v2.currency_symbol,v2.use_reductions,v2.pricelist_id
,(select v2.amount - (v2.amount * (%s / 100.0))) as amount
,(select rooms_availability_by_categ('%s','%s',%s,v2.room_type_id)) as num_rooms_categ,v2.num_rooms
                                    from (select v.*,rooms_availability_no_limit('%s', '%s', %s, v.room_type_id) as num_rooms 
                                from view_fares v 
                                where v.property_id=%s and '%s' between v.start_date and v.end_date) v2 where v2.num_rooms > 0 order by v2.room_type_id;"""%(agency_discount,checkin_date, checkout_date, property_id,checkin_date, checkout_date, property_id, property_id, checkin_date)
            #_logger.info('VIEW QUERY::::::::::::::::::::::::::::::::::::::::::::: %s',view_query)

            self.env.cr.execute("""select v2.id,v2.property_id,v2.name_enterprise,v2.country_id,v2.island_id,v2.parish_id,v2.island,v2.county,v2.parish,v2.site,v2.ebusiness_id,v2.room_type_id
,v2.name_room_type,v2.condition_id,v2.name_condition,v2.price_item_id,v2.max_adults,v2.max_children,v2.max_occupancy,v2.additional_price,v2.num_adults
,v2.comment,v2.type_id,v2.enterprise_type_id,v2.name_type_ebusiness,v2.name_type_enterprise,v2.start_date,v2.end_date,v2.publish_online,v2.policies
,v2.api_key,v2.rating,v2.local_id,v2.local,v2.neighborhood_id,v2.neighborhood,v2.our_site,v2.comment_en,v2.policies_en,v2.latitude,v2.longitude,v2.featured
,v2.code_island,v2.code_county,v2.comment_fr,v2.policies_fr,v2.currency_symbol,v2.use_reductions,v2.pricelist_id
,(select v2.amount - (v2.amount * (%s / 100.0))) as amount
,(select rooms_availability_by_categ('%s','%s',%s,v2.room_type_id)) as num_rooms_categ,v2.num_rooms
                                    from (select v.*,rooms_availability_no_limit('%s', '%s', %s, v.room_type_id) as num_rooms 
                                from view_fares v 
                                where v.property_id=%s and '%s' between v.start_date and v.end_date) v2 where v2.num_rooms > 0 order by v2.room_type_id;"""%(agency_discount,checkin_date, checkout_date, property_id,checkin_date, checkout_date, property_id, property_id, checkin_date)
                            )
            result = self.env.cr.dictfetchall()
            for res in result:
                for i in res:
                    if res[i] is None:
                        res[i] = False
                    if str(i) == 'additional_price' and res[i] is False:
                        res[i] = '--'
        for res in result:
            if isinstance(res, dict):
                if 'room_type_id' in res and 'property_id' in res:
                    rooms = self.env['tms.room'].sudo().search_read([('categ_id','=',int(res['room_type_id'])), 
                                                                   ('property_id','=',int(property_id))],
                                                                fields=['id'])
                    image_url = ''
                    for room in rooms:
                        if room['id']:
                            rooms_images = self.env['tms.room.image'].sudo().search([('room_id','=',int(room['id']))],limit=1)
                            if rooms_images:
                                image_url = self.sudo().get_image_url('tms.room.image', 'image', rooms_images.id)
                            break
                    res['image_url'] = image_url
        _logger.info(':::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::')
        _logger.info('%s',result)
        _logger.info(':::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::')
        return result


    @api.model
    def get_enterprise_fares(self, checkin_date, checkout_date, property_id=0, agency_code=False):
        """Get result from view_fares view
        :params checkin_date: Check In Date
        :params checkout_date: Check Out Date
        :params property_id: ID of the Enterprise (object = tms.property)
        :return: list of dictionaries
        :rtype: list
        """
        context = self.env.context
        fares, result = [], {}
        agency_discount = 0.0

        def get_enterprise_details_from_fares(rooms_availability):
            """Format enterprise info from all rooms_availability related to same enterprise
            """
            line_check = True
            min_amount = 0
            room_image = ''
            agency_discount = 0.0
            for rooms in rooms_availability:
                if line_check:
                    line_check = False
                    min_amount = rooms.get('amount', 0)
                    room_type_id = rooms.get('room_type_id', 0)

                    name_enterprise = rooms['name_type_enterprise']
                    if 'name_enterprise' in rooms:
                        name_enterprise = rooms['name_enterprise']
                    name_type_enterprise = rooms['name_type_enterprise']
                    site = rooms.get('site', '')
                    our_site = rooms.get('our_site', False)
                    api_key = rooms.get('api_key', '')
                    parish_id = rooms.get('parish_id', False)
                    latitude = rooms.get('latitude', False)
                    longitude = rooms.get('longitude', False)
                    if parish_id:
                        parish_id = self.env['cv.location'].browse([parish_id])[0].name
                    local_id = rooms.get('local_id', False)
                    if local_id:
                        local_id = self.env['cv.location'].browse([local_id])[0].name
                    neighborhood_id = rooms.get('neighborhood_id', False)
                    if neighborhood_id:
                        neighborhood_id = self.env['cv.location'].browse([neighborhood_id])[0].name
                    rating = rooms.get('rating', 0)
                    featured = rooms.get('featured', 0)
                    code_island = rooms.get('code_island', '')
                    code_county = rooms.get('code_county', '')
                    currency_symbol = rooms.get('currency_symbol', '')

                    property_id = rooms.get('property_id', '')
                    enterprise_logo = False
                    if property_id:
                        enterprise_logo = self.get_image_url('tms.property', 'image_1920', property_id)
                else:
                    room_amount = rooms.get('amount', 0)
                    if room_amount and room_amount < min_amount:
                        room_type_id = rooms.get('room_type_id', 0)
                        min_amount = room_amount

            #get amenities from rooms:
            amenities = []
            if room_type_id and property_id:
                #set room image:
                rooms = self.env['tms.room'].sudo().search_read([('categ_id','=',int(room_type_id)), ('property_id','=', int(property_id))], fields=['id'])
                for room in rooms:
                    rooms_images = self.env['tms.room.image'].sudo().search([('room_id','=',int(room['id']))],limit=1)
                    if rooms_images:
                        room_image = self.sudo().get_image_url('tms.room.image', 'image', rooms_images.id)

                '''rooms = self.env['tms.room'].search([('categ_id','=',int(room_type_id)), ('property_id','=', int(property_id))])
                for room in rooms:
                    for am in room.amenities_ids:
                        amenities.append(am.name)'''
                images_count = 0
                enterp = self.env['tms.property'].search([('id','=', int(property_id))], limit=1)
                if enterp:
                    if enterp.amenities_ids:
                        for amenity in enterp.amenities_ids:
                            if amenity.image_url and images_count < 5:
                                amenities_icons = {}
                                amenity_name = amenity.name
                                amenity_image_url = amenity.image_url
                                amenities_icons = {
									'name':amenity_name,
									'image_url':amenity_image_url
                                }
                                amenities.append(amenities_icons)
                                images_count += 1

            #amenities = list(set(amenities))

            Enterprise = self.env['tms.property'].search_read([('id','=',property_id)], fields=['comment','comment_en','comment_fr'])[0]
            enterprise_description,enterprise_description_en,enterprise_description_fr='','',''
            if Enterprise['comment']:
                enterprise_description=htmlToText(Enterprise['comment'])
            if Enterprise['comment_en']:
                enterprise_description_en=htmlToText(Enterprise['comment_en'])
            if Enterprise['comment_fr']:
                enterprise_description_fr=htmlToText(Enterprise['comment_fr'])

            enterprise_info = {
                'name_type_enterprise': name_type_enterprise,
                'name_enterprise': name_enterprise,
                'site': site,
                'our_site': our_site,
                'api_key': api_key,
                'parish':parish_id,
                'local':local_id,
                'neighborhood':neighborhood_id,
                'rating':rating,
                'featured':featured,
                'code_island':code_island,
                'code_county':code_county,
                'currency_symbol':currency_symbol,
                'logo': enterprise_logo or '',
                'amount': min_amount,
                'info': {
                    #'policies': Enterprise['policies'],
                    'description': enterprise_description,
                    'description_en': enterprise_description_en,
                    'description_fr': enterprise_description_fr,
                    'photos': [room_image],
                    'amenities': amenities
                },
                'locations': {
                    'long': longitude,
                    'lat': latitude
                },
            }
            return enterprise_info

        if checkin_date and checkout_date and property_id and agency_code=='NONE':
            #_logger.info('#1 IF:::::::::::::::::::::::::::::::::::::::::::::')

            self.env.cr.execute("""select v2.*,(select rooms_availability_by_categ('%s','%s',%s,v2.room_type_id)) as num_rooms_categ 
                                    from (select v.*,rooms_availability_no_limit('%s', '%s', %s, v.room_type_id) as num_rooms 
                                from view_fares v 
                                where v.property_id=%s and '%s' between v.start_date and v.end_date) v2 where v2.num_rooms > 0 order by v2.room_type_id;
                                """ % 
                                (checkin_date, checkout_date, property_id,checkin_date, checkout_date, property_id, property_id, checkin_date)
                            )
            fares = self.env.cr.dictfetchall()
            for res in fares:
                for i in res:
                    if res[i] is None:
                        res[i] = False
                    if str(i) == 'additional_price' and res[i] is False:
                        res[i] = '--'
        elif checkin_date and checkout_date and property_id and agency_code!='NONE':
            #_logger.info('#2 IF:::::::::::::::::::::::::::::::::::::::::::::')
            self.env.cr.execute("""select pa.discount 
from product_pricelist p, etourism_pricelist_agency pa
where p.id=pa.pricelist_id and p.property_id=%s and pa.code='%s' and (p.start_date,p.end_date) overlaps ('%s','%s') limit 1
;"""%(property_id,agency_code,checkin_date, checkout_date)
                            )
            agency = self.env.cr.fetchone()
            if agency:
                agency_discount = agency[0]

            self.env.cr.execute("""select v2.id,v2.property_id,v2.name_enterprise,v2.country_id,v2.island_id,v2.parish_id,v2.island,v2.county,v2.parish,v2.site,v2.ebusiness_id,v2.room_type_id
,v2.name_room_type,v2.condition_id,v2.name_condition,v2.price_item_id,v2.max_adults,v2.max_children,v2.max_occupancy,v2.additional_price,v2.num_adults
,v2.comment,v2.type_id,v2.enterprise_type_id,v2.name_type_ebusiness,v2.name_type_enterprise,v2.start_date,v2.end_date,v2.publish_online,v2.policies
,v2.api_key,v2.rating,v2.local_id,v2.local,v2.neighborhood_id,v2.neighborhood,v2.our_site,v2.comment_en,v2.policies_en,v2.latitude,v2.longitude,v2.featured
,v2.code_island,v2.code_county,v2.comment_fr,v2.policies_fr,v2.currency_symbol,v2.use_reductions,v2.pricelist_id
,(select v2.amount - (v2.amount * (%s / 100.0))) as amount
,(select rooms_availability_by_categ('%s','%s',%s,v2.room_type_id)) as num_rooms_categ 
                                    from (select v.*,rooms_availability_no_limit('%s', '%s', %s, v.room_type_id) as num_rooms 
                                from view_fares v 
                                where v.property_id=%s and '%s' between v.start_date and v.end_date) v2 where v2.num_rooms > 0 order by v2.room_type_id;"""%(agency_discount,checkin_date, checkout_date, property_id,checkin_date, checkout_date, property_id, property_id, checkin_date)
                            )
            fares = self.env.cr.dictfetchall()
            for res in fares:
                for i in res:
                    if res[i] is None:
                        res[i] = False
                    if str(i) == 'additional_price' and res[i] is False:
                        res[i] = '--'

        if fares:
            result = get_enterprise_details_from_fares(fares)
        return result

    @api.model
    def enterprise_group_availability(self, checkin_date, checkout_date, hotelId=False):
        """Hotels availability for all Enterprises
        """
        context = self.env.context
        result, res2 = [], []
        
        if hotelId:
            fares = self.get_fares(checkin_date, checkout_date, property_id=hotelId)
            if fares:
                result = self.get_hotel_rooms_list(fares, hotelId)

        if not hotelId or hotelId == 'all':
            #get all islands:
            islands = self.env['cv.location'].search_read([('level','=',2)], fields=['id','name','code'])
            for island in islands:
                enterprises = []
                island_enterprises = self.env['tms.property'].search_read([('island_id', '=', island['id']), 
                                                                                  ('ebusiness_type_code', '=', 'ALO'),('id', '<>', 723),
                                                                                  ('ebusiness_state', '=', 'online')], 
                                                                                  fields=['id'])
                for enterprise in island_enterprises:
                    enterprise_info = self.get_enterprise_fares(checkin_date, checkout_date, property_id=enterprise['id'],)
                    if enterprise_info:
                        enterprises.append(enterprise_info)
                
                if enterprises:
                    island_res = {
                        'id': island['id'],
                        'island': island['name'],
                        'code_island': island['code'],
                        'number_enterprise': len(enterprises),
                        'enterprises': enterprises
                    }
                    result.append(island_res)
        result2 = self._prepare_api_response(result, hotelId)
        return result2

    @api.model
    def get_hotel_rooms_list(self, fares, hotelId,agency_code=False):
        rooms_list, hotel_policy, hotel_policy_en,hotel_policy_fr,use_reductions = [], False, False, False,False
        room_type_ids = []
        for room in fares:
            if not hotel_policy:
                hotel_policy = room.get('policies', '')
            if not hotel_policy_en:
                hotel_policy_en = room.get('policies_en', '')
            if not hotel_policy_fr:
                hotel_policy_fr = room.get('policies_fr', '')
            if not use_reductions:
                use_reductions = room.get('use_reductions', False)

            room_type_id = room.get('room_type_id', 0)
            if room_type_id and room_type_id not in room_type_ids:
                room_type_ids.append(room_type_id)
                myList,id_room=[],False
                myURLs=''
                rooms2 = self.env['tms.room'].sudo().search_read([('categ_id','=',room_type_id), ('property_id','=', hotelId)], fields=['id'],limit=5)
                for room2 in rooms2:
                    rooms_images = self.env['tms.room.image'].sudo().search([('room_id','=',int(room2['id']))],limit=1)
                    if rooms_images:
                        myList.append(self.sudo().get_image_url('tms.room.image', 'image', rooms_images.id))
                    #myList.append(self.sudo().get_image_url('tms.room', 'image_1920', room2['id']))
                    #myList.append(myURLs)
                    id_room = room2['id']
                #myURLs = ",".join(myList)
                #image_URL.append(myURLs)

                rooms_amenities, images_count = [], 0
                if id_room:
                    room_src = self.env['tms.room'].sudo().search([('id','=', id_room)], limit=1)

                    if room_src:
                        if room_src.amenities_ids:
                            for amenity in room_src.amenities_ids:
                                if amenity.image_url and images_count < 5:
                                    rooms_amenities_icons = {}
                                    amenity_name = amenity.name
                                    amenity_image_url = amenity.image_url
                                    rooms_amenities_icons = {
										'name':amenity_name,
										'image_url':amenity_image_url
                                    }
                                    rooms_amenities.append(rooms_amenities_icons)
                                    images_count += 1

                details = {
                    'id': room.get('room_type_id', 0),
                    'name': room.get('name_room_type', ''),
                    'num_rooms': room.get('num_rooms', 0),
                    #'image_url': room.get('image_url', ''),
                    'image_url': myList,
					'amenities': rooms_amenities
                }

                booking_mode, pricelist_ids = [], []
                room_type_id = room.get('room_type_id', 0)
                today = datetime.now().date()

                pricelists = self.env['product.pricelist'].search_read([('property_id', '=', hotelId), ('start_date', '<=', today), ('end_date', '>=', today), ('online_pricelist', '=', True)],
                                                            fields=['id'])
                currency_symbol = ''
                extra_bed_adults, extra_bed_first_child, extra_bed_second_child, extra_bed_infant,id_pricelist = 0,0,0,0,False
                for pricelist in pricelists:
                    pricelist_ids.append(pricelist['id'])
                    _logger.info('PRICELIST ID:::::::::::::::::::::::::::::::::::::::::::::: %s', pricelist['id'])
                    pricelist_list = self.env['product.pricelist'].sudo().search([('id', '=',pricelist['id'])], limit=1)
                    if pricelist_list:
                        currency_symbol = pricelist_list.currency_id.symbol
                        #extra_bed_adults = pricelist_list.extra_bed_adults
                        #extra_bed_first_child = pricelist_list.extra_bed_first_child
                        #extra_bed_second_child = pricelist_list.extra_bed_second_child
                        #extra_bed_infant = pricelist_list.extra_bed_infant
                        id_pricelist = pricelist_list.id
 
                agency_discount = 0.0
                _logger.info('AGENCY CODE:::::::::::::::::::::::::::::::::::::::::::::: %s', agency_code)
                if agency_code!='NONE':
                    pricelist_agency = self.env['etourism.pricelist.agency'].sudo().search([('pricelist_id', '=',id_pricelist),('code', '=',agency_code)], limit=1)
                    if pricelist_agency:
                        agency_discount = pricelist_agency.discount
                _logger.info('AGENCY DISCOUNT:::::::::::::::::::::::::::::::::::::::::::::: %s', agency_discount)

                if room_type_id:
                    pricelist_items = self.env['product.pricelist.item'].search_read([('categ_id', '=', room_type_id), ('pricelist_id', 'in', pricelist_ids)])
                    for item in pricelist_items:
                        myImagesList=['']
                        '''rooms_images = self.env['etourism.pricelist.item.image'].search_read([('pricelist_item_id','=',item.get('id', 0))], fields=['id'],limit=5)
                        for rm_img in rooms_images:
                            #myImagesList.append(self.get_image_url('etourism.pricelist.item.image', 'image_1920', rm_img['id']))
                            myImagesList.append('')'''
                        condition_name = item['booking_condition_id'] and item['booking_condition_id'][1] or ''
                        amount_room = item.get('fixed_price', 0) - (item.get('fixed_price', 0) * (agency_discount / (100 * 1.0)))
                        amount_extra_bed = item.get('additional_price', 0) - (item.get('additional_price', 0) * (agency_discount / (100 * 1.0)))
                        _logger.info('AMOUNT ROOM:::::::::::::::::::::::::::::::::::::::::::::: %s', amount_room)
                        _logger.info('AMOUNT EXTRA BED:::::::::::::::::::::::::::::::::::::::::::::: %s', amount_extra_bed)
                        booking_mode.append({
                                'price_item_id': item.get('id', 0),
                                'name': condition_name,
                                'currency_symbol': currency_symbol,
                                'max_adults': item.get('max_adults', 0),
                                'max_occupancy': item.get('max_occupancy', 0),
                                'amount': amount_room,
                                'additional_price': amount_extra_bed,
                                'images': myImagesList,
                              })
                details['booking_mode'] = booking_mode
                rooms_list.append(details)
        
        _logger.info('ROOMS LIST:::::::::::::::::::::::::::::::::::::::::::::: %s', rooms_list)
        var_dict = {'roomsList': rooms_list, 'policies': hotel_policy, 'policies_en': hotel_policy_en, 'policies_fr': hotel_policy_fr,'use_reductions': use_reductions}
        _logger.info('DICT:::::::::::::::::::::::::::::::::::::::::::::: %s', var_dict)
        #return rooms_list and {'roomsList': rooms_list, 'policies': hotel_policy, 'policies_en': hotel_policy_en, 'policies_fr': hotel_policy_fr,'use_reductions': use_reductions,'reductions': {'extra_bed_adults': extra_bed_adults,'extra_bed_first_child': extra_bed_first_child,'extra_bed_second_child': extra_bed_second_child,'extra_bed_infant': extra_bed_infant}} or {}
        return rooms_list and {'roomsList': rooms_list, 'policies': hotel_policy, 'policies_en': hotel_policy_en, 'policies_fr': hotel_policy_fr,'use_reductions': use_reductions} or {}

    @api.model
    def get_island_id_from_name(self, island_name=''):
        result = False
        if island_name:
            island = self.env['cv.location'].search_read([('name','=',island_name), ('level','=',2)], fields=['id'], limit=1)
            if island:
                result = island[0]['id']
        return result

    @api.model
    def get_island_id_from_code(self, island_code=''):
        result = False
        if island_code:
            island = self.env['cv.location'].search_read([('code','=',island_code), ('level','=',2)], fields=['id'], limit=1)
            if island:
                result = island[0]['id']
        return result

    @api.model
    def get_island_name_from_code(self, island_code=''):
        result = False
        if island_code:
            island = self.env['cv.location'].search_read([('code','=',island_code), ('level','=',2)], fields=['name'], limit=1)
            if island:
                result = island[0]['name']
        return result

    @api.model
    def get_county_id_from_code(self, county_code=''):
        result = False
        if county_code:
            county = self.env['cv.location'].search_read([('code','=',county_code), ('level','=',3)], fields=['id'], limit=1)
            if county:
                result = county[0]['id']
        return result

    @api.model
    def get_county_name_from_code(self, county_code=''):
        result = False
        if county_code:
            county = self.env['cv.location'].search_read([('code','=',county_code), ('level','=',3)], fields=['name'], limit=1)
            if county:
                result = county[0]['name']
        return result

    @api.model
    def enterprise_availability(self, checkin_date, checkout_date, island_code=False, hotelId=False,agency_code=False):
    #def enterprise_availability(self, checkin_date, checkout_date, island_name=False, hotelId=False):
        result, result2, island_id = [], {}, False
        _logger.info('ENTERPRISE AVAILABILITY::::::::::::::::::::::::::::::::::::::::::::::')
        _logger.info('CHECKIN DATE:::::::::::::::::::::::::::::::::::::::::::::: %s', checkin_date)
        _logger.info('CHECKOUT DATE:::::::::::::::::::::::::::::::::::::::::::::: %s', checkout_date)
        _logger.info('ISLAND CODE:::::::::::::::::::::::::::::::::::::::::::::: %s', island_code)
        _logger.info('HOTEL ID:::::::::::::::::::::::::::::::::::::::::::::: %s', hotelId)
        try:
            checkin_date = checkin_date.strftime('%Y-%m-%d %H:%M:%S')
            checkout_date = checkout_date.strftime('%Y-%m-%d %H:%M:%S')
        except Exception:
            checkin_date = checkin_date
            checkout_date = checkout_date
        
        split_checkin_date = checkin_date.split(" ")
        split_checkout_date = checkout_date.split(" ")
        checkin_date = split_checkin_date[0] + ' 15:00:00'
        checkout_date = split_checkout_date[0] + ' 13:00:00'
        if not checkin_date or not checkout_date:
            result2 = self._prepare_api_response(result, hotelId)
            return result2

        #if island_name:
        #    island_id = self.get_island_id_from_name(island_name)
        if island_code:
            island_id = self.get_island_id_from_code(island_code)
            island_name = self.get_island_name_from_code(island_code)
        else:
            island_id = ''
            island_name = ''

        _logger.info('HOTEL ID:::::::::::::::::::::::::::::::::::::::::::::: %s', hotelId)
        _logger.info('ISLAND ID:::::::::::::::::::::::::::::::::::::::::::::: %s', island_id)
        _logger.info('AGENCY CODE:::::::::::::::::::::::::::::::::::::::::::::: %s', agency_code)
        agency_code='NONE'
        if (island_id and hotelId and (agency_code=='NONE')) or (not island_id and hotelId and (agency_code=='NONE')):
            _logger.info('#1:::::::::::::::::::::::::::::::::::::::::::::')
            fares = self.get_fares(checkin_date, checkout_date, property_id=hotelId,agency_code=agency_code)
            if fares:
                result = self.get_hotel_rooms_list(fares, hotelId,agency_code=agency_code)
                result2 = self._prepare_api_response(result, hotelId)

        elif island_id and not hotelId and agency_code=='NONE':
            _logger.info('#2:::::::::::::::::::::::::::::::::::::::::::::')

            enterprises = []
            island_enterprises = self.env['tms.property'].search_read([('island_id', '=', island_id), 
                                                                              ('ebusiness_type_code', '=', 'ALO'),('id', '<>', 723),
                                                                              ('ebusiness_published', '=', True)], 
                                                                              fields=['id'])
            for enterprise in island_enterprises:
                enterprise_info = self.get_enterprise_fares(checkin_date, checkout_date, property_id=enterprise['id'])
                if enterprise_info:
                    enterprises.append(enterprise_info)
            
            if enterprises:
                island_res = {
                    'id': island_id,
                    'island': island_name,
                    'island_code': island_code,
                    'number_enterprise': len(enterprises),
                    'enterprises': enterprises
                }
                result.append(island_res)
            result2 = self._prepare_api_response(result, hotelId)

        elif not island_id and not hotelId and (island_code == 'TODAS' or island_code == '') and agency_code=='NONE':
            _logger.info('#3:::::::::::::::::::::::::::::::::::::::::::::')
            result2 = self.enterprise_group_availability(checkin_date, checkout_date)
        elif not island_id and not hotelId and agency_code!='NONE':
            agency_enterprises = []
            enterprises = []
            _logger.info('#4:::::::::::::::::::::::::::::::::::::::::::::')

            self.env.cr.execute("""select p.property_id 
from product_pricelist p, etourism_pricelist_agency pa
where p.id=pa.pricelist_id and pa.code='%s' and (p.start_date,p.end_date) overlaps ('%s','%s')
;"""%(agency_code,checkin_date, checkout_date)
                            )
            ag_enterprises = self.env.cr.fetchall()
            for ent in ag_enterprises:
                agency_enterprises.append(ent[0])
            _logger.info('#AGENCY ENTERPRISES::::::::::::::::::::::::::::::::::::::::::::: %s',agency_enterprises)
            #get all islands:
            islands = self.env['cv.location'].search_read([('level','=',2)], fields=['id','name','code'])
            for island in islands:
                enterprises = []

                island_enterprises = self.env['tms.property'].search_read([('island_id', '=', island['id']),('id', 'in', agency_enterprises), 
                                                                              ('ebusiness_type_code', '=', 'ALO'),
                                                                              ('ebusiness_published', '=', True)], 
                                                                              fields=['id'])

                for enterprise in island_enterprises:
                    enterprise_info = self.get_enterprise_fares(checkin_date, checkout_date, property_id=enterprise['id'],agency_code=agency_code)
                    if enterprise_info:
                        enterprises.append(enterprise_info)
                #_logger.info('#ENTERPRISES::::::::::::::::::::::::::::::::::::::::::::: %s',enterprises)
            
                if enterprises:
                    agency_res = {
                        'id': island['id'],
                        'island': island['name'],
                        'code_island': island['code'],
						'number_enterprise': len(enterprises),
						'enterprises': enterprises
                    }
                    result.append(agency_res)
            result2 = self._prepare_api_response(result, hotelId)
        elif (island_id and hotelId and agency_code!='NONE') or (not island_id and hotelId and agency_code!='NONE'):
            _logger.info('#5:::::::::::::::::::::::::::::::::::::::::::::')

            fares = self.get_fares(checkin_date, checkout_date, property_id=hotelId,agency_code=agency_code)
            if fares:
                result = self.get_hotel_rooms_list(fares, hotelId,agency_code=agency_code)
                result2 = self._prepare_api_response(result, hotelId)
        elif not island_id and not hotelId and island_code != 'TODAS' and island_code != '' and agency_code=='NONE':
            _logger.info('#6:::::::::::::::::::::::::::::::::::::::::::::')
            result2 = self._prepare_api_response(result, hotelId)
        else:
            _logger.info('#ELSE:::::::::::::::::::::::::::::::::::::::::::::')

        _logger.info('RETURN ::::::::::::::::::::::::::::::::::::::::::::: %s', result2)

        return result2

    def _prepare_api_response(self, result, hotelId=False):
        response = {'code': '', 'description': '', 'type': ''}

        if result:
            http_status = self.env['http.status'].search([('code','=','200')])
            response = {
                    'code': http_status and http_status.code or '',
                    'description': http_status and http_status.description or '',
                    'type': http_status and http_status.type and http_status.type.name or 'Undefined',
                }
        else:
            http_status = self.env['http.status'].search([('code','=','204')])
            response = {
                    'code': http_status and http_status.code or '',
                    'description': http_status and http_status.description or '',
                    'type': http_status and http_status.type and http_status.type.name or 'Undefined',
                }
        
        if not hotelId or hotelId == 'all':
            response['message'] = {'EnterpriseAvailability': result}
        else:
            response['message'] = result
        return response

    @api.model
    def create_booking(self, data=None):
        metadata = {}
        _logger.info("API CREATE BOOKING DATA:::::::::::::: - %s ",data)
        if data and isinstance(data, dict):
            try:
                booking_group_obj = self.env['tms.booking']
                property_id = data.get('property_id', False)
                checkin_date = data.get('arrival_date', False)
                checkout_date = data.get('departure_date', False)
                checkout_date_dur = data.get('departure_date', False)
                source = data.get('source', False)
                agency_code = data.get('agency_code', False)
                client_language = data.get('language', False)

                travel_motive = ''
                partner_id = False                
                prevent_attack = False				
                #search for existing customer otherwise create new customer:
                if 'client' in data and isinstance(data['client'][0], dict):
                    client = data['client'][0]
                    client_email = client.get('email', False)
                    client_fname = client.get('name', False)
                    client_surname = client.get('surname', False)
                    client_name = ' '.join([str(client_fname), str(client_surname)])
                    client_phone = client.get('telephone', False)
                    client_country = client.get('origin_country', False)
                    travel_motive = client.get('travel_motive', '')
                    customer = self.env['res.partner'].search([('email', '=', client_email)], limit=1)
                    if '.com' in client_fname:
                        prevent_attack = True
                        status_result = _('Your Reservation was considered an Attack attempt')
                        status = 'ERROR'
                    if '.com' in client_surname:
                        prevent_attack = True
                        status_result = _('Your Reservation was considered an Attack attempt')
                        status = 'ERROR'
                    if customer:
                        if '.com' in customer.name:
                            prevent_attack = True
                            status_result = _('Your Reservation was considered an Attack attempt')
                            status = 'ERROR'
                    if property_id:
                        property = self.env['tms.property'].sudo().search([('id','=', property_id)],limit=1)
                        _logger.info("COMPANY ID:::::::::::::: - %s ",property.company_id.id)
                    if not customer and not prevent_attack:
                        customer = self.env['res.partner'].sudo().search([('name','=', client_name),('company_id','=',property.company_id.id)])
                    if not customer and not prevent_attack:
                        customer = self.env['res.partner'].sudo().create({
                                                        'name': ' '.join([str(client_fname), str(client_surname)]),
                                                        'email': client_email,
                                                        'phone': client_phone,
                                                        'company_id': property.company_id.id,
                                                    })
                    guest_name, guest_phone, guest_email, guest_country = '', '', '', ''
                    if customer:
                        partner_id = customer.id
                        if customer.email != client_email: guest_email = client_email
                        if customer.phone != client_phone: guest_phone = client_phone
                        #if customer.origin != client_country: guest_country = client_country
                        if customer.name != client_name: guest_name = client_name

                    #booking details :
                    booking_lines = []
                    flag = False
                    rooms_list = []
                    all_rooms_available = True
                    total_adults, total_children = 0, 0
                    agency_discount = 0.0
	
                    if property_id and checkin_date and checkout_date and partner_id and not prevent_attack:

                        if 'rooms' in data:
                            room_list = []
                            num_rooms = 0
                            if not data['rooms']:
                                flag = True
                                status_result = _('Missing Rooms details.')
                                status = 'ERROR'                                
                            for line in data['rooms']:
                                pricelist = self.env['product.pricelist.item'].search(
                                    [('id', '=', int(line['item_id']))])
                                room_type_id = pricelist.categ_id.id
                                room_id = False                                

                                if agency_code!='NONE':
                                    self.env.cr.execute("""select pa.discount 
from product_pricelist p, etourism_pricelist_agency pa
where p.id=pa.pricelist_id and p.id=%s and pa.code='%s' limit 1
;"""%(pricelist.pricelist_id.id,agency_code)
                                    )
                                    agency = self.env.cr.fetchone()
                                    if agency:
                                        agency_discount = agency[0]

                                #get random available Room from Room Type | Avoid creating 2 booking lines with same room
                                if room_type_id:
                                    _logger.debug('#2::::::::::::::::::::::::::::::::::::::::::::: %s',room_type_id)
                                    checkin_date = str(checkin_date).replace('/', '-')
                                    checkout_date = str(checkout_date).replace('/', '-')
                                    checkout_date_dur = str(checkout_date_dur).replace('/', '-')
                                    checkin_date = checkin_date.split(' ')[0] + str(' 15:00:00')
                                    checkout_date = checkout_date.split(' ')[0] + str(' 13:00:00')
                                    checkout_date_dur = checkout_date_dur.split(' ')[0] + str(' 15:00:00')
                                    _logger.debug('#3::::::::::::::::::::::::::::::::::::::::::::: %s',room_type_id)

                                    duration_vals = (booking_group_obj.onchange_check_dates(checkin_date=checkin_date, checkout_date=checkout_date_dur))
                                    duration = duration_vals.get('duration', 0.0) or data.get('duration', 0.0)
                                    _logger.debug('#4::::::::::::::::::::::::::::::::::::::::::::: %s',room_type_id)

                                    no_rooms_required = len(line['distribution']);
                                    for room in line['distribution']:
                                        _logger.debug('#5::::::::::::::::::::::::::::::::::::::::::::: %s',room)
                                        if rooms_list:
                                            rlist = '(' + ','.join(str(r) for r in rooms_list) + ')'
                                            _logger.debug('#6::::::::::::::::::::::::::::::::::::::::::::: %s',rlist)
                                            self.env.cr.execute("""select v.id from (select id,rooms_availability('{0}','{1}',id) as availability \
                                                                from tms_room \
                                                                where property_id={2} and room_type_id={3}) v \
                                                                    where v.id not in {4} and v.availability>0""".format(checkin_date, checkout_date, property_id, room_type_id, rlist))
                                        else:
                                            _logger.debug('#7::::::::::::::::::::::::::::::::::::::::::::: %s',room_type_id)
                                            self.env.cr.execute("""select v.id from (select id,rooms_availability('{}','{}',id) as availability \
                                                                from tms_room \
                                                                where property_id={} and room_type_id={}) v \
                                                                    where v.availability>0""".format(checkin_date, checkout_date, property_id, room_type_id))
                                        room_id = self.env.cr.fetchone()
                                        if room_id:
                                            room_id = room_id[0]
                                        _logger.debug('#8::::::::::::::::::::::::::::::::::::::::::::: %s',room_id)
                                        if room_id and room_id not in rooms_list:
                                            _logger.debug('#9::::::::::::::::::::::::::::::::::::::::::::: %s',room_id)
                                            room_obj = self.env['tms.room'].sudo().browse(room_id)
                                            rooms_list.append(room_id)
                                            #check extra beds availability
                                            extra_beds, extra_beds_amount, unitary_amount = 0, 0.0, 0.0
                                            #extra_beds = int(line.get('extra_beds', 0))
                                            item_id = line.get('item_id', 0)
                                            if not pricelist:
                                                _logger.debug('#10::::::::::::::::::::::::::::::::::::::::::::: %s',pricelist)
                                                flag = True
                                                status_result = _('Pricelist Item not found! Id: %s'%(item_id))
                                                status = 'ERROR'
                                                break
                                            else:
                                                _logger.debug('#11:::::::::::::::::::::::::::::::::::::::::::::')
                                                unitary_amount = pricelist.fixed_price
                                                max_occupancy, max_adults = pricelist[0].max_occupancy, pricelist[0].max_adults
                                                extra_beds = sum(room.get('extra_beds', 0).values())
                                                if max_occupancy >= max_adults:
                                                    _logger.debug('#12::::::::::::::::::::::::::::::::::::::::::::: %s',max_occupancy)
                                                    allowed_beds = int(max_occupancy - max_adults)
                                                    if extra_beds > allowed_beds:
                                                        status = 'ERROR'
                                                        status_result = _('Requested no. of Beds are not available. Available Beds: %s'%(allowed_beds))
                                                        flag = True
                                                        break
                                                    elif extra_beds <= allowed_beds:
                                                        extra_beds_amount = pricelist[0].additional_price
                                                else:
                                                    _logger.debug('#13::::::::::::::::::::::::::::::::::::::::::::: %s',max_adults)
                                                    status = 'ERROR'
                                                    status_result = _('Requested no. of Beds are not available. Max Occupancy is %s And Included Occupancy is %s'%(max_occupancy, max_adults))
                                                    flag = True
                                                    break
                                            booking_condition_id = pricelist[0].booking_condition_id and pricelist[0].booking_condition_id.id or False
                                            extra_beds_amount = sum(room.get('extra_amount', 0).values())
                                            total_amount = (unitary_amount + extra_beds_amount) * duration
                                            if agency_discount > 0:
                                                total_amount = total_amount - (total_amount * (agency_discount / (100 * 1.0)))

                                            ids_guests,ids_taxes,tourist_tax_nights,tourist_tax_guests,tourist_tax_amount,tourist_tax_total = [],[],0,0,0.0,0.0
                                            ids_guests.append(partner_id)

                                            if duration > 10:
                                                tourist_tax_nights = 10
                                            else:
                                                tourist_tax_nights = duration

                                            tourist_tax_guests = room.get('pax', 0)['adults']

                                            tourist_tax_product = self.env['product.product'].sudo().search([('tourist_tax','=',True),('company_id','=',property.company_id.id)],limit=1)
                                            if tourist_tax_product:
                                                tourist_tax_amount = tourist_tax_product.list_price
                                            
                                            tourist_tax_total = tourist_tax_nights * tourist_tax_amount * tourist_tax_guests * 1.0

                                            if room_obj.product_id.taxes_id:
                                                for tx in room_obj.product_id.taxes_id:
                                                    ids_taxes.append(tx.id)
                                                    
                                            booking_line = (0, 0, {
                                                'property_id': property_id,
                                                'checkin': checkin_date,
                                                'checkout': checkout_date,
                                                'customer_id': partner_id,
                                                'guest_folio_id': partner_id,
                                                'room_id': room_id,
                                                'num_adults': room.get('pax', 0)['adults'],
                                                'num_children': room.get('pax', 0)['children'],
                                                'amount': total_amount,
                                                'discount': agency_discount,
                                                'extra_beds_amount': extra_beds_amount,
                                                'num_extra_bed': extra_beds,
                                                'duration': duration,
                                                'booking_condition_id': booking_condition_id,
                                                'pricelist_id': pricelist.pricelist_id.id,
                                                'pricelist_item_id': pricelist.id,
                                                'price_unit': unitary_amount,
                                                'guest_ids': [(6, 0, ids_guests)],
                                                'tax_id': [(6, 0, ids_taxes)],
                                                'day_use':False,
                                                'tourist_tax_nights':tourist_tax_nights,
                                                'tourist_tax_guests':tourist_tax_guests,
                                                'tourist_tax_amount':tourist_tax_amount,
                                                'tourist_tax_total':tourist_tax_total,
                                                'company_id': property.company_id.id,
                                            })
                                            booking_lines.append(booking_line)
                                            num_rooms += 1                
                                            total_adults += int(room.get('pax', 0)['adults'])
                                            total_children += int(room.get('pax', 0)['children'])

                                    if len(rooms_list) < no_rooms_required:
                                        all_rooms_available = False

                                    if all_rooms_available is False:
                                        status_result = _('Required No of rooms (%s) not found for room type id:%s CheckIn: %s CheckOut: %s'%(no_rooms_required, room_type_id, checkin_date, checkout_date))
                                        status = 'ERROR'
                                        flag = True #indicates error in creating booking lines
                                        break

                            #create booking:
                            if flag is False:
                                booking_channel_id = False
                                booking_channel = self.env['tms.booking.channel'].sudo().search([('code','=', 'website')],limit=1)
                                
                                if booking_channel:
                                    booking_channel_id = booking_channel.id

                                booking_group_id = booking_group_obj.sudo().create({
                                                            'property_id': property_id,
                                                            'checkin': checkin_date,
                                                            'checkout': checkout_date,
                                                            'customer_id': partner_id,
                                                            'num_rooms': num_rooms,
                                                            'booking_line': booking_lines,
                                                            'duration': duration,
                                                            'num_adults': total_adults,
                                                            'num_children': total_children,
                                                            'origin': source,
                                                            'client_language': client_language,
                                                            'day_use':False,
                                                            'history_booking':False,
                                                            'description': data.get('info', ''),
                                                            'motive': travel_motive,
                                                            'booking_channel_id':booking_channel_id,
                                                            'company_id': property.company_id.id,
                                    })
                                booking_group_id.action_pending()
                                status_result = _('Booking registered successfully. Booking Id: %s'%(str(booking_group_id.id)))
                                metadata = {'saleOrderID': booking_group_id.id}
                                status = 'OK'
                else:
                    status = 'ERROR'
                    status_result = _("Wrong Input Data. Please check booking data. Expected format : {'rooms':[{booking_line_data1},{booking_line_data2}...], 'client':{client_details}, 'property_id':?, 'arrival_date':?, 'departure_date':?, ...}")
            except Exception as e:
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                status_result = str(e).replace('None', 'False')
                status = 'ERROR ' + 'line #' +str(exc_tb.tb_lineno)
        else:
            status = 'ERROR'
            status_result = _("Wrong Input Data. Please check booking data. Expected format : {'rooms':[{booking_line_data1},{booking_line_data2}...], 'client':{client_details}, 'property_id':?, 'arrival_date':?, 'departure_date':?, ...}")
        return {'status': status, 'comment': status_result, 'metadata':metadata}

    @api.model
    def get_island_locals(self):
        all_locals = self.env['cv.location'].search([('level','=',5)])
        local_by_islands = {}

        for l in all_locals:
            if l.parent_id:
                parent, level = l, 0
                while parent.level != '2':
                    parent = parent.parent_id

                if parent != l:
                    if parent.name not in local_by_islands:
                        local_by_islands[parent.name] = {'locals': []}
                    else:
                        local_by_islands[parent.name]['locals'].append(l.name)

        return local_by_islands
        
    @api.model
    def get_accommodation_list(self, county_code):
        result, result2, county_id = [], {}, False
        _logger.info('ACCOMODATION LIST::::::::::::::::::::::::::::::::::::::::::::::')
        _logger.info('COUNTY CODE:::::::::::::::::::::::::::::::::::::::::::::: %s', county_code)

        if county_code:
            county_id = self.get_county_id_from_code(county_code)
            county_name = self.get_county_name_from_code(county_code)
        else:
            county_id = ''
            county_name = ''

        _logger.info('COUNTY ID:::::::::::::::::::::::::::::::::::::::::::::: %s', county_id)

        if county_id:
            property_list = []
            _logger.info('#4::::::::::::::::::::::::::::::::::::::::::::: - %s',county_id)

            county_properties = self.env['view.properties.accomodation'].sudo().search([('county_id', '=', county_id)])

            for property in county_properties:
                ebusiness_logo = False
                if property.ebusiness_id:
                    ebusiness_logo = self.get_image_url('tms.ebusiness', 'photo', property.ebusiness_id.id)
                
                amenities_list,amenities_info,contacts_list,contacts_info = [],{},[],{}
                property_obj = self.env['tms.property'].sudo().browse(property.id)
                
                if property_obj.amenities_ids:
                    for amn in property_obj.amenities_ids:
                        amenities_info = {
                            'id':amn.id
                        }
                        if amenities_info:
                            amenities_list.append(amenities_info)

                if property.ebusiness_id.contacts_line:
                    for ct in property.ebusiness_id.contacts_line:
                        contacts_info = {
                            'id':ct.id,
                            'name':ct.name,
                            'default_contact':ct.default_contact,
                            'send_email':ct.send_email,
                            'nif':ct.nif,
                            'id_number':ct.id_number,
                            'email':ct.email,
                            'phone':ct.phone,
                            'mobile':ct.mobile,
                            'address':ct.address,
                        }
                        if contacts_info:
                            contacts_list.append(contacts_info)

                property_info = {
                    'id': property.id,
                    'name_type_ebusiness': property.name_type_ebusiness,
                    'name_type_property': property.name_type_property,
                    'name_property': property.name_property,
                    'property_type_id': property.property_type_id.id,
                    'type_id': property.type_id.id,
                    'island': property.island,
                    'county': property.county,
                    'parish': property.parish,
                    'zone_name': property.zone_name,
                    'place': property.place,
                    'code_island': property.code_island,
                    'code_county': property.code_county,
                    'code_parish': property.code_parish,
                    'code_zone': property.code_zone,
                    'code_place': property.code_place,
                    'logo': ebusiness_logo or '',
                    'description': property.description,
                    'number_stars': property.number_stars,
                    'number_rooms': property.number_rooms,
                    'number_beds': property.number_beds,
                    'amenities_list': amenities_list,
                    'contacts_list': contacts_list,
                }
                if property_info:
                    property_list.append(property_info)
            _logger.info('#EBUSINESS LIST::::::::::::::::::::::::::::::::::::::::::::: %s',property_list)
        
            if property_list:
                property_res = {
                    'id': county_id,
                    'county': county_name,
                    'county_code': county_code,
                    'number_ebusiness': len(property_list),
                    'property_list': property_list
                }
                result.append(property_res)
            result2 = self._prepare_properties_api_response(result)
        else:
            _logger.info('#ELSE:::::::::::::::::::::::::::::::::::::::::::::')

        _logger.info('RETURN ::::::::::::::::::::::::::::::::::::::::::::: %s', result2)

        return result2

    @api.model
    def get_restaurant_list(self, county_code):
        result, result2, county_id = [], {}, False
        _logger.info('RESTAURANT LIST::::::::::::::::::::::::::::::::::::::::::::::')
        _logger.info('COUNTY CODE:::::::::::::::::::::::::::::::::::::::::::::: %s', county_code)

        if county_code:
            county_id = self.get_county_id_from_code(county_code)
            county_name = self.get_county_name_from_code(county_code)
        else:
            county_id = ''
            county_name = ''

        _logger.info('COUNTY ID:::::::::::::::::::::::::::::::::::::::::::::: %s', county_id)

        if county_id:
            property_list = []
            _logger.info('#4::::::::::::::::::::::::::::::::::::::::::::: - %s',county_id)

            county_properties = self.env['view.properties.restaurant'].sudo().search([('county_id', '=', county_id)])

            for property in county_properties:
                ebusiness_logo = False
                if property.ebusiness_id:
                    ebusiness_logo = self.get_image_url('tms.ebusiness', 'photo', property.ebusiness_id.id)
            
                property_info = {
                    'id': property.id,
                    'name_type_ebusiness': property.name_type_ebusiness,
                    'name_type_property': property.name_type_property,
                    'name_property': property.name_property,
                    'property_type_id': property.property_type_id.id,
                    'type_id': property.type_id.id,
                    'island': property.island,
                    'county': property.county,
                    'parish': property.parish,
                    'zone_name': property.zone_name,
                    'place': property.place,
                    'code_island': property.code_island,
                    'code_county': property.code_county,
                    'code_parish': property.code_parish,
                    'code_zone': property.code_zone,
                    'code_place': property.code_place,
                    'logo': ebusiness_logo or '',
                    'description': property.description,
                    'number_stars': property.number_stars,
                    'number_rooms': property.number_rooms,
                    'number_beds': property.number_beds,
                }
                if property_info:
                    property_list.append(property_info)
            _logger.info('#PROPERTIES LIST::::::::::::::::::::::::::::::::::::::::::::: %s',property_list)
        
            if property_list:
                property_res = {
                    'id': county_id,
                    'county': county_name,
                    'county_code': county_code,
                    'number_ebusiness': len(property_list),
                    'property_list': property_list
                }
                result.append(property_res)
            result2 = self._prepare_properties_api_response(result)
        else:
            _logger.info('#ELSE:::::::::::::::::::::::::::::::::::::::::::::')

        _logger.info('RETURN ::::::::::::::::::::::::::::::::::::::::::::: %s', result2)

        return result2

    @api.model
    def get_config_items_list(self, county_code):
        result, result2, county_id = [], {}, False
        _logger.info('CONFIG ITEMS LIST::::::::::::::::::::::::::::::::::::::::::::::')
        _logger.info('COUNTY CODE:::::::::::::::::::::::::::::::::::::::::::::: %s', county_code)

        amenities_list = []

        amenities = self.env['tms.amenity'].sudo().search([])

        for rec in amenities:
            amenity_image_url = False
            if rec.image:
                amenity_image_url = self.get_image_url('tms.amenity', 'image', rec.id)
        
            amenity_info = {
                'id': rec.id,
                'name': rec.name,
                'amenity_type': rec.amenity_type,
                'code': rec.code,
                #'image': rec.image,
                'image_url': amenity_image_url or '',
            }
            if amenity_info:
                amenities_list.append(amenity_info)
        _logger.info('#AMENITIES LIST::::::::::::::::::::::::::::::::::::::::::::: %s',amenities_list)

        entity_types_list = []
        entity_types = self.env['tms.entity.type'].sudo().search([])

        for rec in entity_types:
        
            entity_types_info = {
                'id': rec.id,
                'name': rec.name,
                'parent_id': rec.parent_id.id,
                'sequence': rec.sequence,
                'code': rec.code,
            }
            if entity_types_info:
                entity_types_list.append(entity_types_info)
        _logger.info('#ENTITY TYPES LIST::::::::::::::::::::::::::::::::::::::::::::: %s',entity_types_list)
    
        config_items_res = {
            'amenities_list': amenities_list,
            'entity_types_list': entity_types_list
        }
        result.append(config_items_res)
        result2 = self._prepare_properties_api_response(result)

        _logger.info('RETURN ::::::::::::::::::::::::::::::::::::::::::::: %s', result2)

        return result2

    def _prepare_properties_api_response(self, result):
        response = {'code': '', 'description': '', 'type': ''}

        if result:
            http_status = self.env['http.status'].search([('code','=','200')])
            response = {
                    'code': http_status and http_status.code or '',
                    'description': http_status and http_status.description or '',
                    'type': http_status and http_status.type and http_status.type.name or 'Undefined',
                }
        else:
            http_status = self.env['http.status'].search([('code','=','204')])
            response = {
                    'code': http_status and http_status.code or '',
                    'description': http_status and http_status.description or '',
                    'type': http_status and http_status.type and http_status.type.name or 'Undefined',
                }
        
        response['message'] = result
        return response
