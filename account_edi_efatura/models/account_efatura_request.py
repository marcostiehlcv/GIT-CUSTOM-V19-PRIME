# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, _


DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d'

class AccountEfaturaRequest(models.Model):
    _name = 'account.efatura.request'
    _description = 'Electronic Document Requests'
    _order = 'create_date desc'

    # == Stored fields ==
    move_id = fields.Many2one('account.move')
    stock_picking_id = fields.Many2one('stock.picking')
    payment_id = fields.Many2one('account.payment')
    type = fields.Selection([('emission', 'Emission'), ('event', 'Event')],string='Type')
    dfe_event_type_id = fields.Many2one('efatura.domain',string='Event Type',domain=[('domain', '=', 'tipo_de_evento')], copy=False)
    state = fields.Selection([('success', 'Success'), ('failure', 'Failure')],string='Status')
    authorization_code = fields.Char(string="Authorization Code")
    authorization_datetime = fields.Datetime(string="Authorization Datetime")
    message_source = fields.Char(string="Message Source")
    message_type = fields.Char(string="Message Type")
    message_datetime = fields.Datetime(string="Message Datetime")
    message_code = fields.Char(string="Message Code")
    message_description = fields.Text(string='Message Description',help='The text of the error that happened during Electronic Invoice operation.')
    efatura_content = fields.Binary(string='Efatura Content')
    transport_document_id = fields.Many2one('cv.transport.document')

class AccountEfaturaUDNEvent(models.Model):
    _name = 'account.efatura.udn.event'
    _description = 'Efatura UDN Events'
    _order = 'create_date desc'
    _rec_name = 'event_id'

    # == Stored fields ==
    event_id = fields.Char(string='Event ID', copy=False)
    event_issue_date = fields.Datetime(string='Event Date', copy=False)
    dfe_event_type_id = fields.Many2one('efatura.domain',string='Event Type',domain=[('domain', '=', 'tipo_de_evento')], copy=False)
    state = fields.Selection([('success', 'Success'), ('failure', 'Failure')],string='Status')
    authorization_code = fields.Char(string="Authorization Code")
    authorization_datetime = fields.Datetime(string="Authorization Datetime")
    message_source = fields.Char(string="Message Source")
    message_type = fields.Char(string="Message Type")
    message_datetime = fields.Datetime(string="Message Datetime")
    message_code = fields.Char(string="Message Code")
    message_description = fields.Text(string='Message Description',help='The text of the error that happened during Electronic Invoice operation.')
    efatura_content = fields.Binary(string='Efatura Content')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    year = fields.Char(string='Year', copy=False)
    led_id = fields.Many2one('efatura.led',string='LED', copy=False)
    dfe_document_type_id = fields.Many2one('efatura.domain',string='Document Type',domain=[('domain', '=', 'tipo_documento_dfe')], copy=False)
    event_start_number = fields.Char(string='Event Start Number', copy=False)
    event_end_number = fields.Char(string='Event End Number', copy=False)
    event_reason_description = fields.Char(string='Event Reason Description', copy=False)


