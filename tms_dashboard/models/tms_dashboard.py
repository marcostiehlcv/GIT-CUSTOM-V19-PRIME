# -*- coding: utf-8 -*-
#############################################################################
#
#############################################################################
from datetime import datetime
import calendar
from collections import OrderedDict

from odoo import models, fields, api
from odoo.tools import date_utils
from odoo.http import request

from dateutil.relativedelta import relativedelta


class TMSPropertyOccupancyRate(models.Model):
    _inherit = 'tms.property.occupancy.rate'

    @api.model
    def _get_currency(self):
        currency_array = [self.env.user.company_id.currency_id.symbol,
                          self.env.user.company_id.currency_id.position]
        return currency_array

    @api.model
    def check_user_group(self):
        """Checking user group"""
        user = self.env.user
        if user.has_group('tms_core.group_tms_hotel'):
            return True
        else:
            return False

    @api.model
    def get_occupancy_rate_tms(self, option):
        """Occupancy Rate Graph"""
        month_dict = {}
        for i in range(int(option) - 1, -1, -1):
            last_month = datetime.now() - relativedelta(months=i)
            text = format(last_month, '%B')
            month_dict[text] = 0

        print("MONTH DICT:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: ")
        print(month_dict)

        month_string = str(int(option)) + ' Months'
        self.env.cr.execute("""select extract(month from reference_date),occupancy_rate
from tms_property_occupancy_rate where reference_date between (now() - interval '%s') and now()
group by extract(month from reference_date), occupancy_rate order by extract(
month from reference_date);""" %(month_string))
        data = self.env.cr.dictfetchall()

        for rec in data:
            datetime_object = datetime.strptime(str(int(rec['date_part'])), "%m")
            month_name = datetime_object.strftime("%B")
            month_dict[month_name] = rec['occupancy_rate']

        test = {'month': list(month_dict.keys()),
                'count': list(month_dict.values())}

        print("MY TEST:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: ")
        print(test)

        return test

    @api.model
    def tms_details_user(self):
        """Cards Count and Details based on User"""
        session_user_id = self.env.uid
        year = datetime.now().strftime("%Y")
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""select sum(l.num_adults) + sum(l.num_children) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(MONTH FROM l.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM l.checkin) = Extract(Year FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        guests_value = result[0]
        if guests_value is None:
            guests_value = 0

        self.env.cr.execute("""select count(*) from tms_booking b 
where
Extract(MONTH FROM b.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM b.checkin) = Extract(Year FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        reservations_value = result[0]

        self.env.cr.execute("""select count(*) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(MONTH FROM l.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM l.checkin) = Extract(Year FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true
""" % (property_id))
        result = self.env.cr.fetchone()
        stays_value = result[0]

        self.env.cr.execute("""select sum(b.amount_total) from tms_booking b 
where
Extract(MONTH FROM b.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM b.checkin) = Extract(Year FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        revenue_value = result[0]
        if revenue_value is None:
            revenue_value = 0

        data = {
            'record_guests': guests_value,
            'record_reservations': reservations_value,
            'record_stays': stays_value,
            'record_revenue': revenue_value,
        }

        return data

    @api.model
    def tms_year(self):
        """Year TMS Dropdown Filter"""
        session_user_id = self.env.uid
        year = datetime.now().strftime("%Y")
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute(
            """select sum(l.num_adults) + sum(l.num_children) from tms_booking_line l, tms_booking b where l.booking_id=b.id and date_part('year', l.checkin)='%s' and l.property_id=%s and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (
                str(year), property_id))
        result = self.env.cr.fetchone()
        guests_value = result[0]
        if guests_value is None:
            guests_value = 0

        self.env.cr.execute(
            """select count(*) from tms_booking b where date_part('year', b.checkin)='%s' and b.property_id=%s and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (
                str(year), property_id))
        result = self.env.cr.fetchone()
        reservations_value = result[0]

        self.env.cr.execute(
            """select count(*) from tms_booking_line l, tms_booking b where l.booking_id=b.id and date_part('year', l.checkin)='%s' and l.property_id=%s and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (
                str(year), property_id))
        result = self.env.cr.fetchone()
        stays_value = result[0]

        self.env.cr.execute(
            """select sum(amount_total) from tms_booking b where date_part('year', b.checkin)='%s' and b.property_id=%s and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (
                str(year), property_id))
        result = self.env.cr.fetchone()
        revenue_value = result[0]
        if revenue_value is None:
            revenue_value = 0

        data_year = {
            'record_guests': guests_value,
            'record_reservations': reservations_value,
            'record_stays': stays_value,
            'record_revenue': revenue_value,
        }
        return data_year

    @api.model
    def tms_quarter(self):
        """Quarter TMS Dropdown Filter"""
        session_user_id = self.env.uid
        year = datetime.now().strftime("%Y")
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""select sum(l.num_adults) + sum(l.num_children) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(QUARTER FROM l.checkin) = Extract(QUARTER FROM DATE(NOW()))
AND Extract(Year FROM l.checkin) = Extract(Year FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        guests_value = result[0]
        if guests_value is None:
            guests_value = 0

        self.env.cr.execute("""select count(*) from tms_booking b 
where
Extract(QUARTER FROM b.checkin) = Extract(QUARTER FROM DATE(NOW()))
AND Extract(Year FROM b.checkin) = Extract(Year FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        reservations_value = result[0]

        self.env.cr.execute("""select count(*) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(QUARTER FROM l.checkin) = Extract(QUARTER FROM DATE(NOW()))
AND Extract(Year FROM l.checkin) = Extract(Year FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true
""" % (property_id))
        result = self.env.cr.fetchone()
        stays_value = result[0]

        self.env.cr.execute("""select sum(b.amount_total) from tms_booking b 
where
Extract(QUARTER FROM b.checkin) = Extract(QUARTER FROM DATE(NOW()))
AND Extract(Year FROM b.checkin) = Extract(Year FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        revenue_value = result[0]
        if revenue_value is None:
            revenue_value = 0

        data_quarter = {
            'record_guests': guests_value,
            'record_reservations': reservations_value,
            'record_stays': stays_value,
            'record_revenue': revenue_value,
        }
        return data_quarter

    @api.model
    def tms_month(self):
        """Month TMS Dropdown Filter"""
        session_user_id = self.env.uid
        year = datetime.now().strftime("%Y")
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""select sum(l.num_adults) + sum(l.num_children) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(MONTH FROM l.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM l.checkin) = Extract(Year FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        guests_value = result[0]
        if guests_value is None:
            guests_value = 0

        self.env.cr.execute("""select count(*) from tms_booking b 
where
Extract(MONTH FROM b.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM b.checkin) = Extract(Year FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        reservations_value = result[0]

        self.env.cr.execute("""select count(*) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(MONTH FROM l.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM l.checkin) = Extract(Year FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true
""" % (property_id))
        result = self.env.cr.fetchone()
        stays_value = result[0]

        self.env.cr.execute("""select sum(b.amount_total) from tms_booking b 
where
Extract(MONTH FROM b.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Year FROM b.checkin) = Extract(Year FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        revenue_value = result[0]
        if revenue_value is None:
            revenue_value = 0

        data_month = {
            'record_guests': guests_value,
            'record_reservations': reservations_value,
            'record_stays': stays_value,
            'record_revenue': revenue_value,
        }
        return data_month

    @api.model
    def tms_week(self):
        """Week TMS Dropdown Filter"""
        session_user_id = self.env.uid
        year = datetime.now().strftime("%Y")
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id

        self.env.cr.execute("""select sum(l.num_adults) + sum(l.num_children) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(MONTH FROM l.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Week FROM l.checkin) = Extract(Week FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        guests_value = result[0]
        if guests_value is None:
            guests_value = 0

        self.env.cr.execute("""select count(*) from tms_booking b 
where
Extract(MONTH FROM b.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Week FROM b.checkin) = Extract(Week FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        reservations_value = result[0]

        self.env.cr.execute("""select count(*) from tms_booking_line l, tms_booking b 
where l.booking_id=b.id 
AND Extract(MONTH FROM l.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Week FROM l.checkin) = Extract(Week FROM DATE(NOW()))
and l.property_id=%s 
and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true
""" % (property_id))
        result = self.env.cr.fetchone()
        stays_value = result[0]

        self.env.cr.execute("""select sum(b.amount_total) from tms_booking b 
where
Extract(MONTH FROM b.checkin) = Extract(MONTH FROM DATE(NOW()))
AND Extract(Week FROM b.checkin) = Extract(Week FROM DATE(NOW()))
and b.property_id=%s 
and b.state in ('request','confirmed','done') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()
        revenue_value = result[0]
        if revenue_value is None:
            revenue_value = 0

        data_week = {
            'record_guests': guests_value,
            'record_reservations': reservations_value,
            'record_stays': stays_value,
            'record_revenue': revenue_value,
        }
        return data_week


class TMSBooking(models.Model):
    _inherit = 'tms.booking'

    @api.model
    def get_occupancy_goal(self):
        """Occupancy Goal Gauge"""
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
                select count(*)
                from tms_booking_line tbl
                left join tms_booking b on b.id = tbl.booking_id
                where now() >= tbl.checkin and now() <= tbl.checkout and tbl.property_id = %s
                and tbl.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true
              """%(property_id))
        data = self.env.cr.fetchone()

        self.env.cr.execute("""        
                select round(avg(duration), 2) AVG_days
                from tms_booking_line tbl 
                where property_id = %s
                and tbl.state in ('request','confirmed','pending','checkout','hosted')
              """%(property_id))
        data2 = self.env.cr.fetchone()

        total_rooms = self.env['tms.room'].search_count([])

        percent = 0
        if total_rooms != 0:
            percent = (data[0] * 100 / total_rooms) / 100

        occupancy = round(percent * 100, 2)

        goals = [data[0], total_rooms, percent, occupancy, data2[0]]

        print("OCCUPANCY GOALS:::::::::::::::::::::::::::::::::: ")
        print(goals)
        return {'goals': goals}

    @api.model
    def get_booking_by_channel_pie(self):
        """Booking By Channel Pie"""
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id

        self.env.cr.execute("""
        select  
        tbct.name_original as "name",
        ROUND((count(tb.booking_channel_id)::decimal / (select count(*) from tms_booking where property_id = %s)::decimal) * 100, 0) as count
        from tms_booking tb 
        left join tms_booking_channel tbc on tbc.id = tb.booking_channel_id
        left join tms_booking_channel_type tbct on tbct.id = tbc.type_id
        where tb.property_id = %s
        and tb.state not in ('stop_sale')
        group by 1
        order by 2 desc
         """%(property_id,property_id))

        data = self.env.cr.dictfetchall()

        name = []
        for record in data:
            name.append(record.get('name'))

        count = []
        for record in data:
            count.append(record.get('count'))

        final = [count, name]
        return final

    @api.model
    def get_booking_by_typology_pie(self):
        """Booking By Typology Pie"""
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
            select  
            pc.complete_name as name , 
            ROUND((count(pc.complete_name)::decimal / (select count(*) from tms_booking_line where property_id = %s)::decimal) * 100, 0) as count
            from tms_booking_line tbl 
            left join tms_room tr on tr.id = tbl.room_id 
            left join product_category pc on pc.id = tr.room_type_id 
            where tbl.property_id = %s
            and tbl.state in ('request','confirmed','pending','checkout','hosted')
            group by pc.complete_name
            order by 2 desc
          """%(property_id,property_id))

        data = self.env.cr.dictfetchall()

        name = []
        for record in data:
            name.append(record.get('name'))

        count = []
        for record in data:
            count.append(record.get('count'))

        final = [count, name]
        return final

    @api.model
    def get_booking_by_motive_pie(self):
        """Booking By Motive Pie"""
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
            select 
            CASE 
                  WHEN tb.motive = 'recreation' THEN 'Recreation'
                  WHEN tb.motive = 'business' THEN 'Business'
                  WHEN tb.motive = 'others' THEN 'Others'
                  ELSE 'ND'
            end as "name",
            round((count(tb.motive)::decimal / (select count(*) from tms_booking where property_id = %s)::decimal) * 100,0) as count
            from tms_booking tb 
            where tb.property_id = %s
            and tb.state not in ('stop_sale')
            group by tb.motive 
            order by 2 desc
          """%(property_id,property_id))

        data = self.env.cr.dictfetchall()

        name = []
        for record in data:
            name.append(record.get('name'))

        count = []
        for record in data:
            count.append(record.get('count'))

        final = [count, name]
        return final

    @api.model
    def get_top_room_typology_revenue(self):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
            select  
            pc.complete_name as name, 
            to_char(sum(tbl.price_subtotal), '9 999 999D999'),
            REPLACE(to_char(sum(tbl.price_subtotal), '9 999 999D99'), '.', '$') as revenue_val
            from tms_booking_line tbl 
            left join tms_room tr on tr.id = tbl.room_id 
            left join product_category pc on pc.id = tr.room_type_id 
            where tbl.state not in ('request', 'pending')
            and tbl.property_id = %s
            group by pc.complete_name
            order by 2 desc
         """%(property_id))
        data1 = self.env.cr.fetchall()

        top_revenue_by_room_typology = []
        for rec in data1:
            rec_list = list(rec)
            top_revenue_by_room_typology.append(rec_list)

        return {'top_revenue_by_room_typology': top_revenue_by_room_typology}

    @api.model
    def get_top_room_condition_revenue(self):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
            select  
            tbc."name" as name, 
            to_char(sum(tbl.price_subtotal), '9 999 999D999'),
            REPLACE(to_char(sum(tbl.price_subtotal), '9 999 999D99'), '.', '$') as revenue_val
            from tms_booking_line tbl 
            left join tms_room tr on tr.id = tbl.room_id 
            left join tms_booking_condition tbc on tbc.id = tbl.booking_condition_id 
            where tbl.state not in ('request', 'pending')
            and tbl.property_id = %s
            and tbc.name is not null
            group by tbc."name"
            order by 2 desc
         """%(property_id))
        data1 = self.env.cr.fetchall()

        top_revenue_by_room_condition = []
        for rec in data1:
            rec_list = list(rec)
            top_revenue_by_room_condition.append(rec_list)

        return {'top_revenue_by_room_condition': top_revenue_by_room_condition}

    @api.model
    def get_top_pricelist_revenue(self):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
            select  
            pp.name_original as name, 
            to_char(sum(tbl.price_subtotal), '9 999 999D999'),
            REPLACE(to_char(sum(tbl.price_subtotal), '9 999 999D99'), '.', '$') as revenue_val
            from tms_booking_line tbl 
            left join tms_room tr on tr.id = tbl.room_id 
            left join product_pricelist pp on pp.id = tbl.pricelist_id 
            where tbl.state not in ('request', 'pending')
            and tbl.property_id = %s
            and pricelist_config is not true
            group by pp.name_original
            order by 2 desc
         """ %(property_id))
        data1 = self.env.cr.fetchall()

        top_revenue_by_pricelist = []
        for rec in data1:
            rec_list = list(rec)
            top_revenue_by_pricelist.append(rec_list)

        return {'top_revenue_by_pricelist': top_revenue_by_pricelist}

    @api.model
    def get_rooms_availability(self):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""
            select
            tr.name_original,
            pc.complete_name,
            (select count(*) AVG_days from tms_booking_line tbl2 where tbl2.property_id = %s and tbl2.room_id = tr.id and tbl2.state in ('request','confirmed','pending','checkout','hosted')) as num_bookings,
            (select round(avg(tbl2.duration), 2) from tms_booking_line tbl2 where tbl2.property_id = %s and tbl2.room_id = tr.id and tbl2.state in ('request','confirmed','pending','checkout','hosted')) as avg_duration,
            CASE 
                  WHEN tr.id in (select room_id from tms_booking_line where now() >= checkin and now() <=checkout and property_id = %s and state = 'stop_sale' ) THEN 'Stop sale'
                  WHEN tr.id in (select room_id from tms_booking_line where now() >= checkin and now() <=checkout and property_id = %s ) THEN 'Not available'
                  ELSE 'Available'
            end as status
            from tms_room tr 
            left join product_product pp on pp.id = tr.product_id
            left join product_template pt on pt.id = pp.product_tmpl_id 
            left join product_category pc on pc.id = tr.room_type_id
            where tr.property_id = %s
            order by 1 asc
         """%(property_id, property_id, property_id, property_id, property_id))
        data1 = self.env.cr.fetchall()

        rooms_availability = []
        for rec in data1:
            rec_list = list(rec)
            rooms_availability.append(rec_list)

        return {'rooms_availability': rooms_availability}

    @api.model
    def get_occupancy_rate_this_year(self, option):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        year = datetime.now().strftime("%Y")
        month_dict_this_year = {}
        month_dict_ytd = {}
        month_dict_last_year = {}
        month_dict_next_year = {}
        for i in range(0, 12, 1):
            month = datetime.strptime('01/01/2000', '%m/%d/%Y') + relativedelta(months=i)
            text = format(month, '%B')
            month_dict_this_year[text] = 0
            month_dict_ytd[text] = 0
            month_dict_last_year[text] = 0
            month_dict_next_year[text] = 0


        self.env.cr.execute("""      
 select  
                month_code,
                round((ytd_bookings/ ((select count(*) from tms_room tr where tr.property_id = %s) * ytd_days))::decimal * 100, 2) as ytd_percentage,
                round((bookings_months/ ((select count(*) from tms_room tr where tr.property_id = %s) * month_days))::decimal * 100, 2) as occupancy_rate
                from (
                with cte_month_data as(
                select *,(sum(month_days) over (order by month_code)) as ytd_days  from(
                select 
                extract(month from tdd.date) as month_code,
                CASE
                    WHEN extract(month from tdd.date) = '1' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '2' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '3' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '4' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '5' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '6' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '7' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '8' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '9' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '10' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '11' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                    WHEN extract(month from tdd.date) = '12' THEN date_part('days', (date_trunc('month', tdd.date::DATE) + interval '1 month - 1 day'))
                end as month_days
                from tms_date_dimension tdd
                where 
                extract(year from tdd.date) = %s
                group by 1, 2
                ) as month_data ), 
                cte_booking as(
                select
                extract (month from dd.date) as month_code,	
                count(*) as bookings_month,
                sum(count(*)) over (order by extract (month from dd.date)) ytd_bookings
                FROM tms_booking_line as bl , tms_date_dimension as dd
                where (dd.date >= bl.checkin and dd.date <= bl.checkout) and dd.calendar_year =  %s
                and bl.property_id = %s
                and bl.state in ('request','confirmed','pending','checkout','hosted')
                group by 1
                order by 1 asc 
                )
                select
                cte_md.month_code, 
                cte_md.month_days,
                cte_md.ytd_days,
                case
                WHEN cte_b.bookings_month is null THEN 0
                else cte_b.bookings_month
                end as bookings_months,
                case
                WHEN cte_b.ytd_bookings is null THEN (
                select count(*)
                FROM tms_booking_line as bl , tms_date_dimension as dd
                where (dd.date >= bl.checkin and dd.date <= bl.checkout) and dd.calendar_year =  %s
                and bl.property_id = %s
                and bl.state in ('request','confirmed','pending','checkout','hosted')
                )
                else cte_b.ytd_bookings
                end as ytd_bookings
                from cte_month_data cte_md 
                left join cte_booking cte_b on cte_md.month_code = cte_b.month_code
                order by cte_md.month_code
                ) as ytd_stats
        """%(property_id,property_id,str(year),str(year), property_id,str(year), property_id))
        data_this_year = self.env.cr.dictfetchall()
        for rec in data_this_year:
            datetime_object = datetime.strptime(str(int(rec['month_code'])), "%m")
            month_name = datetime_object.strftime("%B")
            month_dict_this_year[month_name] = rec['occupancy_rate']
            month_dict_ytd[month_name] = rec['ytd_percentage']


        self.env.cr.execute("""
            select 
            date_part, 
            round((bookings/ ((select count(*) from tms_room tr where tr.property_id = %s) * dias))::decimal * 100, 2) as occupancy_rate
            from(
	           	SELECT 
	            extract (month from dd.date),	
	            count(*) as bookings,
	            date_part('days', (date_trunc('month', dd.date::DATE) + interval '1 month - 1 day')) as dias
	            FROM tms_booking_line as bl , tms_date_dimension as dd
	            where (dd.date >= bl.checkin and dd.date <= bl.checkout) and dd.calendar_year = %s
	            and bl.property_id = %s
	            and bl.state in ('request','confirmed','pending','checkout','hosted')
	            group by 1, 3
	            order by 1 asc
            ) as month_occupancy_data
        """%(property_id,str(int(year) - 1), property_id))
        data_last_year = self.env.cr.dictfetchall()
        for rec in data_last_year:
            datetime_object = datetime.strptime(str(int(rec['date_part'])), "%m")
            month_name = datetime_object.strftime("%B")
            month_dict_last_year[month_name] = rec['occupancy_rate']

        self.env.cr.execute("""
             select 
            date_part, 
            round((bookings/ ((select count(*) from tms_room tr where tr.property_id = %s) * dias))::decimal * 100, 2) as occupancy_rate
            from(
	           	SELECT 
	            extract (month from dd.date),	
	            count(*) as bookings,
	            date_part('days', (date_trunc('month', dd.date::DATE) + interval '1 month - 1 day')) as dias
	            FROM tms_booking_line as bl , tms_date_dimension as dd
	            where (dd.date >= bl.checkin and dd.date <= bl.checkout) and dd.calendar_year = %s
	            and bl.property_id = %s
	            and bl.state in ('request','confirmed','pending','checkout','hosted')
	            group by 1, 3
	            order by 1 asc
            ) as month_occupancy_data
        """%(property_id,str(int(year) + 1), property_id))
        data_next_year = self.env.cr.dictfetchall()
        for rec in data_next_year:
            datetime_object = datetime.strptime(str(int(rec['date_part'])), "%m")
            month_name = datetime_object.strftime("%B")
            month_dict_next_year[month_name] = rec['occupancy_rate']


        print ('THIS YEAR >>>>>>>>>>>', month_dict_this_year.values())
        print ('YTD >>>>>>>>>>>', month_dict_ytd.values())

        final = {'month': list(month_dict_this_year.keys()),
                 'count_this_year': list(month_dict_this_year.values()),
                 'count_ytd': list(month_dict_ytd.values()),
                 'count_last_year': list(month_dict_last_year.values()),
                 'count_next_year': list(month_dict_next_year.values())
                 }

        return final

    @api.model
    def get_occupancy_rate_this_week(self, option):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        year = datetime.now().strftime("%Y")
        self.env.cr.execute("""
                 SELECT 
                dd.day_of_week_pt_short as date
                from tms_date_dimension as dd 
                where extract (week from now()::TIMESTAMP::DATE) = extract(week from dd.date)
                and extract (year from now()::TIMESTAMP::DATE) = extract(year from dd.date)
                order by dd.date asc
                    """)
        days_of_week = self.env.cr.dictfetchall()

        this_week_dict = {}
        last_week_dict = {}
        for rec in days_of_week:
            this_week_dict[rec['date']] = 0
            last_week_dict[rec['date']] = 0

        self.env.cr.execute("""
                SELECT 
                dd.day_of_week_pt_short as date,	
                ROUND((count(*)::decimal / (select count(*) from tms_room tr where tr.property_id = %s)::decimal) * 100, 2) as occupancy_rate
                FROM tms_booking_line as bl , tms_date_dimension as dd
                where (dd.date >= bl.checkin and dd.date <= bl.checkout) and dd.calendar_year = %s
                and bl.property_id = %s
                and extract (week from now()::TIMESTAMP::DATE) = extract(week from dd.date)
                and bl.state in ('request','confirmed','pending','checkout','hosted')
                group by 1
                order by 1 asc
            """ % (property_id,str(year), property_id))
        data_this_week = self.env.cr.dictfetchall()
        for rec in data_this_week:
            this_week_dict[rec['date']] = rec['occupancy_rate']

        self.env.cr.execute("""
                 SELECT 
                 dd.day_of_week_pt_short as date,	
                 ROUND((count(*)::decimal / (select count(*) from tms_room tr where tr.property_id = %s)::decimal) * 100, 2) as occupancy_rate
                 FROM tms_booking_line as bl , tms_date_dimension as dd
                 where (dd.date >= bl.checkin and dd.date <= bl.checkout) and dd.calendar_year = %s
                 and bl.property_id = %s
                 and extract (week from now()::TIMESTAMP::DATE) - 1 = extract(week from dd.date)
                 and bl.state in ('request','confirmed','pending','checkout','hosted')
                 group by 1
                 order by 1 asc
             """ % (property_id,str(year), property_id))
        data_last_week = self.env.cr.dictfetchall()
        for rec in data_last_week:
            last_week_dict[rec['date']] = rec['occupancy_rate']



        final = {'date': list(this_week_dict.keys()),
                 'count_this_week': list(this_week_dict.values()),
                 'count_last_week': list(last_week_dict.values())
                 }

        return final

    @api.model
    def get_occupancy_rate_this_month(self, option):
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        year = datetime.now().strftime("%Y")
        self.env.cr.execute("""
                 SELECT 
                extract(day from date) as date
                from tms_date_dimension as dd 
                where extract (month from now()::TIMESTAMP::DATE) = extract(month from dd.date)
                and extract (year from now()::TIMESTAMP::DATE) = extract(year from dd.date)
                order by dd.date asc
                    """)
        days_of_month = self.env.cr.dictfetchall()

        this_month_dict = {}
        last_year_month_dict = {}
        for rec in days_of_month:
            this_month_dict[rec['date']] = 0
            last_year_month_dict[rec['date']] = 0

        self.env.cr.execute("""
                SELECT 
                extract(day from date) as date,	
                ROUND((count(*)::decimal / ( (select count(*) from tms_room tr where tr.property_id = %s))::decimal) * 100, 2) as occupancy_rate
                FROM tms_booking_line as bl , tms_date_dimension as dd
                where (dd.date >= bl.checkin and dd.date <= bl.checkout)  
                and dd.calendar_year = %s and extract (month from now()::TIMESTAMP::DATE) = extract(month from dd.date)
                and bl.property_id = %s
                group by 1
                order by 1
            """ % (property_id,str(year), property_id))
        data_this_month = self.env.cr.dictfetchall()
        for rec in data_this_month:
            this_month_dict[rec['date']] = rec['occupancy_rate']

        self.env.cr.execute("""
                SELECT 
                extract(day from date) as date,	
                ROUND((count(*)::decimal / ( (select count(*) from tms_room tr where tr.property_id = %s))::decimal) * 100, 2) as occupancy_rate
                FROM tms_booking_line as bl , tms_date_dimension as dd
                where (dd.date >= bl.checkin and dd.date <= bl.checkout)  
                and dd.calendar_year = %s and extract (month from now()::TIMESTAMP::DATE) = extract(month from dd.date)
                and bl.property_id = %s
                group by 1
                order by 1
             """ % (property_id,str(int(year) - 1), property_id))
        data_last_year_month = self.env.cr.dictfetchall()
        for rec in data_last_year_month:
            last_year_month_dict[rec['date']] = rec['occupancy_rate']

        final = {'date': list(this_month_dict.keys()),
                 'count_this_month': list(this_month_dict.values()),
                 'count_last_year_month': list(last_year_month_dict.values())
                 }

        return final


    @api.model
    def property_stats(self):
        """Cards Count and Details based on User"""
        property_id = self.env['res.users'].browse([self.env.uid])[0].property_id.id
        self.env.cr.execute("""   
            select
            sum(l.num_adults) + sum(l.num_children)
            from tms_booking_line l
            left join tms_booking b on b.id = l.booking_id
            where  
            now() >= l.checkin and now() <=l.checkout
            and l.property_id = %s
            and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()

        guests_today = result[0]
        if guests_today is None:
            guests_today = 0

        self.env.cr.execute("""   
            select
            count(*)
            from tms_booking
            where  
            now() >= checkin and now() <= checkout
            and property_id=%s 
            and state in ('request','confirmed','done') and stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()

        bookings_today = result[0]
        if bookings_today is None:
            bookings_today = 0

        self.env.cr.execute("""   
            select
            count(*)
            from tms_booking_line l
            left join tms_booking b on b.id = l.booking_id
            where  
            now() >= l.checkin and now() <=l.checkout
            and l.property_id = %s
            and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()

        stays_today = result[0]
        if stays_today is None:
            stays_today = 0

        self.env.cr.execute("""   
            select
            count(*)
            from tms_booking_line l
            left join tms_booking b on b.id = l.booking_id
            where  
            now()::TIMESTAMP::DATE = l.checkin::TIMESTAMP::DATE
            and l.property_id = %s
            and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()

        arrivals_today = result[0]
        if arrivals_today is None:
            arrivals_today = 0

        self.env.cr.execute("""   
            select
            count(*)
            from tms_booking_line l
            left join tms_booking b on b.id = l.booking_id
            where  
            now()::TIMESTAMP::DATE = l.checkout::TIMESTAMP::DATE
            and l.property_id = %s
            and l.state in ('request','confirmed','pending','checkout','hosted') and b.stop_sale is not true""" % (property_id))
        result = self.env.cr.fetchone()

        departures_today = result[0]
        if departures_today is None:
            departures_today = 0


        data_stats = {
            'guests_today': guests_today,
            'bookings_today': bookings_today,
            'stays_today': stays_today,
            'arrivals_today': arrivals_today,
            'departures_today': departures_today,
        }
        return data_stats