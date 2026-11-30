# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, tools, _
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT, float_repr
from odoo.exceptions import UserError, AccessError, MissingError, ValidationError

from datetime import datetime, date
from lxml import etree
from PyPDF2 import PdfFileReader
import base64
from dateutil.relativedelta import relativedelta
import time
import os
from odoo.fields import Datetime, Date

import json

import requests

from xml.etree import ElementTree as ET

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

from pytz import timezone, UTC

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    dfe_receipt_type_id = fields.Many2one('efatura.domain',string='Receipt Type',domain=[('domain', '=', 'codigo_tipo_recibo_dfe')], copy=False)
    dfe_rent_asset_id = fields.Many2one('product.template',string='Asset',domain=[('categ_code', '=', 'ARENT')], copy=False)
    dfe_rent_type_contract_id = fields.Many2one('efatura.domain',string='Type of Rent Contract',domain=[('domain', '=', 'codigo_tipo_contrato_renda_dfe')], copy=False)
    dfe_rent_purpose_id = fields.Many2one('efatura.domain',string='Rent Purpose',domain=[('domain', '=', 'codigo_finalidade_renda_dfe')], copy=False)
    dfe_rent_type_id = fields.Many2one('efatura.domain',string='Type of Rent',domain=[('domain', '=', 'codigo_tipo_renda_dfe')], copy=False)
    dfe_reference_period = fields.Date(string='Reference Period', copy=False)
    efatura_document_ids = fields.One2many(
        comodel_name='account.efatura.document',
        inverse_name='payment_id')
    dfe_rent_fields_mandatory = fields.Boolean(string='Rent Fields Mandatory', default=False, copy=False)
    dfe_receipt_type_code = fields.Char(related='dfe_receipt_type_id.shortcut',string='Receipt Type Code',store=True)
    efatura_payment_requests_ids = fields.One2many(
        comodel_name='account.efatura.request',
        inverse_name='payment_id')
    payment_sent = fields.Boolean("Payment Sent?",compute='_get_payment_sent')
    dfe_payment_issue_status = fields.Selection(string='Payment Issue Status', selection=[('issued', 'Issued'), ('not_issued', 'Not Issued'),('annulled','Annulled')], compute='_get_dfe_payment_issue_status', store=True)
    journal_led_id = fields.Many2one('efatura.led',related='journal_id.dfe_led_id',string='Journal LED', index=True)
    show_online_payment_button = fields.Boolean("Show Payment Button",compute='_show_online_payment_button')
    show_cancel_payment_button = fields.Boolean("Show Cancel Button",compute='_get_show_cancel_button')
    #Inherited fields
    code_uid = fields.Char(string='IUD',related='move_id.code_uid')
    dfe_serie = fields.Char(string='DFE Serie',related='move_id.dfe_serie')
    dfe_number = fields.Char(string='DFE Number',related='move_id.dfe_number')
    dfe_invoice_date = fields.Datetime(string='DFE Number',related='move_id.dfe_invoice_date')
    repository_pe = fields.Many2one('efatura.domain',string='Repository PE',related='move_id.repository_pe')
    dfe_transmission_mode_id = fields.Many2one('efatura.domain',string='Transmission Mode',related='move_id.dfe_transmission_mode_id')
    dfe_contingency_id = fields.Many2one('efatura.domain',string='Contingency Reason',related='move_id.dfe_contingency_id')
    repository_pe = fields.Many2one('efatura.domain',string='Repository PE',related='move_id.repository_pe')

    is_old_document = fields.Boolean(string='Old Document?',related='move_id.is_old_document')
    
    dfe_contingency_description = fields.Char(string='Contingency Reason Description',related='move_id.dfe_contingency_description')
    dfe_contingency_id_mandatory = fields.Boolean(string='Contingency Mandatory',related='move_id.dfe_contingency_id_mandatory')
    dfe_contingency_desc_mandatory = fields.Boolean(string='Contingency Description Mandatory',related='move_id.dfe_contingency_desc_mandatory')
    
    @api.depends('state','dfe_payment_issue_status')
    def _get_show_cancel_button(self):
        for payment in self:
            show_cancel_button = False
            if payment.state == 'posted' and payment.dfe_payment_issue_status == 'annulled':
                show_cancel_button = True
            elif payment.state == 'draft':
                show_cancel_button = True

            if self.env.user.has_groups('base.group_system') and payment.state != 'cancel':
                show_cancel_button = True
            
            payment.show_cancel_payment_button = show_cancel_button

    def _get_most_recent_payment_request(self):
        payment_requests = self.env['account.efatura.request'].search([('payment_id', '=', rec.payment_id.id)],order='create_date desc',limit=1)
        
        for req in payment_requests:
            if req.type=='emission' and req.state=='success':
                payment_sent = True
                dfe_payment_issue_status = 'issued'
            if req.type=='event' and req.state=='success':
                payment_sent = True
                dfe_payment_issue_status = 'issued'
                if req.dfe_event_type_id.shortcut == 'FDC':
                    dfe_payment_issue_status = 'annulled'
                    annulment_status = True
            
        return result_utc_datetime

    @api.depends('efatura_payment_requests_ids')
    def _get_payment_sent(self):
        for payment in self:
            payment_sent,dfe_payment_issue_status = False,'not_issued'
            payment_requests = self.env['account.efatura.request'].search([('payment_id', '=', payment.id)],order='create_date desc',limit=1)
            for req in payment_requests:
                if req.type=='emission' and req.state=='success':
                    if dfe_payment_issue_status != 'annulled':
                        payment_sent = True
                        dfe_payment_issue_status = 'issued'
                if req.type=='event' and req.state=='success':
                    payment_sent = True
                    dfe_payment_issue_status = 'issued'
                    if req.dfe_event_type_id.shortcut == 'FDC':
                        payment_sent = False
                        dfe_payment_issue_status = 'annulled'
                            
            payment.payment_sent = payment_sent

    @api.depends('efatura_payment_requests_ids')
    def _get_dfe_payment_issue_status(self):
        for payment in self:
            dfe_payment_issue_status = 'not_issued'
            payment_requests = self.env['account.efatura.request'].search([('payment_id', '=', payment.id)],order='create_date desc',limit=1)
            for req in payment_requests:
                if req.type=='emission' and req.state=='success':
                    if dfe_payment_issue_status != 'annulled':
                        dfe_payment_issue_status = 'issued'
                if req.type=='event' and req.state=='success':
                    dfe_payment_issue_status = 'issued'
                    if req.dfe_event_type_id.shortcut == 'FDC':
                        dfe_payment_issue_status = 'annulled'
                            
            payment.dfe_payment_issue_status = dfe_payment_issue_status

    @api.depends('payment_sent','move_id.code_uid')
    def _show_online_payment_button(self):
        for payment in self:
            show_online_payment_button= False
            if not payment.move_id.code_uid and payment.move_id.state == 'posted':
                if payment.journal_id.dfe_led_id:
                    show_online_payment_button= True
            payment.show_online_payment_button = show_online_payment_button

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

    def get_invoice_time(self,dfe_invoice_date):
        dfe_invoice_date_time = ''
        date_string = dfe_invoice_date.strftime("%Y-%m-%d %H:%M:%S")
        if dfe_invoice_date:
            dfe_invoice_date_tz = self.convert_TZ_UTC(date_string)
            dfe_invoice_date_time = datetime.strftime(dfe_invoice_date_tz, "%H:%M:%S")
        return dfe_invoice_date_time

    def get_invoice_date(self,dfe_invoice_date):
        return_dfe_invoice_date = ''
        date_string = dfe_invoice_date.strftime("%Y-%m-%d %H:%M:%S")
        if dfe_invoice_date:
            dfe_invoice_date_tz = self.convert_TZ_UTC(date_string)
            return_dfe_invoice_date = datetime.strftime(dfe_invoice_date_tz, "%Y-%m-%d")
        return return_dfe_invoice_date

    def get_current_time(self):
        current_date_time = ''
        current_date = datetime.now()
        if current_date:
            date_string = current_date.strftime("%Y-%m-%d %H:%M:%S")
            current_date_tz = self.convert_TZ_UTC(date_string)
            current_date_time = datetime.strftime(current_date_tz, "%H:%M:%S")
        return current_date_time

    def format_current_date(self):
        # Format the date in the efatura standard.
        dt = datetime.now()
        date_string = dt.strftime("%Y-%m-%d %H:%M:%S")

        current_date_tz = self.convert_TZ_UTC(date_string)
        current_date = datetime.strftime(current_date_tz, "%Y-%m-%d")
        
        return current_date

    def floatToString(self,inputValue):
        return ('%.2f' % inputValue).rstrip('0').rstrip('.')
    
    def get_amount_value(self,number,currency):
        rec_number = float(number)
        return_number = self.floatToString(rec_number)
        return return_number

    def get_dfe_phone_number(self,number):
        disallowed_characters = "+._!-() "
        if number:
            for character in disallowed_characters:
                number = number.replace(character, "")
        else:
            number = False
        return number

    def get_payment_reference(self,reference):
        disallowed_characters = "+._!-() /"
        if reference:
            for character in disallowed_characters:
                reference = reference.replace(character, "")
        return reference

    def get_reference_period(self,dfe_reference_period):
        period = ''
        if dfe_reference_period:
            period = datetime.strftime(dfe_reference_period, "%Y-%m")
        return period

    def action_create_efatura(self):
        res = {}
        for rec in self:
            #if not rec.code_uid or not rec.dfe_invoice_date:
            efatura_data = rec.move_id.generate_efatura_data_offline_payments()
            _logger.info("WILL CALL EXPORT FATURA #2:::::::::::::::::::::::::::")
            attachment = self.move_id._export_efatura_receipt(rec)
            edi_documents = self.env['account.efatura.document'].search([('move_id', '=', rec.move_id.id)])
            _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
            for doc in edi_documents:
                _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                doc.unlink()
            vals = {
                'move_id':rec.move_id.id,
                'payment_id':rec.id,
                'attachment_id':attachment.id,
                'state':'to_send',
                'error':'',
            }
            new_edi_document = self.env['account.efatura.document'].create(vals)
        return res

    def mark_as_sent(self):
        for rec in self:
            vals = {
                'payment_id':rec.id,
                'type':'emission',
                'state':'success',
            }
            new_edi_request = self.env['account.efatura.request'].create(vals)

    def action_send_efatura(self):
        res = {}
        dfe_client_id = self.env.user.company_id.dfe_client_id
        dfe_client_secret = self.env.user.company_id.dfe_client_secret
        dfe_transmitter_key = self.env.user.company_id.dfe_transmitter_key
        dfe_repository_pe_code = self.env.user.company_id.dfe_repository_pe.shortcut
        dfe_base_req_url = self.env.user.company_id.dfe_base_req_url + '/dfe'

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'
        
        file = path + self.code_uid + '.xml'
        files = {'file':open(file,'rb')}
        service_response = 0
        for rec in self:
            try:
                response = requests.post(dfe_base_req_url, verify=False, headers={ 'cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret},files=files)
                _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
                _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

                #print(response.content)
                xmlDict = {}
                root = ET.fromstring(response.content)
                if root.tag == 'Responses':
                    for resp in root.findall('Response'):
                        attrs = resp.get('Succeeded')
                        service_response = 1

                        efatura_content = b''
                        for res in rec.efatura_payment_requests_ids:
                            efatura_content = res.efatura_content
                        
                        if attrs == 'true':
                            #print("DELIVERY SUCCESSFUL::::::::::::::::::::::::")
                            try:
                                authorization_datetime = resp.find('AuthorizedDateTime').text
                                authorization_datetime = authorization_datetime.replace('T',' ')
                                authorization_datetime_list = authorization_datetime.split('.')
                                authorization_datetime = authorization_datetime_list[0]
                            except Exception:
                                authorization_datetime = False
                            vals = {
                                'payment_id':rec.id,
                                'type':'emission',
                                'state':'success',
                                'authorization_datetime':authorization_datetime,
                                'efatura_content':efatura_content,
                            }
                            new_edi_request = self.env['account.efatura.request'].create(vals)
                            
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

                            if msg_code == 'IUD-UK1':
                                vals = {
                                    'payment_id':rec.id,
                                    'type':'emission',
                                    'state':'success',
                                }
                            else:
                                vals = {
                                    'payment_id':rec.id,
                                    'state':'failure',
                                    'message_source':msg_source,
                                    'message_type':msg_type,
                                    'message_code':msg_code,
                                    'message_datetime':msg_datetime,
                                    'message_description':msg_description,
                                    'efatura_content':efatura_content,
                                }
                            new_edi_request = self.env['account.efatura.request'].create(vals)
                else:
                    _logger.info("IF ROOT TAG NOT Responses::::::::::::::::::::::::::: - %s", root.tag)
                    for resp in root.findall('Messages'):
                        #attrs = resp.get('Succeeded')
                        attrs = 'false'
                        service_response = 1

                        efatura_content = b''
                        for res in rec.efatura_payment_requests_ids:
                            efatura_content = res.efatura_content
                        
                        msg_datetime = False
                        for msg in resp.findall('Message'):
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

                        if msg_code == 'IUD-UK1':
                            vals = {
                                'payment_id':rec.id,
                                'type':'emission',
                                'state':'success',
                            }
                        else:
                            vals = {
                                'payment_id':rec.id,
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_code':msg_code,
                                'message_datetime':msg_datetime,
                                'message_description':msg_description,
                                'efatura_content':efatura_content,
                            }
                        new_edi_request = self.env['account.efatura.request'].create(vals)
                    
            except Exception:
                #raise ValidationError(_('Something went wrong!!!!'))
                pass
        return service_response

    def pre_validate_payment(self,move):
        _logger.info("PRE VALIDATE PAYMENT:::::::::::::::::::::::::::")
        if not move.company_id.partner_id.location_id:
            raise ValidationError(_('Issuer location missing!'))
        if not move.company_id.partner_id.country_id:
            raise ValidationError(_('Issuer country missing!'))
        if not move.company_id.partner_id.nif or move.company_id.partner_id.nif == '0':
            raise ValidationError(_('Issuer TIN missing!'))
        if not move.company_id.partner_id.street:
            raise ValidationError(_('Issuer address missing!'))
        if not move.company_id.partner_id.email and not move.company_id.partner_id.phone and not move.company_id.partner_id.mobile:
            raise ValidationError(_('Issuer Contacts missing!'))

        if not move.partner_id.location_id:
            raise ValidationError(_('Customer location missing!'))
        if not move.partner_id.country_id:
            raise ValidationError(_('Customer country missing!'))
        if not move.partner_id.nif or move.partner_id.nif == '0':
            raise ValidationError(_('Customer TIN missing!'))
        if not move.partner_id.street:
            raise ValidationError(_('Customer address missing!'))
        if not move.partner_id.email and not move.partner_id.phone and not move.partner_id.mobile:
            raise ValidationError(_('Customer Contacts missing!'))
        if move.partner_id.country_id.code == 'CV':
            move.validate_nif_name()

        if move.partner_id.street and len(move.partner_id.street) > 100:
            raise ValidationError(_('Customer Address has more than 100 characters!'))
        if move.partner_id.phone and len(move.partner_id.phone) > 20:
            raise ValidationError(_('Customer Phone has more than 20 digits! Please, insert only one number and remove spaces and other special characters.'))
        if move.partner_id.mobile and len(move.partner_id.mobile) > 20:
            raise ValidationError(_('Customer Mobile has more than 20 digits! Please, insert only one number and remove spaces and other special characters.'))
        if move.partner_id.website and len(move.partner_id.website) > 256:
            raise ValidationError(_('Customer Website has more than 256 characters!'))

        return True

    def create_dfe_send_online(self):
        if not self.move_id.code_uid or not self.move_id.dfe_invoice_date:
            efatura_data = self.move_id.generate_efatura_data()
            self.pre_validate_payment(self.move_id)
            _logger.info("MODEL WILL CALL EXPORT RECEIPT #1:::::::::::::::::::::::::::")
            attachment = self._export_efatura_receipt(self.move_id.payment_id)
            edi_documents = self.env['account.efatura.document'].search([('payment_id', '=', self.id)])
            _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
            for doc in edi_documents:
                _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                doc.unlink()
            vals = {
                'move_id':self.move_id.id,
                'payment_id':self.id,
                'attachment_id':attachment.id,
                'state':'to_send',
                'error':'',
            }
            new_edi_document = self.env['account.efatura.document'].create(vals)
            send_efatura = self.action_send_efatura()
            count = 1

    def _export_efatura_receipt(self, payment):
        def format_date(dt):
            # Format the date in the efatura standard.
            dt = dt or datetime.now()
            return dt.strftime(DEFAULT_EFATURA_DATE_FORMAT)

        def format_monetary(number, currency):
            # Format the monetary values to avoid trailing decimals (e.g. 90.85000000000001).
            rec_number = float(number)
            test_value = rec_number.is_integer()
            if test_value:
                return int(rec_number)            
            else:
                return float_repr(number, currency.decimal_places)
                
        self.ensure_one()
        # Create file content.
        template_values = {
            'record': payment,
            'format_date': format_date,
            'format_monetary': format_monetary,
        }

        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"

        xml_content += self.env.ref('account_edi_efatura.account_receipt_efatura_export')._render(template_values)
        xml_name = '%s.xml' % (payment.code_uid.replace('/', '_'))

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)

        return self.env['ir.attachment'].create({
            'name': xml_name,
            'datas': base64.encodebytes(xml_content),
            'mimetype': 'application/xml'
        })

    def action_create_event(self):
        return {
            'name': _('Create Event'),
            'res_model': 'efatura.event',
            'view_mode': 'form',
            'context': {
                'active_model': 'account.payment',
                'active_ids': self.ids,
                'default_payment_id': self.id
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    def action_send_dfe(self):
        return {
            'name': _('Send DFE'),
            'res_model': 'efatura.contingency',
            'view_mode': 'form',
            'context': {
                'active_model': 'account.payment',
                'active_ids': self.ids,
                'default_payment_id': self.id
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

