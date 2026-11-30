# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
from odoo import tools

import base64
import logging
_logger = logging.getLogger(__name__)
			
class ViewPropertiesAccomodation(models.Model):
    _name = 'view.properties.accomodation'
    _auto = False
    _description = "View Properties Accomodation"

    #id = fields.Integer(string='Id')
    ebusiness_id = fields.Many2one('tms.ebusiness', string='Ebusiness',index=True)
    country_id = fields.Many2one('cv.location', string='Country id',index=True)
    island_id = fields.Many2one('cv.location', string='Island id',index=True)
    county_id = fields.Many2one('cv.location', string='County id',index=True)
    parish_id = fields.Many2one('cv.location', string='Parish id',index=True)
    partner_id = fields.Many2one('res.partner', string='Partner',index=True)
    property_type_id = fields.Many2one('tms.entity.type', string='Property type',index=True)
    type_id = fields.Many2one('tms.entity.type', string='Ebusiness type',index=True)
    name_type_property = fields.Char(string='Name type property')
    name_type_ebusiness = fields.Char(string='Name type ebusiness')
    code_type_ebusiness = fields.Char(string='Code type ebusiness')
    name_property = fields.Char(string='Name Property')
    description = fields.Text(string='Description')
    island = fields.Char(string='Island')
    county = fields.Char(string='County')
    parish = fields.Char(string='Parish')
    policies = fields.Text(string='Policies')
    zone_id = fields.Many2one('cv.location', string='Zone ID',index=True)
    zone_name = fields.Char(string='Zone')
    place_id = fields.Many2one('cv.location', string='Place ID',index=True)
    place = fields.Char(string='Place')
    latitude = fields.Float(string='Latitude')
    longitude = fields.Float(string='Longitude')
    code_island = fields.Char(string='Code Island',index=True)
    code_county = fields.Char(string='Code County',index=True)
    code_parish = fields.Char(string='Code Parish',index=True)
    code_zone = fields.Char(string='Code Zone',index=True)
    code_place = fields.Char(string='Code Place',index=True)
    number_stars = fields.Integer(string='Number of stars')
    number_beds = fields.Integer(string='Number of beds')
    number_rooms = fields.Integer(string='Number of rooms')
    api_key = fields.Char(string='API Key',index=True)

    def init(self):
        cr = self.env.cr
        tools.drop_view_if_exists(cr, 'view_properties_accomodation')

        cr.execute("""
CREATE OR REPLACE VIEW view_properties_accomodation AS (		
SELECT prt.id,prt.ebusiness_id, prt.country_id, prt.island_id, prt.county_id, prt.parish_id, prt.partner_id,prt.property_type_id,eb.type_id
,te.name as name_type_property,te2.name as name_type_ebusiness,te2.code as code_type_ebusiness
, p.name AS name_property,prt.description
, l.name AS island, l2.name AS county, l3.name AS parish,prt.policies,prt.zone_id,l4.name as zone_name,prt.place_id
,l5.name as place,prt.latitude,prt.longitude,l.code as code_island,l2.code as code_county,l3.code as code_parish,l4.code as code_zone,l5.code as code_place
,prt.number_stars,prt.number_rooms,prt.number_beds
,prt.api_key
   FROM tms_property prt
   LEFT JOIN tms_ebusiness eb ON prt.ebusiness_id = eb.id
   LEFT JOIN tms_entity_type te ON prt.property_type_id = te.id
   LEFT JOIN tms_entity_type te2 ON eb.type_id = te2.id
   LEFT JOIN res_partner p ON prt.partner_id = p.id
   LEFT JOIN cv_location l ON prt.island_id = l.id
   LEFT JOIN cv_location l2 ON prt.county_id = l2.id
   LEFT JOIN cv_location l3 ON prt.parish_id = l3.id
   LEFT JOIN cv_location l4 ON prt.zone_id = l4.id
   LEFT JOIN cv_location l5 ON prt.place_id = l5.id
WHERE te2.code='ALO'
            )""")

class view_properties_restaurant(models.Model):
    _name = 'view.properties.restaurant'
    _auto = False
    _description = "View Properties Restaurant"

    #id = fields.Integer(string='Id')
    ebusiness_id = fields.Many2one('tms.ebusiness', string='Ebusiness',index=True)
    country_id = fields.Many2one('cv.location', string='Country id',index=True)
    island_id = fields.Many2one('cv.location', string='Island id',index=True)
    county_id = fields.Many2one('cv.location', string='County id',index=True)
    parish_id = fields.Many2one('cv.location', string='Parish id',index=True)
    partner_id = fields.Many2one('res.partner', string='Partner',index=True)
    property_type_id = fields.Many2one('tms.entity.type', string='Property type',index=True)
    type_id = fields.Many2one('tms.entity.type', string='Ebusiness type',index=True)
    name_type_property = fields.Char(string='Name type property')
    name_type_ebusiness = fields.Char(string='Name type ebusiness')
    code_type_ebusiness = fields.Char(string='Code type ebusiness')
    name_property = fields.Char(string='Name Property')
    description = fields.Text(string='Description')
    island = fields.Char(string='Island')
    county = fields.Char(string='County')
    parish = fields.Char(string='Parish')
    policies = fields.Text(string='Policies')
    zone_id = fields.Many2one('cv.location', string='Zone ID',index=True)
    zone_name = fields.Char(string='Zone')
    place_id = fields.Many2one('cv.location', string='Place ID',index=True)
    place = fields.Char(string='Place')
    latitude = fields.Float(string='Latitude')
    longitude = fields.Float(string='Longitude')
    code_island = fields.Char('Code Island',index=True)
    code_county = fields.Char(string='Code County',index=True)
    code_parish = fields.Char(string='Code Parish',index=True)
    code_zone = fields.Char(string='Code Zone',index=True)
    code_place = fields.Char(string='Code Place',index=True)
    number_stars = fields.Integer(string='Number of stars')
    number_beds = fields.Integer(string='Number of beds')
    number_rooms = fields.Integer(string='Number of rooms')
    api_key = fields.Char(string='API Key',index=True)

    def init(self):
        cr = self.env.cr
        tools.drop_view_if_exists(cr, 'view_properties_restaurant')

        cr.execute("""
CREATE OR REPLACE VIEW view_properties_restaurant AS (		
SELECT prt.id,prt.ebusiness_id, prt.country_id, prt.island_id, prt.county_id, prt.parish_id, prt.partner_id,prt.property_type_id,eb.type_id
,te.name as name_type_property,te2.name as name_type_ebusiness,te2.code as code_type_ebusiness
, p.name AS name_property,prt.description
, l.name AS island, l2.name AS county, l3.name AS parish,prt.policies,prt.zone_id,l4.name as zone_name,prt.place_id
,l5.name as place,prt.latitude,prt.longitude,l.code as code_island,l2.code as code_county,l3.code as code_parish,l4.code as code_zone,l5.code as code_place
,prt.number_stars,prt.number_rooms,prt.number_beds
,prt.api_key
   FROM tms_property prt
   LEFT JOIN tms_ebusiness eb ON prt.ebusiness_id = eb.id
   LEFT JOIN tms_entity_type te ON prt.property_type_id = te.id
   LEFT JOIN tms_entity_type te2 ON eb.type_id = te2.id
   LEFT JOIN res_partner p ON prt.partner_id = p.id
   LEFT JOIN cv_location l ON prt.island_id = l.id
   LEFT JOIN cv_location l2 ON prt.county_id = l2.id
   LEFT JOIN cv_location l3 ON prt.parish_id = l3.id
   LEFT JOIN cv_location l4 ON prt.zone_id = l4.id
   LEFT JOIN cv_location l5 ON prt.place_id = l5.id
WHERE te2.code='REST'
            )""")

class ViewFares(models.Model):
    _name = 'view.fares'
    _auto = False
    _description = "View Fares"

    #id = fields.Integer('Id')
    property_id = fields.Many2one('tms.property', string='ID Property',index=True)
    name_property = fields.Char(string='Name Property')
    country_id = fields.Many2one('cv.location', string='Country id',index=True)
    island_id = fields.Many2one('cv.location', string='Island id',index=True)
    county_id = fields.Many2one('cv.location', string='County id',index=True)
    parish_id = fields.Many2one('cv.location', string='Parish id',index=True)
    island = fields.Char(string='Island')
    county = fields.Char(string='County')
    parish = fields.Char(string='Parish')
    room_type_id = fields.Many2one('product.category', string='Room type',index=True)
    name_room_type = fields.Char(string='Name room type')
    condition_id = fields.Many2one('tms.booking.condition', string='Booking condition',index=True)
    name_condition = fields.Char(string='Name condition')
    price_item_id = fields.Many2one('product.pricelist.item', string='Pricelist item',index=True)
    amount = fields.Float(string='Amount')
    max_adults = fields.Float(string='Max adults')
    max_children = fields.Float(string='Max children')
    max_occupancy = fields.Integer(string='Maximum Occupancy')
    additional_price = fields.Float('Additional Price')
    num_adults = fields.Float(string='Num adults')
    description = fields.Text(string='Description')
    property_type_id = fields.Many2one('tms.entity.type', string='Property type',index=True)
    name_type_property = fields.Char(string='Name type property')
    start_date = fields.Date(string='Start date')
    end_date = fields.Date(string='End date')
    publish_online = fields.Boolean(string='Publish Online')
    policies = fields.Text(string='Policies')
    zone_id = fields.Many2one('cv.location', string='Zone id',index=True)
    zone_name = fields.Char(string='Local/Zone')
    place_id = fields.Many2one('cv.location', string='Place ID',index=True)
    place = fields.Char(string='Place')
    latitude = fields.Float('Latitude')
    longitude = fields.Float('Longitude')
    code_island = fields.Char('Code Island',index=True)
    code_county = fields.Char(string='Code county',index=True)
    currency_symbol = fields.Char('Currency Symbol',index=True)
    pricelist_id = fields.Many2one('product.pricelist', string='Pricelist id',index=True)
    amount_euros = fields.Float(string='Amount (Euros)')
    additional_price_euros = fields.Float(string='Additional Price (Euros)')
    api_key = fields.Char(string='API Key',index=True)

    def init(self):
        cr = self.env.cr
        tools.drop_view_if_exists(cr, 'view_fares')
        cr.execute("""
CREATE OR REPLACE VIEW view_fares AS (		
SELECT i.id,v.id as property_id, v.name_property, v.country_id, v.island_id, v.county_id, v.parish_id
,v.island, v.county, v.parish, pc.id AS room_type_id
 , pc.name AS name_room_type, c.id AS condition_id, c.name AS name_condition,i.id AS price_item_id
 , i.fixed_price AS amount,i.max_adults,i.max_children,i.max_occupancy,i.additional_price, pc.num_adults, v.description,v.property_type_id
,v.name_type_property, p.start_date, p.end_date, p.publish_online,v.policies, v.zone_id,v.zone_name
 ,v.place_id,v.place,v.latitude,v.longitude,v.code_island,v.code_county
,cur.symbol as currency_symbol,i.pricelist_id,i.fixed_price_euros as amount_euros,i.additional_price_euros,v.api_key
   FROM product_pricelist_item i
   LEFT JOIN tms_booking_condition c ON c.id = i.booking_condition_id
   LEFT JOIN product_category pc ON pc.id = i.categ_id
   LEFT JOIN product_pricelist p ON p.id = i.pricelist_id
   LEFT JOIN view_properties_accomodation v ON v.id = i.property_id
   LEFT JOIN res_currency cur ON cur.id = i.currency_id
WHERE p.publish_online is true 
and p.online_pricelist is true 
and (p.day_use is null or p.day_use is false)
            )""")

        tools.drop_view_if_exists(cr, 'view_rooms')

        cr.execute("""
CREATE OR REPLACE VIEW view_rooms AS (		
 SELECT r.id,
    r.status,
    r.product_id,
    r.property_id,
    p.product_tmpl_id,
    p.isroom,
    t.list_price,
    t.name AS room_name,
    t.categ_id,
    c.name AS name_type_room,
    c.num_adults,
	c.num_children,
	c.num_rooms
   FROM tms_room r
     LEFT JOIN product_product p ON p.id = r.product_id
     LEFT JOIN product_template t ON t.id = p.product_tmpl_id
     LEFT JOIN product_category c ON t.categ_id = c.id
	 )""")
	 
        cr.execute("""
CREATE OR REPLACE FUNCTION rooms_availability(timestamp with time zone, timestamp with time zone, integer)
  RETURNS integer AS
$BODY$ declare
	v_return integer;
	v_booking RECORD ;
	v_room_id integer:=0; 
	v_counter integer:=0; 
	v_booking_state varchar;
	v_tmp integer:=0;
	v_estado varchar;
 begin

	select status into v_booking_state from tms_room r where r.id=$3;
	
	FOR v_booking IN SELECT room_id,checkin,checkout,state FROM tms_booking_line where (checkin,checkout) overlaps ( $1,$2 ) and room_id=$3 and state in ('request','confirmed','pending','hosted','checkout') LOOP
		
		v_counter:=v_counter+1;
	end loop;       

	if v_counter = 0 and v_booking_state <> 'occupied'
	then
		v_return:=1;
	else
		v_return:=0;
	end if;
	
         return v_return;
 end;$BODY$
  LANGUAGE plpgsql VOLATILE
            """)

        cr.execute("""
CREATE OR REPLACE FUNCTION rooms_availability_no_limit(timestamp with time zone, timestamp with time zone, integer, integer)
  RETURNS integer AS
$BODY$ declare
	v_return integer:=0;
	v_room RECORD ;         
	v_room2 RECORD ;         
	v_room3 RECORD ;         
	v_room_id integer:=0; 
	v_availability integer:=0;
	v_counter integer:=0; 
begin

		FOR v_room IN select v.id from view_rooms v where v.property_id=$3 and v.categ_id=$4 order by v.id LOOP
			v_room_id:=v_room.id;	
		
			select rooms_availability($1,$2,v_room_id) into v_availability from view_rooms where id=v_room_id;

			if v_availability > 0
			then
				v_return:=v_return + 1; 
			else
				v_return:=v_return; 
			end if;
		END LOOP;

		FOR v_room2 IN select count(*) as counter from tms_stop_sales ss, tms_room r where ss.room_id=r.id and ss.property_id=$3 and (ss.start_date,ss.end_date) overlaps ($1,$2) and r.room_type_id=$4 LOOP
			v_counter:=v_room2.counter;	
		
		END LOOP;

		FOR v_room3 IN select count(*) as counter from tms_stop_sales ss, tms_room r where ss.room_id=r.id and ss.property_id=$3 and (ss.start_date,ss.end_date) overlaps ($1,$2) and r.room_type_id is null LOOP
			v_counter:=v_counter + v_room3.counter;
		END LOOP;

		IF v_counter > 0 
		THEN
			v_return:=0;
		ELSE
			v_return:=v_return; 
		END IF;

        return v_return;
 end;$BODY$
  LANGUAGE plpgsql VOLATILE
            """)

        cr.execute("""
CREATE OR REPLACE FUNCTION rooms_availability_by_categ(timestamp with time zone, timestamp with time zone, integer, integer)
  RETURNS integer AS
$BODY$ declare
	v_return integer:=0;
	v_room RECORD ;         
	v_room2 RECORD ;         
	v_room3 RECORD ;         
	v_counter integer:=0; 
	v_counter2 integer:=0; 
	v_availability integer:=0;
begin

	FOR v_room IN select count(*) as counter from (select q.*,rooms_availability($1,$2,q.id) as availability 
from view_rooms q) q2 where q2.availability = 1 and q2.property_id=$3 and q2.categ_id=$4 LOOP
		v_counter:=v_room.counter;	
	
	END LOOP;

	FOR v_room2 IN select count(*) as counter from tms_stop_sales ss, tms_room r where ss.room_id=r.id and ss.property_id=$3 and (ss.start_date,ss.end_date) overlaps ($1,$2) and r.room_type_id=$4 LOOP
		v_counter2:=v_room2.counter;	
	
	END LOOP;

	FOR v_room3 IN select count(*) as counter from tms_stop_sales ss, tms_room r where ss.room_id=r.id and ss.property_id=$3 and (ss.start_date,ss.end_date) overlaps ($1,$2) and r.room_type_id is null LOOP
		v_counter2:=v_counter2 + v_room3.counter;
	END LOOP;

	IF v_counter2 > 0 
	THEN
		v_return:=0;
	ELSE
		v_return:=v_counter;
	END IF;

    return v_return;
 end;$BODY$
  LANGUAGE plpgsql VOLATILE            """)

class ViewRoomsStatus(models.Model):
    _name = 'view.rooms.status'
    _auto = False
    _description = "View Rooms Status"

    #id = fields.Integer('Id')
    room_id = fields.Many2one('tms.room', 'Room', required=True)
    property_id = fields.Many2one('tms.property', string='ID Property', index=True)
    room_type_id = fields.Many2one('product.category', string='Room type',index=True)
    status = fields.Selection([('available', 'Available'),
                               ('unvailable', 'Unavailable'),
                               ], 'Status', index=True)
    unavailable_start_date = fields.Date(string='Unavailable Start date')
    unavailable_end_date = fields.Date(string='Unavailable End date')
    stop_sale_start_date = fields.Date(string='Stop Sale Start date')
    stop_sale_end_date = fields.Date(string='Stop Sale End date')

    def init(self):
        cr = self.env.cr
        tools.drop_view_if_exists(cr, 'view_rooms_status')
        cr.execute("""
CREATE OR REPLACE VIEW view_rooms_status AS (		
select row_number() OVER (ORDER BY room_id) AS id,* from (select r.id as room_id,
	r.property_id,
	pt.name,
	r.room_type_id,
	r.status,
	r.start_date unavailable_start_date,
	r.end_date unavailable_end_date,
	ss.start_date as stop_sale_start_date,
	ss.end_date as stop_sale_end_date
	from tms_room as r
	left join tms_stop_sales as ss ON (ss.room_id=r.id and ss.property_id=r.property_id)
	left join product_product p ON (r.product_id=p.id)
	left join product_template pt ON (p.product_tmpl_id=pt.id)
	ORDER BY ss.property_id,r.room_type_id) v
	where v.status = 'unvailable' or (v.status='available' and v.stop_sale_start_date is not null)
            )""")

class view_ebusiness_accomodation(models.Model):
    _name = 'view.ebusiness.accomodation'
    _auto = False
    _description = "View Ebusiness Accomodation"

    #id = fields.Integer('Id')
    ebusiness_id = fields.Many2one('tms.ebusiness', string='Ebusiness',index=True)
    type_id = fields.Many2one('tms.entity.type', string='Ebusiness type',index=True)
    country_id = fields.Many2one('cv.location', string='Country id',index=True)
    island_id = fields.Many2one('cv.location', string='Island id',index=True)
    county_id = fields.Many2one('cv.location', string='County id',index=True)
    parish_id = fields.Many2one('cv.location', string='Parish id',index=True)
    zone_id = fields.Many2one('cv.location', string='Zone ID',index=True)
    place_id = fields.Many2one('cv.location', string='Place ID',index=True)
    name_type_ebusiness = fields.Char(string='Name type ebusiness')
    code_type_ebusiness = fields.Char(string='Code type ebusiness')
    island = fields.Char(string='Island')
    county = fields.Char(string='County')
    parish = fields.Char(string='Parish')
    zone_name = fields.Char(string='Zone')
    place = fields.Char(string='Place')
    code_island = fields.Char('Code Island',index=True)
    code_county = fields.Char(string='Code county',index=True)

    def init(self):
        cr = self.env.cr
        tools.drop_view_if_exists(cr, 'view_ebusiness_accomodation')

        cr.execute("""
CREATE OR REPLACE VIEW view_ebusiness_accomodation AS (		
SELECT eb.id,eb.id as ebusiness_id, eb.name,eb.type_id,eb.country_id, eb.island_id, eb.county_id, eb.parish_id,eb.zone_id,eb.place_id
,te.name as name_type_ebusiness,te.code as code_type_ebusiness
, l.name AS island, l2.name AS county, l3.name AS parish,l4.name as zone_name
,l5.name as place,l.code as code_island,l2.code as code_county
   FROM tms_ebusiness eb
   LEFT JOIN tms_entity_type te ON eb.type_id = te.id
   LEFT JOIN cv_location l ON eb.island_id = l.id
   LEFT JOIN cv_location l2 ON eb.county_id = l2.id
   LEFT JOIN cv_location l3 ON eb.parish_id = l3.id
   LEFT JOIN cv_location l4 ON eb.zone_id = l4.id
   LEFT JOIN cv_location l5 ON eb.place_id = l5.id
WHERE te.code='ALO'
            )""")
            

class view_ebusiness_restaurant(models.Model):
    _name = 'view.ebusiness.restaurant'
    _auto = False
    _description = "View Ebusiness Restaurants"

    #id = fields.Integer('Id')
    ebusiness_id = fields.Many2one('tms.ebusiness', string='Ebusiness',index=True)
    type_id = fields.Many2one('tms.entity.type', string='Ebusiness type',index=True)
    country_id = fields.Many2one('cv.location', string='Country id',index=True)
    island_id = fields.Many2one('cv.location', string='Island id',index=True)
    county_id = fields.Many2one('cv.location', string='County id',index=True)
    parish_id = fields.Many2one('cv.location', string='Parish id',index=True)
    zone_id = fields.Many2one('cv.location', string='Zone ID',index=True)
    place_id = fields.Many2one('cv.location', string='Place ID',index=True)
    name_type_ebusiness = fields.Char(string='Name type ebusiness')
    code_type_ebusiness = fields.Char(string='Code type ebusiness')
    island = fields.Char(string='Island')
    county = fields.Char(string='County')
    parish = fields.Char(string='Parish')
    zone_name = fields.Char(string='Zone')
    place = fields.Char(string='Place')
    code_island = fields.Char('Code Island',index=True)
    code_county = fields.Char(string='Code county',index=True)

    def init(self):
        cr = self.env.cr
        tools.drop_view_if_exists(cr, 'view_ebusiness_restaurant')

        cr.execute("""
CREATE OR REPLACE VIEW view_ebusiness_restaurant AS (		
SELECT eb.id,eb.id as ebusiness_id, eb.name,eb.type_id,eb.country_id, eb.island_id, eb.county_id, eb.parish_id,eb.zone_id,eb.place_id
,te.name as name_type_ebusiness,te.code as code_type_ebusiness
, l.name AS island, l2.name AS county, l3.name AS parish,l4.name as zone_name
,l5.name as place,l.code as code_island,l2.code as code_county
   FROM tms_ebusiness eb
   LEFT JOIN tms_entity_type te ON eb.type_id = te.id
   LEFT JOIN cv_location l ON eb.island_id = l.id
   LEFT JOIN cv_location l2 ON eb.county_id = l2.id
   LEFT JOIN cv_location l3 ON eb.parish_id = l3.id
   LEFT JOIN cv_location l4 ON eb.zone_id = l4.id
   LEFT JOIN cv_location l5 ON eb.place_id = l5.id
WHERE te.code='REST'
            )""")