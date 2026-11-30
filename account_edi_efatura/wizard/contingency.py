# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.tools.translate import _
from odoo.exceptions import ValidationError
import base64
import os

import requests
from xml.etree import ElementTree as ET
from lxml import etree

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

from pytz import timezone, UTC

class DFEContingency(models.TransientModel):
    _name = 'efatura.contingency'
    _description = 'Electronic Document Contingency delivers'

    @api.model
    def _get_default_transmission_mode(self):
        transmission_mode = self.env['efatura.domain'].search([('domain', '=', 'modo_transmissao_dfe'),('shortcut', '=', '2')], limit=1)
        if transmission_mode:
            return transmission_mode
        return self.env['efatura.domain']

    invoice_id = fields.Many2one('account.move', string='Invoice ID', copy=False)
    payment_id = fields.Many2one('account.payment', string='Payment ID', copy=False)
    transport_document_id = fields.Many2one('cv.transport.document', string='Transport Document ID', copy=False)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    dfe_transmission_mode_id = fields.Many2one('efatura.domain',string='Transmission Mode',domain=[('domain', '=', 'modo_transmissao_dfe'),('shortcut', 'in', ('2','3'))], copy=False,default=_get_default_transmission_mode)
    dfe_contingency_id = fields.Many2one('efatura.domain',string='Contingency Reason',domain=[('domain', '=', 'motivo_emissao_contingencia')], copy=False)
    dfe_contingency_description = fields.Char(string='Contingency Reason Description', copy=False)
    dfe_contingency_desc_mandatory = fields.Boolean(string='Contingency Description Mandatory', default=False, copy=False)

    @api.onchange('dfe_contingency_id')
    def _onchange_dfe_contingency_id(self):
        for rec in self:
            if rec.dfe_contingency_id:
                contingency = self.env['efatura.domain'].search([('id', '=', rec.dfe_contingency_id.id)],limit=1)
                for res in contingency:
                    if res.shortcut == '0':
                        rec.dfe_contingency_desc_mandatory = True
                    else:
                        rec.dfe_contingency_desc_mandatory = False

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

    def generate_contingency_data(self):
        event_id,repository = '',''
        if self.invoice_id:
            invoice = self.env['account.move'].browse(self.invoice_id.id)
            invoice.write({'dfe_transmission_mode_id':self.dfe_transmission_mode_id.id,'dfe_contingency_id':self.dfe_contingency_id.id,'dfe_contingency_description':self.dfe_contingency_description})
        if self.payment_id:
            payment = self.env['account.payment'].browse(self.payment_id.id)
            payment.write({'dfe_transmission_mode_id':self.dfe_transmission_mode_id.id,'dfe_contingency_id':self.dfe_contingency_id.id,'dfe_contingency_description':self.dfe_contingency_description})
        if self.transport_document_id:
            payment = self.env['cv.transport.document'].browse(self.transport_document_id.id)
            payment.write({'dfe_transmission_mode_id':self.dfe_transmission_mode_id.id,'dfe_contingency_id':self.dfe_contingency_id.id,'dfe_contingency_description':self.dfe_contingency_description})
        #raise ValidationError(_('Something went wrong!!!!'))
        return True

    def send_efatura(self):
        res = {}
        for rec in self:
            if rec.dfe_contingency_id.shortcut == '0':
                if not rec.dfe_contingency_description:
                    raise ValidationError(_('Contingency Reason Description missing!'))
                else:
                    if len(rec.dfe_contingency_description) < 10:
                        raise ValidationError(_('Contingency Reason Description Must have at least 10 characters!'))
            efatura_data = rec.generate_contingency_data()
            efatura_file = self._export_efatura(rec)
            if self.invoice_id:
                edi_documents = self.env['account.efatura.document'].search([('move_id', '=', self.invoice_id.id)])
                _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                for doc in edi_documents:
                    _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                    doc.unlink()
                vals = {
                    'move_id':self.invoice_id.id,
                    'attachment_id':efatura_file.id,
                    'state':'to_send',
                    'error':'',
                }
                new_edi_document = self.env['account.efatura.document'].create(vals)
            if self.payment_id:
                edi_documents = self.env['account.efatura.document'].search([('payment_id', '=', self.payment_id.id)])
                _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                for doc in edi_documents:
                    _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                    doc.unlink()
                vals = {
                    'payment_id':self.payment_id.id,
                    'attachment_id':efatura_file.id,
                    'state':'to_send',
                    'error':'',
                }
                new_edi_document = self.env['account.efatura.document'].create(vals)
            if self.transport_document_id:
                edi_documents = self.env['account.efatura.document'].search([('transport_document_id', '=', self.transport_document_id.id)])
                _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                for doc in edi_documents:
                    _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                    doc.unlink()
                vals = {
                    'transport_document_id':self.transport_document_id.id,
                    'attachment_id':efatura_file.id,
                    'state':'to_send',
                    'error':'',
                }
                new_edi_document = self.env['account.efatura.document'].create(vals)
            
            send_contingency = self._send_efatura_contingency()
            '''count = 1
            if send_contingency == 0:
                while count < 5 and send_contingency == 0:
                    send_contingency = self._send_efatura_contingency()
                    count += 1'''
        return res

    def _export_efatura(self, record):
        _logger.info("EXPORT EFATURA:::::::::::::::::::::::::::")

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
        
        print("INVOICE ID::::::::::::::::::::::::::::::::::: ",record.invoice_id)
        print("PAYMENT ID::::::::::::::::::::::::::::::::::: ",record.payment_id)
        print("DOCUMENT TRANSPORT ID::::::::::::::::::::::::::::::::::: ",record.transport_document_id)
        if record.invoice_id:
            template_values = {
                'record': record.invoice_id,
                'format_date': format_date,
                'format_monetary': format_monetary,
                'invoice_line_values': [],
            }

            # Tax lines.
            aggregated_taxes_details = {line.tax_line_id.id: {
                'line': line,
                'tax_amount': -line.amount_currency if line.currency_id else -line.balance,
                'tax_base_amount': 0.0,
            } for line in record.invoice_id.line_ids.filtered('tax_line_id')}

            # Invoice lines.
            for i, line in enumerate(record.invoice_id.invoice_line_ids.filtered(lambda l: l.display_type == 'product')):
                price_unit_with_discount = line.price_unit * (1 - (line.discount / 100.0))
                taxes_res = line.tax_ids.compute_all(
                    price_unit_with_discount,
                    currency=line.currency_id,
                    quantity=line.quantity,
                    product=line.product_id,
                    partner=record.invoice_id.partner_id,
                    is_refund=line.move_id.move_type in ('in_refund', 'out_refund'),
                )

                line_template_values = {
                    'line': line,
                    'index': i + 1,
                    'tax_details': [],
                    'net_price_subtotal': taxes_res['total_excluded'],
                }

                for tax_res in taxes_res['taxes']:
                    tax = self.env['account.tax'].browse(tax_res['id'])
                    line_template_values['tax_details'].append({
                        'tax': tax,
                        'tax_amount': tax_res['amount'],
                        'tax_base_amount': tax_res['base'],
                    })

                    if tax.id in aggregated_taxes_details:
                        aggregated_taxes_details[tax.id]['tax_base_amount'] += tax_res['base']

                template_values['invoice_line_values'].append(line_template_values)

            template_values['tax_details'] = list(aggregated_taxes_details.values())

            xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"
            if record.invoice_id.move_type == 'out_invoice' and not record.invoice_id.invoice_receipt:
                if record.invoice_id.debit_origin_id:
                    template = self.env.ref('account_edi_efatura.account_debit_note_efatura_export')
                else:
                    template = self.env.ref('account_edi_efatura.account_invoice_efatura_export')
            elif record.invoice_id.move_type == 'out_invoice' and record.invoice_id.invoice_receipt:
                template = self.env.ref('account_edi_efatura.account_invoice_receipt_efatura_export')
            elif record.invoice_id.move_type == 'out_receipt' and record.invoice_id.sales_receipt:
                template = self.env.ref('account_edi_efatura.account_sales_receipt_efatura_export')
            elif record.invoice_id.move_type == 'out_refund' and not record.invoice_id.is_return_note:
                template = self.env.ref('account_edi_efatura.account_credit_note_efatura_export')
            elif record.invoice_id.move_type == 'out_refund' and record.invoice_id.is_return_note:
                template = self.env.ref('account_edi_efatura.account_return_note_efatura_export')
            xml_name = '%s.xml' % (record.invoice_id.code_uid.replace('/', '_'))

            rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
            xml_content += rendered_content.encode('utf-8')                

        if record.payment_id:
            template_values = {
                'record': record.payment_id,
                'format_date': format_date,
                'format_monetary': format_monetary,
            }
            xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"

            template = self.env.ref('account_edi_efatura.account_receipt_efatura_export')
            rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
            xml_content += rendered_content.encode('utf-8')                
        
            xml_name = '%s.xml' % (record.payment_id.code_uid.replace('/', '_'))

        if record.transport_document_id:
            template_values = {
                'record': record.transport_document_id,
                'format_date': format_date,
                'format_monetary': format_monetary,
            }
            xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"

            template = self.env.ref('account_edi_efatura.account_transport_document_efatura_export')
            rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
            xml_content += rendered_content.encode('utf-8')                
        
            xml_name = '%s.xml' % (record.payment_id.code_uid.replace('/', '_'))

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('wizard','') + '/static/src/dfe/'

        '''parser = etree.XMLParser(remove_blank_text=True)
        elem = etree.XML(xml_content, parser=parser)
        print(etree.tostring(elem))
        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"
        xml_content += etree.tostring(elem)'''

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)
    
        return self.env['ir.attachment'].create({
            'name': xml_name,
            'datas': base64.encodebytes(xml_content),
            'mimetype': 'application/xml'
        })

    def _send_efatura_contingency(self):
        _logger.info("SEND EFATURA CONTINGENCY:::::::::::::::::::::::::::")
        res = {}
        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_base_req_url = current_company.dfe_base_req_url + '/dfe'
        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('wizard','') + '/static/src/dfe/'

        if self.invoice_id:
            code_uid = self.invoice_id.code_uid
        if self.payment_id:
            code_uid = self.payment_id.code_uid

        file = path + code_uid + '.xml'
        files = {'file':open(file,'rb')}
        service_response = 0
        print("FILE:::::::::::::::::::::::::::::::::::::::::::::::::::::::: ",file)
        for rec in self:
            #try:
            response = requests.post(dfe_base_req_url, verify=False, headers={'cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret},files=files)
            _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
            _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)
            _logger.info("RESPONSE CONTENT::::::::::::::::::::::::::: - %s", response.content)

            #print(response.content)
            xmlDict = {}
            root = ET.fromstring(response.content)
            _logger.info("ROOT TAG::::::::::::::::::::::::::: - %s", root.tag)
            
            if root.tag == 'Responses':
                _logger.info("IF ROOT TAG Responses::::::::::::::::::::::::::: - %s", root.tag)

                for resp in root.findall('Response'):
                    attrs = resp.get('Succeeded')
                    service_response = 1

                    efatura_content = b''
                    if rec.invoice_id:
                        for res in rec.invoice_id.efatura_document_ids:
                            efatura_content = res.efatura_content
                    if rec.payment_id:
                        for res in rec.payment_id.efatura_payment_requests_ids:
                            efatura_content = res.efatura_content

                    _logger.info("ATTRS::::::::::::::::::::::::::: - %s", attrs)
                    if attrs == 'true':
                        _logger.info("#1:::::::::::::::::::::::::::")
                        
                        try:
                            authorization_datetime = resp.find('AuthorizedDateTime').text
                            authorization_datetime = authorization_datetime.replace('T',' ')
                            authorization_datetime_list = authorization_datetime.split('.')
                            authorization_datetime = authorization_datetime_list[0]
                        except Exception:
                            authorization_datetime = False
                        if rec.invoice_id:
                            _logger.info("#2:::::::::::::::::::::::::::")
                            vals = {
                                'move_id':rec.invoice_id.id,
                                'type':'emission',
                                'state':'success',
                                'authorization_datetime':authorization_datetime,
                                'efatura_content':efatura_content,
                            }
                        if rec.payment_id:
                            _logger.info("#3:::::::::::::::::::::::::::")
                            vals = {
                                'payment_id':rec.payment_id.id,
                                'type':'emission',
                                'state':'success',
                                'authorization_datetime':authorization_datetime,
                                'efatura_content':efatura_content,
                            }
                        if rec.transport_document_id:
                            _logger.info("#3.1:::::::::::::::::::::::::::")
                            vals = {
                                'transport_document_id':rec.transport_document_id.id,
                                'type':'emission',
                                'state':'success',
                                'authorization_datetime':authorization_datetime,
                                'efatura_content':efatura_content,
                            }
                        new_edi_request = self.env['account.efatura.request'].create(vals)
                        
                    else:
                        _logger.info("#4:::::::::::::::::::::::::::")
                        for msgs in resp.findall('Messages'):
                            _logger.info("#5:::::::::::::::::::::::::::")
                            for msg in msgs.findall('Message'):
                                _logger.info("#6:::::::::::::::::::::::::::")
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

                        _logger.info("MSG CODE::::::::::::::::::::::::::: - %s",msg_code)
                        _logger.info("MSG DESCRIPTION::::::::::::::::::::::::::: - %s",msg_description)
                        
                        if 'erro 401' in msg_description:
                            raise ValidationError(_('The server returned error 401. Please, try again!'))

                        if msg_datetime:
                            msg_datetime = msg_datetime.replace('T',' ')
                            
                        if rec.invoice_id:
                            _logger.info("#7:::::::::::::::::::::::::::")
                            if msg_code == 'IUD-UK1':
                                vals = {
                                    'move_id':rec.invoice_id.id,
                                    'type':'emission',
                                    'state':'success',
                                }
                            else:
                                vals = {
                                    'move_id':rec.invoice_id.id,
                                    'type':'emission',
                                    'state':'failure',
                                    'message_source':msg_source,
                                    'message_type':msg_type,
                                    'message_datetime':msg_datetime,
                                    'message_code':msg_code,
                                    'message_description':msg_description,
                                }
                        if rec.payment_id:
                            _logger.info("#8:::::::::::::::::::::::::::")
                            if msg_code == 'IUD-UK1':
                                vals = {
                                    'payment_id':rec.payment_id.id,
                                    'type':'emission',
                                    'state':'success',
                                }
                            else:
                                vals = {
                                    'payment_id':rec.payment_id.id,
                                    'type':'emission',
                                    'state':'failure',
                                    'message_source':msg_source,
                                    'message_type':msg_type,
                                    'message_datetime':msg_datetime,
                                    'message_code':msg_code,
                                    'message_description':msg_description,
                                }
                        new_edi_request = self.env['account.efatura.request'].create(vals)
                        if rec.transport_document_id:
                            _logger.info("#8:::::::::::::::::::::::::::")
                            if msg_code == 'IUD-UK1':
                                vals = {
                                    'transport_document_id':rec.transport_document_id.id,
                                    'type':'emission',
                                    'state':'success',
                                }
                            else:
                                vals = {
                                    'transport_document_id':rec.transport_document_id.id,
                                    'type':'emission',
                                    'state':'failure',
                                    'message_source':msg_source,
                                    'message_type':msg_type,
                                    'message_datetime':msg_datetime,
                                    'message_code':msg_code,
                                    'message_description':msg_description,
                                }
                        new_edi_request = self.env['account.efatura.request'].create(vals)

            else:
                _logger.info("IF ROOT TAG NOT Responses::::::::::::::::::::::::::: - %s", root.tag)
                for resp in root.findall('Messages'):
                    #attrs = resp.get('Succeeded')
                    attrs = 'false'
                    service_response = 1

                    efatura_content = b''
                    if rec.invoice_id:
                        for res in rec.invoice_id.efatura_document_ids:
                            efatura_content = res.efatura_content
                    if rec.payment_id:
                        for res in rec.payment_id.efatura_payment_requests_ids:
                            efatura_content = res.efatura_content

                    _logger.info("#4:::::::::::::::::::::::::::")
                    _logger.info("#5:::::::::::::::::::::::::::")
                    
                    for msg in resp.findall('Message'):
                        _logger.info("#6:::::::::::::::::::::::::::")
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

                    _logger.info("MSG CODE::::::::::::::::::::::::::: - %s",msg_code)
                    _logger.info("MSG DESCRIPTION::::::::::::::::::::::::::: - %s",msg_description)
                    
                    if 'erro 401' in msg_description:
                        raise ValidationError(_('The server returned error 401. Please, try again!'))

                    if msg_datetime:
                        msg_datetime = msg_datetime.replace('T',' ')
                        
                    if rec.invoice_id:
                        _logger.info("#7:::::::::::::::::::::::::::")
                        if msg_code == 'IUD-UK1':
                            vals = {
                                'move_id':rec.invoice_id.id,
                                'type':'emission',
                                'state':'success',
                            }
                        else:
                            vals = {
                                'move_id':rec.invoice_id.id,
                                'type':'emission',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                            }
                    if rec.payment_id:
                        _logger.info("#8:::::::::::::::::::::::::::")
                        if msg_code == 'IUD-UK1':
                            vals = {
                                'payment_id':rec.payment_id.id,
                                'type':'emission',
                                'state':'success',
                            }
                        else:
                            vals = {
                                'payment_id':rec.payment_id.id,
                                'type':'emission',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                            }
                    if rec.transport_document_id:
                        _logger.info("#8:::::::::::::::::::::::::::")
                        if msg_code == 'IUD-UK1':
                            vals = {
                                'transport_document_id':rec.transport_document_id.id,
                                'type':'emission',
                                'state':'success',
                            }
                        else:
                            vals = {
                                'transport_document_id':rec.transport_document_id.id,
                                'type':'emission',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                            }
                    new_edi_request = self.env['account.efatura.request'].create(vals)
                
            '''except Exception:
                raise ValidationError(_('Something went wrong!!!!'))'''
        return service_response
