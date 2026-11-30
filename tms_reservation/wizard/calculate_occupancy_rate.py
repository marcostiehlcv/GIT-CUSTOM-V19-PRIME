# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import time
import datetime
from dateutil.relativedelta import relativedelta
import math

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
from odoo.tools.misc import formatLang
import uuid

import calendar
from datetime import date
import logging
_logger = logging.getLogger(__name__)

class TMSCalculateOccupancyRate(models.TransientModel):
    _name = 'tms.calculate.occupancy.rate.wizard'
    _description = 'Calculate Occupancy Rate Wizard'

    @api.model
    def default_get(self, fields):
        res = super(TMSCalculateOccupancyRate, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id})
        return res

    property_id = fields.Many2one(
        "tms.property", "Property"
    )
    start = fields.Date(string='Start')
    end = fields.Date(string='End')
    occupancy_rate = fields.Float(string='Occupancy Rate')

    def action_calculate(self):
        _logger.info("LET'S CALCULATE OCCUPANCY RATE::::::::::::::::::::::::::::::::::::")
        for rec in self:
            record_id = rec.id
            #start_dt = datetime.datetime.strptime(rec.start,'%Y-%m-%d')
            #end_dt = datetime.datetime.strptime(rec.end,'%Y-%m-%d')
            start_dt = rec.start
            end_dt = rec.end
            property_rooms = self.env['tms.room'].search([('property_id','=',rec.property_id.id)])
            num_rooms = len(property_rooms)
            total_ocupancy_rate,total_days,final_ocuppancy_rate,reference_month = 0, 0, 0,0
            print("NUM ROOMS::::::::::::::::::::::::::: ",num_rooms)
            print("PROPERTY ID::::::::::::::::::::::::::: ",rec.property_id.id)
            while start_dt <= end_dt:
                #checkin_dt = (datetime.datetime.strptime(line_id.checkin, '%Y-%m-%d %H:%M:%S').replace(hour=15, minute=00,second=00) + datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')
                #checkout_dt = (datetime.datetime.strptime(line_id.checkout, '%Y-%m-%d %H:%M:%S').replace(hour=13, minute=00,second=00) - datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')
            
                dt_start = datetime.datetime.strftime(start_dt, "%Y-%m-%d %H:%M:%S")
                second_date = start_dt + datetime.timedelta(days=1)
                dt_second = datetime.datetime.strftime(second_date, "%Y-%m-%d %H:%M:%S")

                dt_start = datetime.datetime.strptime(dt_start, '%Y-%m-%d %H:%M:%S').replace(hour=15, minute=00,second=00).strftime('%Y-%m-%d %H:%M:%S')
                dt_second = datetime.datetime.strptime(dt_second, '%Y-%m-%d %H:%M:%S').replace(hour=13, minute=00,second=00).strftime('%Y-%m-%d %H:%M:%S')
                
                start_date_month = int(datetime.datetime.strftime(start_dt, "%m"))
                start_date_year = int(datetime.datetime.strftime(start_dt, "%Y"))
                if start_date_month != reference_month and reference_month != 0:
                    #_logger.info("TOTAL OCCUPANCY RATE 1:::::::::::::::::::::::::::::::::::: - %s"% (total_ocupancy_rate))
                    #_logger.info("TOTAL DAYS 1:::::::::::::::::::::::::::::::::::: - %s"% (total_days))
                    month_ocuppancy_rate = round(total_ocupancy_rate / (total_days * 1.0),2)
                    _logger.info("MONTH %s OCCUPANCY DAYS 1:::::::::::::::::::::::::::::::::::: - %s"% (str(reference_month),month_ocuppancy_rate))

                    property_occupancy = self.env['tms.property.occupancy.rate'].search([('property_id','=',rec.property_id.id),('year','=',start_date_year),('month','=',reference_month)],limit=1)
                    
                    if reference_month < 10:
                        month_str = '-0' + str(reference_month)
                    else:
                        month_str = '-' + str(reference_month)
                    ref_date = str(start_date_year) + month_str + '-01'
                    ref_date = datetime.datetime.strptime(ref_date, '%Y-%m-%d')
                    new_ref_date = ref_date.replace(day = calendar.monthrange(ref_date.year, ref_date.month)[1]).date()

                    if len(property_occupancy) == 0:
                        occupancy_vals = {
                            'property_id':rec.property_id.id,
                            'year':start_date_year,
                            'month':reference_month,
                            'month_string':str(reference_month),
                            'occupancy_rate':month_ocuppancy_rate,
                            'reference_date':ref_date,
                        }
                        self.env['tms.property.occupancy.rate'].sudo().create(occupancy_vals)
                    else:
                        occupancy_vals = {
                            'month_string':str(reference_month),
                            'occupancy_rate':month_ocuppancy_rate,
                            'reference_date':ref_date,
                        }
                        property_occupancy.sudo().write(occupancy_vals)
                    total_ocupancy_rate = 0
                    total_days = 0
                
                #_logger.info("DT START:::::::::::::::::::::::::::::::::::: - %s"% (dt_start))
                #_logger.info("DT SECOND:::::::::::::::::::::::::::::::::::: - %s"% (dt_second))
                num_rooms_occupied = 0
                self.env.cr.execute("select count(*) from tms_booking_line l, tms_booking b  "
                                 "where l.booking_id=b.id and (l.checkin,l.checkout) overlaps \
                                 ( timestamp %s, timestamp %s ) "
                                 "and l.state in ('request','confirmed','pending','checkout','hosted') and l.property_id=%s and b.stop_sale is not true",
                                 (dt_start, dt_second,rec.property_id.id))
                res = self.env.cr.fetchone()
                if res:
                    num_rooms_occupied = res[0]
            
                #_logger.info("ROOMS OCCUPIED:::::::::::::::::::::::::::::::::::: - %s"% (num_rooms_occupied))
                #_logger.info("NUM ROOMS:::::::::::::::::::::::::::::::::::: - %s"% (num_rooms))
                occupancy_rate = (num_rooms_occupied / (num_rooms * 1.0)) * 100
                total_ocupancy_rate += occupancy_rate
                if occupancy_rate > 0:
                    print("NUM ROOMS OCCUPIED:::::::::::::::::::::::::::: ",num_rooms_occupied)
                    print("TOTAL OCCUPANCY RATE:::::::::::::::::::::::::::: ",total_ocupancy_rate)
                    print("OCCUPANCY RATE > 0. START DAY:::::::::::::::::::::::::::: ",start_dt)
                #_logger.info("START DAY:::::::::::::::::::::::::::::::::::: - %s"% (start_dt))
                #_logger.info("OCCUPANCY RATE:::::::::::::::::::::::::::::::::::: - %s"% (occupancy_rate))
                total_days += 1
                if start_dt == end_dt:
                    #_logger.info("TOTAL OCCUPANCY RATE:::::::::::::::::::::::::::::::::::: - %s"% (total_ocupancy_rate))
                    #_logger.info("TOTAL DAYS:::::::::::::::::::::::::::::::::::: - %s"% (total_days))
                    month_ocuppancy_rate = round(total_ocupancy_rate / (total_days * 1.0),2)
                    _logger.info("MONTH %s OCCUPANCY DAYS:::::::::::::::::::::::::::::::::::: - %s"% (str(reference_month),month_ocuppancy_rate))

                    property_occupancy = self.env['tms.property.occupancy.rate'].search([('property_id','=',rec.property_id.id),('year','=',start_date_year),('month','=',start_date_month)],limit=1)

                    if start_date_month < 10:
                        month_str = '-0' + str(start_date_month)
                    else:
                        month_str = '-' + str(start_date_month)

                    ref_date = str(start_date_year) + month_str + '-01'
                    ref_date = datetime.datetime.strptime(ref_date, '%Y-%m-%d')
                    new_ref_date = ref_date.replace(day = calendar.monthrange(ref_date.year, ref_date.month)[1]).date()
                    if len(property_occupancy) == 0:
                        occupancy_vals = {
                            'property_id':rec.property_id.id,
                            'year':start_date_year,
                            'month':start_date_month,
                            'month_string':str(start_date_month),
                            'occupancy_rate':month_ocuppancy_rate,
                            'reference_date':ref_date,
                        }
                        self.env['tms.property.occupancy.rate'].sudo().create(occupancy_vals)
                    else:
                        occupancy_vals = {
                            'month_string':str(start_date_month),
                            'occupancy_rate':month_ocuppancy_rate,
                            'reference_date':ref_date,
                        }
                        property_occupancy.sudo().write(occupancy_vals)
                    
                    total_ocupancy_rate = 0
                    total_days = 0

                start_dt = start_dt + datetime.timedelta(days=1)
                reference_month = start_date_month
            #final_ocuppancy_rate = round(total_ocupancy_rate / (total_days * 1.0),2)
            #_logger.info("FINAL OCCUPANCY DAYS:::::::::::::::::::::::::::::::::::: - %s"% (final_ocuppancy_rate))
            #rec.write({'occupancy_rate':final_ocuppancy_rate})
        '''return {
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'tms.calculate.occupancy.rate.wizard',
                'type': 'ir.actions.act_window',
                'view_id' : False,
                'res_id' : record_id,
                'context': {'occupancy_rate':final_ocuppancy_rate},
                'target': 'new',
        }'''
            