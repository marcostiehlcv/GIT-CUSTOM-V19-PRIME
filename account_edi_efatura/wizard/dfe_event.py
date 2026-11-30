# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.tools.translate import _
from odoo.exceptions import ValidationError
import time
import os
from datetime import datetime
import requests
from xml.etree import ElementTree as ET

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

from pytz import timezone, UTC

class DFEEvent(models.TransientModel):
    _name = 'efatura.event'
    _description = 'Electronic Document Events'
    _order = 'create_date desc'

    @api.model
    def default_get(self, fields):
        context = self.env.context
        res = super(DFEEvent, self).default_get(fields)
        
        if 'dfe_event_type' in context:
            event_type_id = self.env.ref('account_edi_efatura.type_event_dfe_2').id
        else:
            event_type_id = self.env.ref('account_edi_efatura.type_event_dfe_1').id
        res.update({
            'dfe_event_type_id': event_type_id,
        })
        return res


    invoice_id = fields.Many2one('account.move', string='Invoice ID', copy=False)
    payment_id = fields.Many2one('account.payment', string='Payment ID', copy=False)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    dfe_event_type_id = fields.Many2one('efatura.domain',string='Event Type',domain=[('domain', '=', 'tipo_de_evento')], copy=False)
    event_id = fields.Char(string='Event ID', copy=False)
    event_issue_date = fields.Datetime(string='Event Date', copy=False)
    event_type_code = fields.Char(related='dfe_event_type_id.shortcut',string='Event Type Code',store=True)
    event_reason_description = fields.Char(string='Event Reason Description', copy=False)
    year = fields.Char(string='Year', copy=False)
    led_id = fields.Many2one('efatura.led',string='LED', copy=False)
    dfe_document_type_id = fields.Many2one('efatura.domain',string='Document Type',domain=[('domain', '=', 'tipo_documento_dfe')], copy=False)
    event_start_number = fields.Char(string='Event Start Number', copy=False)
    event_end_number = fields.Char(string='Event End Number', copy=False)
    event_type = fields.Char(compute="_compute_event_type")

    def convert_TZ_UTC(self, TZ_datetime):
        fmt = "%Y-%m-%d %H:%M:%S"
        # Current time in UTC
        now_utc = datetime.now(timezone('UTC'))
        # Convert to current user time zone
        cv_timezone = 'Atlantic/Cape_Verde'
        now_timezone = now_utc.astimezone(timezone(cv_timezone))
        UTC_OFFSET_TIMEDELTA = datetime.strptime(now_utc.strftime(fmt), fmt) - datetime.strptime(now_timezone.strftime(fmt), fmt)
        local_datetime = datetime.strptime(TZ_datetime, fmt)
        result_utc_datetime = local_datetime - UTC_OFFSET_TIMEDELTA
        return result_utc_datetime
    
    def get_event_issue_datetime(self,event_issue_date):
        fmt = "%Y-%m-%dT%H:%M:%S"
        dt_string = event_issue_date.strftime("%Y-%m-%dT%H:%M:%S")
        date_string = event_issue_date.strftime("%Y-%m-%d %H:%M:%S")
        new_date = self.convert_TZ_UTC(date_string)
        new_date_string = new_date.strftime(fmt)
        _logger.info("NEW DATE STRING::::::::::::::::::::::::::: - %s ",new_date_string)
        return new_date_string

    @api.depends('dfe_event_type_id')
    def _compute_event_type(self):
        for record in self:
            record.event_type = record.dfe_event_type_id.shortcut

    def generate_event_data(self):
        event_id,repository = '',''
        current_day = time.strftime("%d", time.localtime())
        current_month = time.strftime("%m", time.localtime())
        current_year = time.strftime("%y", time.localtime())
        current_year_full = time.strftime("%Y", time.localtime())
        current_hour = time.strftime("%H", time.localtime())
        current_minute = time.strftime("%M", time.localtime())
        current_second = time.strftime("%S", time.localtime())
        date_str = str(current_year_full) + '-' + str(current_month) + '-' + str(current_day) + ' ' + str(current_hour) + ':' + str(current_minute) + ':' + str(current_second)
        event_issue_date = datetime.strptime(date_str, DEFAULT_EFATURA_DATE_FORMAT)
        date_string = event_issue_date.strftime("%Y-%m-%d %H:%M:%S")
        _logger.info("EVENT ISSUE DATE::::::::::::::::::::::::::: - %s ",date_string)
        new_date = self.convert_TZ_UTC(date_string)
        
        id_current_day,id_current_month,id_current_year,id_current_hour,id_current_minute,id_current_second = new_date.strftime("%d"),new_date.strftime("%m"),new_date.strftime("%y"),new_date.strftime("%H"),new_date.strftime("%M"),new_date.strftime("%S")
        if self.invoice_id:
            repository = self.invoice_id.repository_pe.shortcut
        if self.payment_id:
            repository = self.payment_id.repository_pe.shortcut
        event_id = 'CV' + repository + str(id_current_year) + str(id_current_month) + str(id_current_day) + str(id_current_hour) + str(id_current_minute) + str(id_current_second) + str(self.company_id.nif)
        _logger.info("EVENT ID::::::::::::::::::::::::::: - %s ",event_id)
        #raise ValidationError(_('Something went wrong!!!!'))
        self.write({'event_id':event_id,'event_issue_date':event_issue_date})
        return True

    def generate_event_udn_data(self):
        event_id,repository = '',''
        current_day = time.strftime("%d", time.localtime())
        current_month = time.strftime("%m", time.localtime())
        current_year = time.strftime("%y", time.localtime())
        current_year_full = time.strftime("%Y", time.localtime())
        current_hour = time.strftime("%H", time.localtime())
        current_minute = time.strftime("%M", time.localtime())
        current_second = time.strftime("%S", time.localtime())
        date_str = str(current_year_full) + '-' + str(current_month) + '-' + str(current_day) + ' ' + str(current_hour) + ':' + str(current_minute) + ':' + str(current_second)
        event_issue_date = datetime.strptime(date_str, DEFAULT_EFATURA_DATE_FORMAT)
        date_string = event_issue_date.strftime("%Y-%m-%d %H:%M:%S")
        _logger.info("EVENT ISSUE DATE::::::::::::::::::::::::::: - %s ",date_string)

        new_date = self.convert_TZ_UTC(date_string)
        
        id_current_day,id_current_month,id_current_year,id_current_hour,id_current_minute,id_current_second = new_date.strftime("%d"),new_date.strftime("%m"),new_date.strftime("%y"),new_date.strftime("%H"),new_date.strftime("%M"),new_date.strftime("%S")
        #repository = '3'
        repository = self.env.company.dfe_repository_pe.shortcut

        event_id = 'CV' + repository + str(id_current_year) + str(id_current_month) + str(id_current_day) + str(id_current_hour) + str(id_current_minute) + str(id_current_second) + str(self.company_id.nif)

        self.write({'event_id':event_id,'event_issue_date':event_issue_date})
        return True


    def create_event(self):
        res = {}
        for rec in self:
            if rec.event_type_code=='FDC':
                event_data = rec.generate_event_data()
            else:
                event_data = rec.generate_event_udn_data()
                
            event_file = self._export_efatura_event(rec)
            send_event = self._send_efatura_event()
        return res

    def _export_efatura_event(self, event):
        self.ensure_one()
        # Create file content.
        template_values = {
            'record': event,
        }

        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"

        if event.event_type_code=='FDC':
            xml_content += self.env.ref('account_edi_efatura.efatura_event_export')._render(template_values)
        elif event.event_type_code=='UDN':
            xml_content += self.env.ref('account_edi_efatura.efatura_udn_event_export')._render(template_values)
        xml_name = '%s.xml' % (event.event_id.replace('/', '_'))

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('wizard','') + '/static/src/events/'

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)
    
        return True

    def _send_efatura_event(self):
        res = {}

        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_base_req_url = current_company.dfe_base_req_url + '/event'
        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('wizard','') + '/static/src/events/'
        
        file = path + self.event_id + '.xml'
        files = {'file':open(file,'rb')}
        for rec in self:
            #try:
            response = requests.post(dfe_base_req_url, verify=False, headers={ 'cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret},files=files)
            _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
            _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

            #print(response.content)
            xmlDict = {}
            root = ET.fromstring(response.content)
            for resp in root.findall('Response'):
                attrs = resp.get('Succeeded')

                if attrs == 'true':
                    #authorization_code = resp.find('AuthorizationCode').text
                    try:
                        authorization_code = resp.find('AuthorizationCode').text
                    except Exception:
                        authorization_code = ''

                    if rec.event_type_code=='FDC':
                        if rec.invoice_id:
                            vals = {
                                'move_id':rec.invoice_id.id,
                                'type':'event',
                                'state':'success',
                                'authorization_code':authorization_code,
                                'dfe_event_type_id':rec.dfe_event_type_id.id,
                            }
                        if rec.payment_id:
                            vals = {
                                'payment_id':rec.payment_id.id,
                                'type':'event',
                                'state':'success',
                                'authorization_code':authorization_code,
                                'dfe_event_type_id':rec.dfe_event_type_id.id,
                            }
                        new_edi_request = self.env['account.efatura.request'].create(vals)

                    elif rec.event_type_code=='UDN':
                        vals = {
                            'event_id':rec.event_id,
                            'event_issue_date':rec.event_issue_date,
                            'year':rec.year,
                            'led_id':rec.led_id.id,
                            'dfe_document_type_id':rec.dfe_document_type_id.id,
                            'event_start_number':rec.event_start_number,
                            'event_end_number':rec.event_end_number,
                            'state':'success',
                            'authorization_code':authorization_code,
                            'dfe_event_type_id':rec.dfe_event_type_id.id,
                            'event_reason_description':rec.event_reason_description,
                        }
                        new_edi_udn_event = self.env['account.efatura.udn.event'].create(vals)
                    
                else:
                    msg_datetime = False
                    for msgs in resp.findall('Messages'):
                        for msg in msgs.findall('Message'):
                            try:
                                msg_source = msg.find('Source').text
                            except Exception:
                                msg_source = ''
                            try:
                                msg_type = msg.find('Type').text
                            except Exception:
                                msg_type = ''
                            try:
                                msg_code = msg.find('Code').text
                            except Exception:
                                msg_code = ''
                            try:
                                msg_datetime = msg.find('DateTime').text
                            except Exception:
                                msg_datetime = False
                            try:
                                msg_description = msg.find('Description').text
                            except Exception:
                                msg_description = ''

                    if 'erro 401' in msg_description:
                        raise ValidationError(_('The server returned error 401. Please, try again!'))

                    if msg_datetime:
                        msg_datetime = msg_datetime.replace('T',' ')

                    if rec.event_type_code=='FDC':

                        if rec.invoice_id:
                            vals = {
                                'move_id':rec.invoice_id.id,
                                'type':'event',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                                'dfe_event_type_id':rec.dfe_event_type_id.id,
                            }
                        if rec.payment_id:
                            vals = {
                                'payment_id':rec.payment_id.id,
                                'type':'event',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                                'dfe_event_type_id':rec.dfe_event_type_id.id,
                            }
                        new_edi_request = self.env['account.efatura.request'].create(vals)

                    elif rec.event_type_code=='UDN':
                        vals = {
                            'event_id':rec.event_id,
                            'event_issue_date':rec.event_issue_date,
                            'year':rec.year,
                            'led_id':rec.led_id.id,
                            'dfe_document_type_id':rec.dfe_document_type_id.id,
                            'event_start_number':rec.event_start_number,
                            'event_end_number':rec.event_end_number,
                            'state':'failure',
                            'message_source':msg_source,
                            'message_type':msg_type,
                            'message_datetime':msg_datetime,
                            'message_code':msg_code,
                            'message_description':msg_description,
                            'dfe_event_type_id':rec.dfe_event_type_id.id,
                            'event_reason_description':rec.event_reason_description,
                        }
                        new_edi_udn_event = self.env['account.efatura.udn.event'].create(vals)
                    
        return True
