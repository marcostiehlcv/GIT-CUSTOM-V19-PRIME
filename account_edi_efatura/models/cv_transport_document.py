from odoo import models, fields, api, _
from odoo.exceptions import UserError
from lxml import etree
import base64
import logging

_logger = logging.getLogger(__name__)

from datetime import datetime, date
import io
import os
import json

import requests

from xml.etree import ElementTree as ET

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

from pytz import timezone, UTC

def luhn_checksum(value):
    def digits_of(n):
        return [int(d) for d in str(n)]

    digits = digits_of(value)
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    checksum = 0
    checksum += sum(odd_digits)
    for d in even_digits:
        checksum += sum(digits_of(d * 2))
    return checksum % 10

def calculate_luhn(number):
    """
    Calculates digit by applying luhn algorithm to parameter number
    """
    digits = luhn_checksum(int(number) * 10)
    if digits == 0:
        return digits
    else:
        return 10 - digits

class CvTransportDocument(models.Model):
    _name = 'cv.transport.document'
    _description = 'Cabo Verde e-Fatura Transport Document'
    _order = 'issue_date desc, issue_time desc, id desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    @api.model
    def _get_default_transmission_mode(self):
        transmission_mode = self.env['efatura.domain'].search([('domain', '=', 'modo_transmissao_dfe'),('shortcut', '=', '1')], limit=1)

        if transmission_mode:
            return transmission_mode
        return self.env['efatura.domain']

    @api.model
    def _get_default_dfe_document_led(self):
        dfe_document_led = self.env['efatura.led'].search([('serie', '=', 'DTE')], limit=1)

        if dfe_document_led:
            return dfe_document_led
        return self.env['efatura.led']

    @api.model
    def _get_default_repository_pe(self):
        return self.env.company.dfe_repository_pe

    # Identification
    name = fields.Char(string='Document Number', readonly=True, copy=False)
    code_uid = fields.Char(string='Code IUD',size=45, copy=False)
    document_type_code = fields.Selection(
        [('7', 'Transport Document')],
        string='Document Type Code', default='7', required=True
    )

    # Optional relation with stock picking
    picking_id = fields.Many2one(
        'stock.picking', string='Transfer',
        ondelete='set null', copy=False,
        help='Associated transfer (optional)'
    )

    # Issuance
    issue_date = fields.Date(
        string='Issue Date',
        default=fields.Date.context_today, required=True
    )
    issue_time = fields.Char(
        string='Issue Time', required=True,
        default=lambda self: fields.Datetime.now().strftime('%H:%M:%S')
    )
    issue_mode = fields.Selection(
        [('1', 'Normal'), ('2', 'Contingency')],
        string='Issue Mode', default='1', required=True
    )

    # State
    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected')
    ], string='State', default='draft', required=True, tracking=True)

    # Entities
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company, required=True
    )
    partner_id = fields.Many2one(
        'res.partner', string='Receiver', required=True
    )
    transporter_id = fields.Many2one(
        'res.partner', string='Transport Service Provider',
        help='Transport service provider (optional)'
    )

    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True
    )
    # Lines
    line_ids = fields.One2many(
        'cv.transport.document.line', 'document_id', string='Lines'
    )

    dfe_document_date = fields.Datetime(string='DFE Date', readonly=True, index=True, copy=False)
    dfe_transmission_mode_id = fields.Many2one('efatura.domain',string='Transmission Mode',domain=[('domain', '=', 'modo_transmissao_dfe')], copy=False,default=_get_default_transmission_mode)
    repository_pe = fields.Many2one('efatura.domain',string='Repository PE',domain=[('domain', '=', 'repositorio_pe')], copy=False,default=_get_default_repository_pe)
    dfe_document_led_id = fields.Many2one('efatura.led',string='DFE Document LED', index=True, copy=False,default=_get_default_dfe_document_led)

    dfe_serie = fields.Char(string='Document Type',related='dfe_document_led_id.serie', store=True)
    dfe_number = fields.Char(string='DFE Number')
    dfe_contingency_id = fields.Many2one('efatura.domain',string='Contingency Reason',domain=[('domain', '=', 'motivo_emissao_contingencia')], copy=False)
    dfe_contingency_description = fields.Char(string='Contingency Reason Description', copy=False)
    dfe_issue_status = fields.Selection(string='Document Issue Status',selection=[('issued', 'Issued'), ('not_issued', 'Not Issued'),('annulled','Annulled')], compute='_get_dfe_issue_status', store=True)

    dfe_contingency_id_mandatory = fields.Boolean(string='Contingency Mandatory', default=False, copy=False)
    dfe_contingency_desc_mandatory = fields.Boolean(string='Contingency Description Mandatory', default=False, copy=False)
    dfe_reason_id = fields.Many2one('efatura.domain',string='Document Emission Reason',domain=[('domain', '=', 'razao_emissao_dfe')], copy=False)
    dfe_issue_reason = fields.Char(string='DFE Issue Reason',copy=False)
    is_old_document = fields.Boolean(string='Old Document?',default=False, copy=False)

    efatura_requests_ids = fields.One2many(comodel_name='account.efatura.request',inverse_name='transport_document_id')
    efatura_document_ids = fields.One2many(comodel_name='account.efatura.document',inverse_name='transport_document_id')
    history_document = fields.Boolean(string='History Document?',default=False, copy=False)

    document_sent = fields.Boolean("Document Sent?",compute='_get_document_sent')
    document_delivered = fields.Boolean("Document Delivered?",compute='_get_document_sent')
    dfe_number_int = fields.Integer(string='DFE Serie (Integer)', compute='_get_dfe_number_int', store=True)

    route_ids = fields.One2many(
        comodel_name='cv.transport.route',
        inverse_name='transport_document_id',
        string='Transport Route',
        copy=True,
    )

    route_count = fields.Integer(
        string='Route Locations',
        compute='_compute_route_count',
    )

    notes = fields.Text(string='Notes')

    receiver_type_code = fields.Selection(
        selection=[
            ('1', 'Determined receiver - taxable person'),
            ('2', 'Determined receiver - non-taxable person'),
            ('3', 'Undetermined receiver - global guide'),
        ],
        string='Receiver Type',
        default='1',
        help='Defines the type of receiver for the electronic transport document.',
    )

    transport_document_type_code = fields.Selection(
        selection=[
            ('1', 'Dispatch Guide'),
            ('2', 'Transport Guide'),
            ('3', 'Own Assets Movement Guide'),
            ('4', 'Consignment Guide'),
            ('5', 'Return Guide issued by the customer'),
        ],
        string='Transport Document Type',
        default='2',
        help='Defines the type of electronic transport document.',
    )

    @api.depends('route_ids')
    def _compute_route_count(self):
        for record in self:
            record.route_count = len(record.route_ids)
            
    @api.depends('dfe_number')
    def _get_dfe_number_int(self):
        for move in self:
            if move.dfe_number:
                move.dfe_number_int = int(move.dfe_number)


    @api.depends('efatura_requests_ids')
    def _get_document_sent(self):
        for rec in self:
            document_sent,document_delivered = False,False
            for req in rec.efatura_requests_ids:
                if req.type=='emission':
                    document_sent = True                    
                if req.type=='emission' and req.state=='success':
                    invoice_sent = True
                    document_delivered = True
                if req.type=='event' and req.state=='success':
                    document_sent = True
                    document_delivered = True
            rec.document_sent = document_sent
            rec.document_delivered = document_delivered

    @api.depends('efatura_requests_ids')
    def _get_dfe_issue_status(self):
        for rec in self:
            dfe_issue_status = 'not_issued'
            for req in rec.efatura_requests_ids:

                if req.type=='emission' and req.state=='success':
                    dfe_issue_status = 'issued'
                if req.type=='event' and req.state=='success':
                    dfe_issue_status = 'issued'
                    if req.dfe_event_type_id.shortcut == 'FDC':
                        dfe_issue_status = 'annulled'
            rec.dfe_issue_status = dfe_issue_status

    @api.onchange('dfe_transmission_mode_id')
    def _onchange_dfe_transmission_mode_id(self):
        for rec in self:
            if rec.dfe_transmission_mode_id:
                transmission_mode = self.env['efatura.domain'].search([('id', '=', rec.dfe_transmission_mode_id.id)],limit=1)
                for res in transmission_mode:
                    if res.shortcut != '1':
                        rec.dfe_contingency_id_mandatory = True
                    else:
                        rec.dfe_contingency_id_mandatory = False

    def action_send_dfe(self):
        #print("ACTION SEND DFE CONTEXT:::::::::::::::::::::::::::::::::::::::::: ")
        #print(self.env.context)
        return {
            'name': _('Send DFE'),
            'res_model': 'efatura.contingency',
            'view_mode': 'form',
            'context': {
                'active_model': 'cv.transport.document',
                'active_ids': self.ids,
                'default_transport_document_id': self.id
            },
            'target': 'new',
            'type': 'ir.actions.act_window',
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('issue_time'):
                vals['issue_time'] = fields.Datetime.now().strftime('%H:%M:%S')
            if not vals.get('name'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'cv.transport.document'
                ) or 'NEW'
        return super().create(vals_list)

    def _generate_dfe_id(self):
        """Generate the unique DFE ID according to DNRE format."""
        self.ensure_one()
        nif = (self.company_id.vat or '').replace('CV', '')
        seq = self.env['ir.sequence'].next_by_code(
            'cv.transport.document.dfe'
        ) or '0000000'
        timestamp = fields.Datetime.now().strftime('%Y%m%d%H%M%S')
        return f"CV{nif}{seq}{timestamp}"

    @api.onchange('picking_id')
    def _onchange_picking_id(self):
        """Auto-fill data from the selected picking."""
        if self.picking_id:
            self.partner_id = self.picking_id.partner_id
            self.issue_date = fields.Date.context_today(self)
            self._fill_lines_from_picking()

    def _fill_lines_from_picking(self):
        """Fill document lines from the associated stock picking moves."""
        if not self.picking_id:
            return
        self.line_ids = [(5, 0, 0)]
        lines = []
        for move in self.picking_id.move_ids:
            if move.quantity > 0:
                # Get sale order line if available (for price and discount)
                sale_line = move.sale_line_id if hasattr(move, 'sale_line_id') else False
                
                price_unit = sale_line.price_unit if sale_line else move.product_id.lst_price
                discount = sale_line.discount if sale_line else 0.0
                taxes = sale_line.tax_id if sale_line else move.product_id.taxes_id.filtered(
                    lambda t: t.type_tax_use == 'sale'
                )

                lines.append((0, 0, {
                    'product_id': move.product_id.id,
                    'emitter_identification': move.product_id.default_code or '',
                    'description': move.product_id.name,
                    'quantity': move.quantity,
                    'price_unit': price_unit,
                    'discount': discount,
                    'tax_ids': [(6, 0, taxes.ids)],
                }))
        self.line_ids = lines
        
    def action_fill_from_picking(self):
        """Button action to fill lines from picking."""
        self.ensure_one()
        if not self.picking_id:
            raise UserError(_("Please select a transfer first."))
        self._fill_lines_from_picking()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Lines filled'),
                'message': _('Lines have been filled from the transfer.'),
                'type': 'success',
            }
        }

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

    def get_document_time(self,dfe_document_date):
        dfe_document_date_time = ''
        date_string = dfe_document_date.strftime("%Y-%m-%d %H:%M:%S")
        if dfe_document_date:
            dfe_document_date_tz = self.convert_TZ_UTC(date_string)
            dfe_document_date_time = datetime.strftime(dfe_document_date_tz, "%H:%M:%S")
        return dfe_document_date_time

    def get_document_date(self,dfe_document_date):
        return_dfe_document_date = ''
        date_string = dfe_document_date.strftime("%Y-%m-%d %H:%M:%S")
        if dfe_document_date:
            dfe_document_date_tz = self.convert_TZ_UTC(date_string)
            return_dfe_document_date = datetime.strftime(dfe_document_date_tz, "%Y-%m-%d")
        return return_dfe_document_date

    def get_current_time(self):
        current_date_time = ''
        current_date = datetime.now()
        if current_date:
            date_string = current_date.strftime("%Y-%m-%d %H:%M:%S")
            current_date_tz = self.convert_TZ_UTC(date_string)
            current_date_time = datetime.strftime(current_date_tz, "%H:%M:%S")
            #current_date_time = datetime.strftime(current_date, "%H:%M:%S")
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

    def get_amount_value_with_currency(self,number,currency):
        rec_number = float(number)
        return_number = self.floatToString(rec_number) + ' ' + currency.symbol
        return return_number

    def get_amount_transport_line_price_unit(self,line_id,currency):
        price = 0.0
        transport_line = self.env['cv.transport.document.line'].sudo().browse(line_id)
        if transport_line.tax_id.price_include:
            discount_reference = 1 + (transport_line.tax_id.amount / 100)
            price = transport_line.price_unit / discount_reference
        else:
            price = transport_line.price_unit
        rec_number = float(price)
        return_number = self.floatToString(rec_number)
        return return_number

    def get_amount_transport_line_price_extension(self,line_id,currency):
        price = 0.0
        transport_line = self.env['cv.transport.document.line'].sudo().browse(line_id)
        if transport_line.tax_id.price_include:
            discount_reference = 1 + (transport_line.tax_id.amount / 100)
            price_unit = transport_line.price_unit / discount_reference
            price = transport_line.quantity * price_unit
        else:
            price_unit = transport_line.price_unit
            price = transport_line.quantity * price_unit
        rec_number = float(price)
        return_number = self.floatToString(rec_number)
        return return_number

    def get_efatura_number(self, rec_date):
        for rec in self:
            _logger.info("NEW EFATURA NUMBER ID::::::::::::::::::::::::::: - %s ",rec.id)
            document_year = datetime.strftime(rec_date, "%Y")
            return_efatura_number = ''

            query = """select dfe_number_int from cv_transport_document where company_id=%s and dfe_document_led_id=%s and dfe_number is not null and dfe_number!='' and date_part('year', issue_date) = '%s' and id!=%s order by dfe_number_int desc limit 1"""%(self.env.company.id,rec.dfe_document_led_id.id,document_year,rec.id)

            _logger.info("NUM DFE QUERY::::::::::::::::::::::::::: - %s ",query)

            self.env.cr.execute(query)
            result = self.env.cr.fetchone()

            if result and result[0]:
                _logger.info("MAX DFE NUMBER::::::::::::::::::::::::::: - %s ",result[0])
                num = str(int(result[0]) + 1)
            else:
                num = '1'

            if num:
                _logger.info("#NUM::::::::::::::::::::::::::: - %s ",num)
                return_efatura_number = num.rjust(9, '0')
            _logger.info("NEW DFE NUMBER::::::::::::::::::::::::::: - %s ",return_efatura_number)

            return return_efatura_number

    def action_send_to_dnre(self):
        for rec in self:
            if not rec.document_delivered:
                _logger.info("WILL CALL EXPORT FATURA #1:::::::::::::::::::::::::::")
                if not rec.code_uid or not rec.dfe_document_date:
                    efatura_data = self.generate_efatura_data()
                attachment = self._export_efatura(rec)
                edi_documents = self.env['account.efatura.document'].search([('transport_document_id', '=', rec.id)])
                _logger.info("LEN EDI DOCUMENTS::::::::::::::::::::::::::: - %s", len(edi_documents))
                for doc in edi_documents:
                    _logger.info("WILL DELETE DOC::::::::::::::::::::::::::: - %s", doc.id)
                    doc.unlink()
                vals = {
                    'transport_document_id':rec.id,
                    'attachment_id':attachment.id,
                    'state':'to_send',
                    'error':'',
                }
                new_edi_document = self.env['account.efatura.document'].create(vals)
                send_efatura = rec.action_send_efatura()
            rec.write({'state':'sent'})

    def action_send_efatura(self):
        _logger.info("WILL SEND EFATURA:::::::::::::::::::::::::::")
        #raise ValidationError(_('Test!!!!!!!!!!!!!!'))
        res = {}
        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_base_req_url = current_company.dfe_base_req_url + '/dfe'
        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'
        
        service_response = 0
        for rec in self:
            file = path + rec.code_uid + '.xml'
            files = {'file':open(file,'rb')}
            try:
                response = requests.post(dfe_base_req_url, verify=False, headers={ 'cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret},files=files)
                _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
                _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

                xmlDict = {}
                root = ET.fromstring(response.content)
                if root.tag == 'Responses':
                    for resp in root.findall('Response'):
                        attrs = resp.get('Succeeded')
                        service_response = 1

                        efatura_content = b''
                        for res in rec.efatura_document_ids:
                            efatura_content = res.efatura_content
                        
                        if attrs == 'true':
                            try:
                                authorization_datetime = resp.find('AuthorizedDateTime').text
                                authorization_datetime = authorization_datetime.replace('T',' ')
                                authorization_datetime_list = authorization_datetime.split('.')
                                authorization_datetime = authorization_datetime_list[0]
                            except Exception:
                                authorization_datetime = False
                            
                            vals = {
                                'transport_document_id':rec.id,
                                'type':'emission',
                                'state':'success',
                                'authorization_datetime':authorization_datetime,
                                'efatura_content':efatura_content,
                            }
                            _logger.info("WILL CREATE EFATURA REQUEST::::::::::::::::::::::::::: - #1")
                            new_edi_request = self.env['account.efatura.request'].create(vals)
                            
                        else:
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
                                    'transport_document_id':rec.id,
                                    'type':'emission',
                                    'state':'success',
                                }
                            else:
                                vals = {
                                    'transport_document_id':rec.id,
                                    'type':'emission',
                                    'state':'failure',
                                    'message_source':msg_source,
                                    'message_type':msg_type,
                                    'message_datetime':msg_datetime,
                                    'message_code':msg_code,
                                    'message_description':msg_description,
                                    'efatura_content':efatura_content,
                                }
                            _logger.info("WILL CREATE EFATURA REQUEST::::::::::::::::::::::::::: - #2")
                            new_edi_request = self.env['account.efatura.request'].create(vals)
                    
                else:
                    _logger.info("IF ROOT TAG NOT Responses::::::::::::::::::::::::::: - %s", root.tag)
                    for resp in root.findall('Messages'):
                        #attrs = resp.get('Succeeded')
                        attrs = 'false'
                        service_response = 1

                        efatura_content = b''
                        for res in rec.efatura_document_ids:
                            efatura_content = res.efatura_content
                        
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
                                'transport_document_id':rec.id,
                                'type':'emission',
                                'state':'success',
                            }
                        else:
                            vals = {
                                'transport_document_id':rec.id,
                                'type':'emission',
                                'state':'failure',
                                'message_source':msg_source,
                                'message_type':msg_type,
                                'message_datetime':msg_datetime,
                                'message_code':msg_code,
                                'message_description':msg_description,
                                'efatura_content':efatura_content,
                            }
                        _logger.info("WILL CREATE EFATURA REQUEST::::::::::::::::::::::::::: - #3")
                        new_edi_request = self.env['account.efatura.request'].create(vals)
                    
            except Exception:
                pass
        return service_response

    def generate_efatura_data(self):
        for rec in self:
            code_uid = ''
            if not rec.code_uid:
                _logger.info("MY DFE NUMBER::::::::::::::::::::::::::: - %s ",rec.dfe_number)
                # Format the date in the efatura standard.
                if not rec.history_document:
                    dt = datetime.now()
                    date_string = dt.strftime("%Y-%m-%d %H:%M:%S")
                else:
                    dt = rec.issue_date
                    cur_datetime = datetime.now()
                    cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                    cur_time = cur_date_string.split(' ')
                    date_string = dt.strftime("%Y-%m-%d") + ' ' + cur_time[1]

                current_date_tz = self.convert_TZ_UTC(date_string)
                current_date = datetime.strftime(current_date_tz, "%Y-%m-%d")
                current_day = datetime.strftime(current_date_tz, "%d")
                current_month = datetime.strftime(current_date_tz, "%m")
                current_year = datetime.strftime(current_date_tz, "%y")

                led = rec.dfe_document_led_id.code
                led = led.rjust(5, '0')
                doc_type = self.env.ref('account_edi_efatura.type_dfe_7').shortcut
                doc_type = '0' + doc_type
                num_doc = self.get_efatura_number(current_date_tz)
                dfe_number = str(int(num_doc))

                random_number = int.from_bytes(os.urandom(5), byteorder='little') % 9999999999
                new_random_number = str(random_number)
                if len(str(random_number)) < 10:
                    str_random_number = str(random_number)
                    new_random_number = str_random_number.rjust(10, '0')
                pre_code_uid = rec.repository_pe.shortcut + str(current_year) + str(current_month) + str(current_day) + str(rec.company_id.nif) + led + doc_type + num_doc + str(new_random_number)
                pre_code_uid = int(pre_code_uid)
                _logger.info("PRE CODE UID::::::::::::::::::::::::::: - %s ",pre_code_uid)
                luhn_digit = calculate_luhn(pre_code_uid)
                _logger.info("LUHN DIGIT::::::::::::::::::::::::::: - %s ",luhn_digit)
                code_uid = 'CV' + str(pre_code_uid) + str(luhn_digit)
                _logger.info("CODE UID::::::::::::::::::::::::::: - %s ",code_uid)
                rec.write({'code_uid':code_uid,'dfe_number':dfe_number})

            if not rec.dfe_document_date:
                if not rec.history_document:
                    dfe_document_date = datetime.now()
                else:
                    dt_invoice = rec.issue_date
                    cur_datetime = datetime.now()
                    cur_date_string = cur_datetime.strftime("%Y-%m-%d %H:%M:%S")
                    cur_time = cur_date_string.split(' ')
                    date_string = dt_invoice.strftime("%Y-%m-%d") + ' ' + cur_time[1]
                    dfe_document_date = datetime.strptime(date_string, '%Y-%m-%d %H:%M:%S')
                rec.write({'dfe_document_date':dfe_document_date})
        
        return True

    def _export_efatura(self, document):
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
                
        # Create file content.
        template_values = {
            'record': document,
            'format_date': format_date,
            'format_monetary': format_monetary,
        }

        xml_content = b"<?xml version='1.0' encoding='UTF-8'?>"
        template = self.env.ref('account_edi_efatura.account_transport_document_efatura_export')
        xml_name = '%s.xml' % (document.code_uid.replace('/', '_'))

        rendered_content = self.env['ir.qweb']._render(template.xml_id, template_values)
        xml_content += rendered_content.encode('utf-8')                

        path = os.path.dirname(os.path.realpath(__file__))
        path = path.replace('models','') + '/static/src/dfe/'

        with open(path+xml_name, "wb+") as f:
            f.write(xml_content)
    
        return self.env['ir.attachment'].create({
            'name': xml_name,
            'datas': base64.encodebytes(xml_content),
            'mimetype': 'application/xml'
        })

    def action_mark_as_sent(self):
        for rec in self:
            vals = {
                'transport_document_id':rec.id,
                'type':'emission',
                'state':'success',
            }
            new_edi_request = self.env['account.efatura.request'].create(vals)

    def get_dfe_phone_number(self,number):
        disallowed_characters = "+._!-() "
        if number:
            for character in disallowed_characters:
                number = number.replace(character, "")
        else:
            number = False
        return number

class CvTransportDocumentLine(models.Model):
    _name = 'cv.transport.document.line'
    _description = 'Transport Document Line'
    _order = 'sequence, id'

    document_id = fields.Many2one(
        'cv.transport.document', string='Document',
        required=True, ondelete='cascade'
    )
    sequence = fields.Integer(string='Sequence', default=10)
    line_type_code = fields.Selection(
        [('N', 'Normal'), ('I', 'Exempt'), ('E', 'Export')],
        string='Line Type Code', default='N', required=True
    )

    # Item
    product_id = fields.Many2one('product.product', string='Product')
    emitter_identification = fields.Char(
        string='Emitter Identification',
        help='Emitter identification (internal product code)'
    )
    description = fields.Char(string='Description', required=True)

    # Quantities and prices
    quantity = fields.Float(
        string='Quantity', default=1.0, required=True, digits=(16, 3)
    )
    price_unit = fields.Float(
        string='Unit Price', digits=(16, 2), required=True
    )
    discount = fields.Float(
        string='Discount (%)', digits=(16, 2), default=0.0
    )

    # Taxes
    tax_ids = fields.Many2many(
        'account.tax', string='Taxes',
        domain=[('type_tax_use', '=', 'sale')]
    )

    # Computed amounts
    price_subtotal = fields.Monetary(
        string='Subtotal', currency_field='currency_id',
        compute='_compute_amounts', store=True
    )
    price_total = fields.Monetary(
        string='Total', currency_field='currency_id',
        compute='_compute_amounts', store=True
    )
    price_tax = fields.Monetary(
        string='Tax Amount', currency_field='currency_id',
        compute='_compute_amounts', store=True
    )

    # Currency (from document)
    currency_id = fields.Many2one(
        related='document_id.currency_id',
        depends=['document_id.currency_id']
    )

    # For XML generation (mapped values)
    price = fields.Float(
        string='Price (after discount)', digits=(16, 2),
        compute='_compute_xml_values', store=True
    )
    price_extension = fields.Float(
        string='Price Extension', digits=(16, 2),
        compute='_compute_xml_values', store=True
    )
    net_total = fields.Float(
        string='Net Total', digits=(16, 2),
        compute='_compute_xml_values', store=True
    )
    tax_type_code = fields.Char(
        string='Tax Type Code',
        compute='_compute_xml_values', store=True
    )
    tax_percentage = fields.Float(
        string='Tax Percentage', digits=(5, 2),
        compute='_compute_xml_values', store=True
    )
    dfe_reason_not_settlement_tax_id = fields.Many2one('efatura.domain',string='Reasons for Non-Settlement of Tax',domain=[('domain', '=', 'motivo_nao_liquidacao_imposto')], copy=True)
    dfe_reason_not_settlement_tax_mandatory = fields.Boolean(string='Reasons for Non-Settlement of Tax',compute='_get_no_tax_reason_desc',index=True)
    
    tax_id = fields.Many2one('account.tax',string='Tax ID',compute='_get_tax_id',index=True,store=True)

    @api.depends('tax_ids')
    def _get_no_tax_reason_desc(self):
        for rec in self:
            dfe_reason_not_settlement_tax_mandatory = False
            for res in rec.tax_ids:
                if res.dfe_code_type_tax_id.shortcut == 'NA':
                    dfe_reason_not_settlement_tax_mandatory = True
            
            rec.dfe_reason_not_settlement_tax_mandatory = dfe_reason_not_settlement_tax_mandatory

    @api.depends('quantity', 'price_unit', 'discount', 'tax_ids')
    def _compute_amounts(self):
        """Compute amounts similar to account.move.line."""
        for line in self:
            # Price after discount
            price_after_discount = line.price_unit * (1 - line.discount / 100.0)
            
            # Subtotal (without taxes)
            line.price_subtotal = line.quantity * price_after_discount
            
            # Compute taxes
            if line.tax_ids:
                taxes_res = line.tax_ids.compute_all(
                    price_after_discount,
                    line.currency_id,
                    line.quantity,
                    product=line.product_id,
                    partner=line.document_id.partner_id
                )
                line.price_tax = sum(t.get('amount', 0.0) for t in taxes_res.get('taxes', []))
                line.price_total = line.price_subtotal + line.price_tax
            else:
                line.price_tax = 0.0
                line.price_total = line.price_subtotal

    @api.depends('quantity', 'price_unit', 'discount', 'tax_ids', 'price_subtotal', 'price_total')
    def _compute_xml_values(self):
        """Compute values for XML generation according to DNRE XSD."""
        for line in self:
            # Price = unit price after discount
            line.price = line.price_unit * (1 - line.discount / 100.0)
            
            # PriceExtension = subtotal without taxes
            line.price_extension = line.price_subtotal
            
            # NetTotal = total with taxes
            line.net_total = line.price_total
            
            # Tax information for XML
            if line.tax_ids:
                # Use the first tax for XML (DNRE expects single tax per line)
                first_tax = line.tax_ids[0]
                line.tax_type_code = first_tax.tax_group_id.name if first_tax.tax_group_id else 'IVA'
                line.tax_percentage = first_tax.amount
            else:
                line.tax_type_code = 'NT'
                line.tax_percentage = 0.0

    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Fill default values from product."""
        if self.product_id:
            self.description = self.product_id.name
            self.emitter_identification = self.product_id.default_code or ''
            self.price_unit = self.product_id.lst_price
            self.tax_ids = self.product_id.taxes_id.filtered(lambda t: t.type_tax_use == 'sale')
                        
    @api.depends('tax_ids')
    def _get_tax_id(self):
        for rec in self:
            tax_id = False
            if rec.tax_ids:
                for res in rec.tax_ids:
                    tax_id = res.id
            
            rec.tax_id = tax_id


class CvTransportRoute(models.Model):
    _name = 'cv.transport.route'
    _description = 'Transport Route Location'
    _order = 'sequence, id'

    transport_document_id = fields.Many2one(
        comodel_name='cv.transport.document',
        string='Transport Document',
        required=True,
        ondelete='cascade',
        index=True,
    )

    sequence = fields.Integer(
        string='Sequence',
        default=10,
        required=True,
    )

    location_type = fields.Selection(
        selection=[
            ('loading', 'Loading'),
            ('intermediate', 'Intermediate'),
            ('unloading', 'Unloading'),
        ],
        string='Location Type',
        compute='_compute_location_type',
        store=True,
    )

    partner_id = fields.Many2one(
        comodel_name='res.partner',
        string='Location Partner',
        help='Partner associated with this transport location.',
    )

    address_name = fields.Char(
        string='Address Name',
    )

    country_id = fields.Many2one(
        comodel_name='res.country',
        string='Country',
        default=lambda self: self.env.company.country_id,
    )

    state_id = fields.Many2one(
        comodel_name='res.country.state',
        string='State',
    )

    city = fields.Char(
        string='City',
    )

    region = fields.Char(
        string='Region',
    )

    street = fields.Char(
        string='Street',
    )

    street_detail = fields.Char(
        string='Street Detail',
    )

    building_name = fields.Char(
        string='Building Name',
    )

    building_number = fields.Char(
        string='Building Number',
    )

    building_floor = fields.Char(
        string='Building Floor',
    )

    postal_code = fields.Char(
        string='Postal Code',
    )

    address_detail = fields.Char(
        string='Address Detail',
    )

    address_code = fields.Char(
        string='Address Code',
        help='Address code assigned by the e-Fatura platform, when applicable.',
    )

    start_datetime = fields.Datetime(
        string='Start Date/Time',
        required=True,
    )

    end_datetime = fields.Datetime(
        string='End Date/Time',
    )

    transport_mode_code = fields.Selection(
        selection=[
            ('0', 'Not Specified'),
            ('1', 'Maritime'),
            ('2', 'Rail'),
            ('3', 'Road'),
            ('4', 'Air'),
            ('5', 'Postal'),
            ('6', 'Multimodal'),
            ('7', 'Fixed Installations'),
            ('8', 'Inland Waterway'),
        ],
        string='Transport Mode',
        required=True,
        default='3',
    )

    vehicle_registration_code = fields.Char(
        string='Vehicle Registration',
        help='Vehicle registration number used for the transport.',
    )

    notes = fields.Text(
        string='Notes',
    )

    @api.depends('sequence', 'transport_document_id')
    def _compute_location_type(self):
        for record in self:
            if not record.transport_document_id:
                record.location_type = False
                continue

            routes = record.transport_document_id.route_ids.sorted(
                key=lambda r: (r.sequence, r.id)
            )

            if not routes:
                record.location_type = False
                continue

            if record == routes[0]:
                record.location_type = 'loading'
            elif record == routes[-1]:
                record.location_type = 'unloading'
            else:
                record.location_type = 'intermediate'

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        for record in self:
            if not record.partner_id:
                continue

            partner = record.partner_id

            record.address_name = partner.name
            record.country_id = partner.country_id
            record.state_id = partner.state_id
            record.city = partner.city
            record.street = partner.street
            record.postal_code = partner.zip

    @api.constrains('start_datetime', 'end_datetime')
    def _check_datetime(self):
        for record in self:
            if (
                record.start_datetime
                and record.end_datetime
                and record.end_datetime < record.start_datetime
            ):
                raise ValidationError(
                    'The end date/time cannot be earlier than the start date/time.'
                )            