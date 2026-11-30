# -*- coding: utf-8 -*-
import math
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
import time
import datetime
from dateutil.relativedelta import relativedelta
from datetime import date
import uuid
import functools

from functools import partial
from itertools import groupby
from odoo.tools.misc import formatLang, format_date, get_lang
import logging
_logger = logging.getLogger(__name__)

class TMSBookingCondition(models.Model):
    _name = 'tms.booking.condition'
    _description = "Booking Condition"

    name = fields.Char(string='Name', required=True,index=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company,index=True)
    description = fields.Text(string='Description')
    property_id = fields.Many2one('tms.property', string='Property', required=True)
    has_default_property = fields.Boolean('Has Default Property', help="True, if User creating Booking group has related Property.")
    type_code = fields.Char(related="property_id.type_id.code", string='Ebusiness Type Code',store=True)

    @api.model
    def default_get(self, fields):
        res = super(TMSBookingCondition, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id, 'has_default_property': True})
        return res

class TMSBooking(models.Model):
    _name = 'tms.booking'
    _description = "Booking"
    _rec_name = "reservation_no"
    _order = "booking_date desc,reservation_no desc"
    _inherit = 'mail.thread'

    @api.model
    def default_get(self, fields):
        res = super(TMSBooking, self).default_get(fields)
        context = self.env.context
        #print("CONTEXT::::::::::::::::::::::::::::::::::::::")
        #print(context)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id, 'has_default_property': True})
        history_booking = False
        if 'default_history_booking' in context:
            history_booking = True
        res.update({'history_booking':history_booking})
                
        return res

    @api.depends('num_adults','num_children')
    def _get_num_guests(self):
        num_adults,num_children = 0,0
        for booking in self:
            num_adults  = booking.num_adults
            num_children  = booking.num_children
            booking.num_guests = num_adults + num_children

    @api.depends('booking_line')
    def _get_booking_data(self):
        for booking in self:
            guests,emails = [],[]
            num_adults, num_children, num_rooms, duration = 0, 0, 0, 0
            checkin, checkout = False, False
            count = 0
            for line in booking.booking_line:
                num_adults += line.num_adults
                num_children += line.num_children
                num_rooms += line.room_id and 1 or 0
                #duration += line.duration
                for guest in line.guest_ids:
                    if guest.name:
                        guests.append(guest.name)
                    if guest.email:
                        emails.append(guest.email)
            result = ' | '.join(guests)
            result2 = ' | '.join(emails)
            booking.guest_names = result
            booking.guest_emails = result2

            booking.num_adults = num_adults
            booking.num_children = num_children
            booking.num_rooms = num_rooms
            #booking.duration = duration

    @api.depends('checkin','checkout')
    def _get_kanban_data(self):
        for booking in self:
            kanban_checkin_day,kanban_checkin_month_year,kanban_checkout_day,kanban_checkout_month_year = '','','',''
            if booking.checkin:
                kanban_checkin_day = booking.checkin.strftime('%d')
                kanban_checkin_month_year = booking.checkin.strftime('%b') + ' ' + booking.checkin.strftime('%Y')

            if booking.checkout:
                kanban_checkout_day = booking.checkout.strftime('%d')
                kanban_checkout_month_year = booking.checkout.strftime('%b') + ' ' + booking.checkout.strftime('%Y')

            booking.kanban_checkin_day = kanban_checkin_day
            booking.kanban_checkin_month_year = kanban_checkin_month_year
            booking.kanban_checkout_day = kanban_checkout_day
            booking.kanban_checkout_month_year = kanban_checkout_month_year

    @api.depends('noshow_token')
    def _compute_noshow_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        for booking in self:
            url = base_url + '/noshow/' + str(booking.id) + '/' + booking.noshow_token
            booking.noshow_url = url

    @api.depends('booking_line')
    def _pricelist_currency(self):
        currency_symbol,currency_id = '',False
        for booking in self:
            for line in booking.booking_line:
                currency_symbol = line.pricelist_item_id.pricelist_id.currency_id.symbol
                currency_id = line.pricelist_item_id.pricelist_id.currency_id.id
            booking.currency_symbol = currency_symbol
            booking.currency_id = currency_id

    @api.depends('checkin')
    def _get_checkin_date_format(self):
        for booking in self:
            checkin_date = False
            if booking.checkin:
                checkin_date = booking.checkin.date()
            booking.date_checkin  = checkin_date

    @api.depends('checkout')
    def _get_checkout_date_format(self):
        for booking in self:
            checkout_date = False
            if booking.checkout:
                checkout_date = booking.checkout.date()
            booking.date_checkout  = checkout_date

    @api.depends('booking_date')
    def _get_booking_date_format(self):
        for booking in self:
            booking.date_booking  = booking.booking_date.date()

    @api.depends('booking_line.price_total')
    def _amount_all(self):
        """
        Compute the total amounts of the Booking.
        """
        for rec in self:
            amount_untaxed = amount_tax = 0.0
            for line in rec.booking_line:
                amount_untaxed += line.price_subtotal + line.tourist_tax_total
                amount_tax += line.price_tax
            rec.update({
                'amount_untaxed': amount_untaxed,
                'amount_tax': amount_tax,
                'amount_total': amount_untaxed + amount_tax,
            })

    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    property_id = fields.Many2one(
        "tms.property", "Property", required=True, ondelete="restrict"
    )
    customer_id= fields.Many2one('res.partner', 'Customer Name',required=True, readonly=True,index=True)
    reservation_no = fields.Char('Reservation No', size=64, readonly=False)
    state = fields.Selection([('request','Request'),('pending', 'Pending'),
                              ('confirmed', 'Confirmed'),
                              ('no_show', 'No Show'),
                              ('cancelled', 'Cancelled'),
                              ('done', 'Closed'),
                              ('stop_sale', 'Stop Sale'),
                              ], 'State', default='request')
    booking_date = fields.Datetime('Booking Date', required=True, readonly=True,
                                 default=(lambda *a:
                                          time.strftime
                                          (DEFAULT_SERVER_DATETIME_FORMAT)))
    checkin = fields.Datetime(string='Start')
    checkout = fields.Datetime(string='End')
    #duration = fields.Integer(string='Duration', compute='_get_booking_data', store=True)
    duration = fields.Integer(string='Duration')
    num_rooms = fields.Integer(string='Number of rooms', compute='_get_booking_data', store=True)
    num_adults = fields.Integer(string='Number of adults', compute='_get_booking_data', store=True)
    num_children = fields.Integer(string='Number of children', compute='_get_booking_data', store=True)
    num_extra_bed = fields.Integer(string='Number of extra beds')
    description = fields.Text(string='Description')
    #total_amount = fields.Float(string='Total Amount', compute='_get_total_amount', store=True)
    amount_untaxed = fields.Monetary(string='Untaxed Amount', store=True, readonly=True, compute='_amount_all', tracking=5)
    amount_by_group = fields.Binary(string="Tax amount by group", compute='_amount_by_group', help="type: [(name, amount, base, formated amount, formated base)]")
    amount_tax = fields.Monetary(string='Taxes', store=True, readonly=True, compute='_amount_all')
    amount_total = fields.Monetary(string='Total', store=True, readonly=True, compute='_amount_all', tracking=4)    
    booking_line = fields.One2many('tms.booking.line', 'booking_id', string="Booking Line")
    folio_line = fields.One2many('tms.booking.folio', 'booking_id', string="Folio Line")
    invoice_line = fields.One2many('account.move', 'booking_id', string="Invoice Line")
    day_use = fields.Boolean(string='Day Use',default=False)
    guest_names = fields.Char(compute="_get_booking_data", string="Guests", store=True)
    guest_emails = fields.Char(compute="_get_booking_data", string="Guest Emails", store=True)
    num_guests = fields.Integer(string='Number of guests', compute='_get_num_guests', store=True)
    has_default_property = fields.Boolean('Has Default Property', help="True, if User creating Booking group has related Property.")
    noshow_token = fields.Char('No-Show Token', copy=False, default=lambda self: str(uuid.uuid4()), required=True)
    noshow_url = fields.Char(compute="_compute_noshow_url", string="No-Show URL", store=True)
    noshow_date = fields.Datetime(string='No-Show Date')
    noshow_state = fields.Selection([('answered', 'Answered'),('unanswered', 'Unanswered')], 'Survey State', default='unanswered',translate=False)
    noshow_obs = fields.Text(string='Observations')
    noshow_reason_id = fields.Many2one('tms.noshow.reason', 'Reason')
    date_checkin = fields.Date(string='Date Checkin', compute='_get_checkin_date_format', store=True)
    date_checkout = fields.Date(string='Date Checkout', compute='_get_checkout_date_format', store=True)
    date_booking = fields.Date(string='Date Booking', compute='_get_booking_date_format', store=True)
    origin = fields.Selection([('site', 'Site'),
                              ('pms', 'PMS')], 'Channel', default='pms')
    currency_id = fields.Many2one('res.currency',string='Currency', compute='_pricelist_currency', store=True)
    currency_symbol = fields.Char(string='Currency Symbol', compute='_pricelist_currency', store=True)
    note = fields.Text('Notes')
    folio_count = fields.Integer("Number of Folios", compute='_compute_folio_count')
    invoice_count = fields.Integer("Number of Invoices", compute='_compute_invoice_count')
    history_booking = fields.Boolean(string='History?',default=False)
    show_checkin_action = fields.Boolean("Show Checkin Action", compute='_compute_show_checkin_action')
    show_checkout_action = fields.Boolean("Show Checkout Action", compute='_compute_show_checkout_action')
    show_no_show_action = fields.Boolean("Show No Show Action", compute='_compute_show_no_show_action')
    show_cancel_action = fields.Boolean("Show Cancel Action", compute='_compute_show_cancel_action')
    client_language = fields.Selection([('pt','Portuguese'),('en', 'English'),('fr', 'French')], 'Client Language (Notifications)', required=True, default='pt')
    motive = fields.Selection([('recreation', 'Recreation'),('business', 'Business'),
                              ('others', 'Others')
                              ], 'Motive')
    cancellation_reason_id = fields.Many2one('tms.booking.cancellation.reason', 'Reason for cancellation')
    booking_channel = fields.Selection([('booking', 'Booking'),('agency', 'Agency'),
                              ('direct', 'Direct'),('walk_in', 'Walk In')
                              ], 'Booking Channel', default='direct')
    reservation_planning_config = fields.Boolean(string='Reservation Planning Config',default=False)
    stop_sale = fields.Boolean(string='Is stop sale?', default=False)
    stop_sale_id = fields.Many2one('tms.stop.sales', 'Stop Sale')
    booking_channel_id = fields.Many2one('tms.booking.channel', 'Booking Channel')
    kanban_checkin_day = fields.Char(compute="_get_kanban_data", string="Checkin Day", store=True)
    kanban_checkin_month_year = fields.Char(compute="_get_kanban_data", string="Checkin Month Year", store=True)
    kanban_checkout_day = fields.Char(compute="_get_kanban_data", string="Checkout Day", store=True)
    kanban_checkout_month_year = fields.Char(compute="_get_kanban_data", string="Checkout Month Year", store=True)


    @api.depends('folio_line')
    def _compute_folio_count(self):
        for booking in self:
            booking.folio_count = booking.folio_line.search_count([('booking_id','=',booking.id)])

    @api.depends('invoice_line')
    def _compute_invoice_count(self):
        for booking in self:
            booking.invoice_count = booking.invoice_line.search_count([('booking_id','=',booking.id),('move_type','=','out_invoice')])

    @api.depends('state','history_booking')
    def _compute_show_checkin_action(self):
        for booking in self:
            show_checkin_action = False
            if booking.state == 'confirmed' and not booking.history_booking:
                if any(bl.state == 'confirmed' for bl in booking.booking_line):
                    show_checkin_action = True
            booking.show_checkin_action = show_checkin_action

    @api.depends('state')
    def _compute_show_checkout_action(self):
        for booking in self:
            show_checkout_action = False
            if booking.state == 'confirmed' and booking.history_booking:
                show_checkout_action = True
            elif booking.state == 'confirmed' and not booking.history_booking:
                if any(bl.state == 'hosted' for bl in booking.booking_line):
                    show_checkout_action = True
            booking.show_checkout_action = show_checkout_action

    @api.depends('state')
    def _compute_show_no_show_action(self):
        for booking in self:
            show_no_show_action = False
            if booking.state == 'confirmed':
                show_no_show_action = True
            booking.show_no_show_action = show_no_show_action

    @api.depends('state')
    def _compute_show_cancel_action(self):
        for booking in self:
            show_cancel_action = False
            if booking.state == 'request' or booking.state == 'confirmed' or booking.state == 'pending':
                show_cancel_action = True
            booking.show_cancel_action = show_cancel_action

    def _amount_by_group(self):
        for rec in self:
            currency = rec.currency_id or rec.company_id.currency_id
            fmt = partial(formatLang, self.with_context(lang=rec.customer_id.lang).env, currency_obj=currency)
            res = {}
            for line in rec.booking_line:
                price_reduce = line.price_unit * (1.0 - line.discount / 100.0)
                taxes = line.tax_id.compute_all(price_reduce, quantity=line.duration, product=line.room_id.product_id, partner=rec.customer_id)['taxes']
                for tax in line.tax_id:
                    group = tax.tax_group_id
                    res.setdefault(group, {'amount': 0.0, 'base': 0.0})
                    for t in taxes:
                        if t['id'] == tax.id or t['id'] in tax.children_tax_ids.ids:
                            res[group]['amount'] += t['amount']
                            res[group]['base'] += t['base']
            res = sorted(res.items(), key=lambda l: l[0].sequence)
            rec.amount_by_group = [(
                l[0].name, l[1]['amount'], l[1]['base'],
                fmt(l[1]['amount']), fmt(l[1]['base']),
                len(res),
            ) for l in res]

    @api.onchange('customer_id')
    def onchange_booking_customer(self):
        print("ENTROU NO ONCHANGE CUSTOMER_ID >>>>>>>")
        booking_lines = self.env['tms.booking.line'].sudo().search([('booking_id', '=', self._origin.id)])
        for line in booking_lines:
            line.sudo().write({'customer_id': self.customer_id, })


    @api.onchange('booking_line')
    def onchange_booking_line(self):
        if self.booking_line:
            for booking in self:
                guests = []
                num_adults, num_children, num_rooms, duration = 0, 0, 0, 0
                chekin_list, checkout_list = [], []
                for line in booking.booking_line:
                    num_adults += line.num_adults
                    num_children += line.num_children
                    num_rooms += line.room_id and 1 or 0
                    chekin_list.append(line.checkin)
                    checkout_list.append(line.checkout)
                    
                    for guest in line.guest_ids:
                        guests.append(guest.name)
                print("CHECKIN::::::::::::::::::::::::::: ",min(chekin_list))
                print("CHECKOUT::::::::::::::::::::::::::: ",max(checkout_list))
                dur = max(checkout_list) - min(chekin_list)
                duration = dur.days
                print("DURATION::::::::::::::::::::::::::: ",duration)
                result = ' | '.join(guests)
                booking.guest_names = result
                booking.checkin = min(chekin_list)
                booking.checkout = max(checkout_list)
                booking.num_adults = num_adults
                booking.num_children = num_children
                booking.num_rooms = num_rooms
                booking.duration = duration

    def action_pending(self):
        count=0
        for booking in self:
            room_ids = []
            for line_id in booking.booking_line:
                checkin_dt = (line_id.checkin.replace(hour=15, minute=00,second=00) + datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')
                checkout_dt = (line_id.checkout.replace(hour=13, minute=00,second=00) - datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

                self.env.cr.execute("select count(*) from tms_booking_line "
                         "where (checkin,checkout) overlaps \
                         ( timestamp %s, timestamp %s ) "
                         "and room_id = %s "
                         "and state in ('request','confirmed','pending','checkout','hosted') "
                         "and id <> %s ",
                         (checkin_dt,
                          checkout_dt,
                          line_id.room_id.id, line_id.id))
                res = self.env.cr.fetchone()
                if res:
                    count = count + res[0]
                    room_ids.append(line_id.room_id.id)
            if count > 0:
                raise ValidationError(_('You tried to confirm reservation with rooms that already have been reserved in this reservation period. Room ID\'s: %s'%(room_ids)))
            else:
                pass
                self.write({'state': 'pending'})
                for line_id in booking.booking_line:
                    line_id.write({'state': 'pending'})
        return True

    def action_confirmed(self):
        count=0
        for booking in self:
            room_ids = []
            if not booking.booking_line:
                raise ValidationError(_('You tried to confirm reservation without selecting rooms'))
            else:
                for line_id in booking.booking_line:
                    checkin_dt = (line_id.checkin.replace(hour=15, minute=00,second=00) + datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')
                    checkout_dt = (line_id.checkout.replace(hour=13, minute=00,second=00) - datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

                    self.env.cr.execute("select count(*) from tms_booking_line "
                             "where (checkin,checkout) overlaps \
                             ( timestamp %s, timestamp %s ) "
                             "and room_id = %s "
                             "and state in ('request','confirmed','pending','checkout','hosted') "
                             "and id <> %s ",
                             (checkin_dt,
                              checkout_dt,
                              line_id.room_id.id, line_id.id))
                    res = self.env.cr.fetchone()
                    if res:
                        count = count + res[0]
                        room_ids.append(line_id.room_id.id)
                if count > 0:
                    raise ValidationError(_('You tried to confirm reservation with rooms that already have been reserved in this reservation period. Room ID\'s: %s'%(room_ids)))
                else:
                    pass
                    self.write({'state': 'confirmed'})
                    for line_id in booking.booking_line:
                        line_id.action_confirmed()                            
                        #line_id.write({'state': 'confirmed'})
        return True

    def action_cancelled(self):
        print("CANCELLED:::::::::::::::::::::::")
        if self.booking_line:
            ctx = dict(
                default_booking_id=self.id,
                default_num_bookings = len(self.booking_line)
            )
            return {
                    'name': _('Booking lines'),
                    'view_type': 'form',
                    'view_mode': 'form',
                    'res_model': 'tms.booking.cancel.wizard',
                    'view_id': False,
                    'type': 'ir.actions.act_window',
                    'target': 'new',
                    'context': ctx,
            }
        return True

    def action_hosted(self):
        print("ACTION HOSTED:::::::::::::::::::::::")
        from_dt = datetime.date.today()
        for booking in self:
            checkin = booking.checkin.date()
            if from_dt < checkin:
                raise ValidationError(_('You cannot checkin before checkin date.'))
            else:
                if booking.booking_line:
                    if len(booking.booking_line) > 1:
                        ctx = dict(
                            default_booking_id=booking.id
                        )
                        return {
                        'name': _('Booking lines'),
                        'view_type': 'form',
                        'view_mode': 'form',
                        'res_model': 'tms.booking.checkin.wizard',
                        'view_id': False,
                        'type': 'ir.actions.act_window',
                        'target': 'new',
                        'context': ctx,
                        }
                    else:
                        print("ONLY ONE BOOKING LINE:::::::::::::::", booking.booking_line.id)
                        for line_id in booking.booking_line:
                            line_id.action_hosted()                            

        return True

    def action_checkout(self):
        if self.folio_line:
            for folio in self.folio_line:
                if folio.state=='draft':
                    raise ValidationError(_('You have to create a sale order before checkout. Please confirm the folio.'))

        if self.booking_line:
            if len(self.booking_line) > 1:
                ctx = dict(
                    default_booking_id = self.id
                )
                return {
                'name': _('Booking lines'),
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'tms.booking.checkout.wizard',
                'view_id': False,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'context': ctx,
                }
            else:
                self.write({'state': 'done'})
                for line_id in self.booking_line:
                    line_id.write({'state': 'checkout'})
        
        return True

    def action_no_show(self):
        print("NO SHOW:::::::::::::::::::::::")
        for booking in self:
            from_dt = datetime.date.today()
            checkin = booking.checkin.date()
            if from_dt < checkin:
                raise ValidationError(_('You cannot set a No Show before checkin date.'))
            else:
                if booking.booking_line:
                    if len(booking.booking_line) > 1:
                        ctx = dict(
                            default_booking_id=booking.id
                        )

                        return {
                            'name': _('Booking lines'),
                            'view_type': 'form',
                            'view_mode': 'form',
                            'res_model': 'tms.booking.no_show.wizard',
                            'view_id': False,
                            'type': 'ir.actions.act_window',
                            'target': 'new',
                            'context': ctx,
                        }
                    else:
                        print("ONLY ONE BOOKING LINE:::::::::::::::", booking.booking_line.id)
                        booking.write({'state': 'done'})
                        for line_id in booking.booking_line:
                            line_id.action_no_show()
                        if not booking.history_booking:
                            template_id = self.env.ref('tms_mail_notification.mail_template_tms_booking_noshow').id
                            _logger.info("TEMPLATE ID : %s" % (template_id))
                            template = self.env['mail.template'].sudo().browse(template_id)
                            _logger.info("BOOKING ID : %s" % (booking.id))
                            template.sudo().send_mail(booking.id, force_send=True)
        return True

    def action_invoice(self):
        print("ACTION INVOICE:::::::::::::::::::::::")
        for booking in self:
            if booking.folio_line:
                ctx = dict(
                    default_booking_id=booking.id,
                    default_origin='booking',
                )
                return {
                'name': _('Folio lines'),
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'tms.booking.invoice.wizard',
                'view_id': False,
                'type': 'ir.actions.act_window',
                'target': 'new',
                'context': ctx,
                }

        return True

    @api.constrains('checkin', 'checkout')
    def check_in_out_dates(self):
        """
        When date_order is less then checkin date or
        Checkout date should be greater than the checkin date.
        """
        if self.checkout and self.checkin:
            checkin = self.checkin.date()
            checkout = self.checkout.date()
            if self.checkout < self.checkin:
                raise ValidationError(_('Checkout date should be greater than Checkin date.'))

    @api.onchange('day_use')
    def onchange_day_use(self):
        if self.day_use:
            if not (self.checkin):
                self.checkin = datetime.datetime.now().replace(hour=9, minute=00,second=00,microsecond=00)
                self.checkout = self.checkin.replace(hour=21, minute=00,second=00,microsecond=00)
            else:
                chkin_dt = self.checkin.replace(hour=9, minute=00,second=00,microsecond=00)
                self.checkin=chkin_dt
                chkout_dt = self.checkin.replace(hour=21, minute=00,second=00,microsecond=00)
                self.checkout=chkout_dt
            self.duration = 0
        else:
            if not (self.checkin):
                return {'value': {}}
            chkin_dt = self.checkin.replace(hour=15, minute=00,second=00,microsecond=00)
            chkout_dt = self.checkout.replace(hour=13, minute=00,second=00,microsecond=00)
            checkout_date_dur = chkout_dt.replace(hour=15, minute=00, second=00)
            checkout_date = chkin_dt + datetime.timedelta(days=1)
            dur = checkout_date_dur - chkin_dt
            duration = dur.days
            self.duration=duration
            self.checkin=chkin_dt
            self.checkout=checkout_date

    @api.onchange('checkin')
    def onchange_checkin_date(self):
        print("ONCHANGE CHECKIN::::::::::::::::::::::::::::::")
        if not (self.checkin):
            return {'value': {}}
        else:
            if self.day_use:
                #chkin_dt = datetime.datetime.strptime(self.checkin,'%Y-%m-%d %H:%M:%S')
                chkin_dt = self.checkin
                #chkin_month = datetime.datetime.strptime(self.checkin, '%Y-%m-%d %H:%M:%S').strftime('%m')
                chkin_month = self.checkin.strftime('%m')
                #chkin_day = datetime.datetime.strptime(self.checkin, '%Y-%m-%d %H:%M:%S').strftime('%d')
                chkin_day = self.checkin.strftime('%d')
                print("CHECKIN MONTH::::::::::::::::::::::::::::::",chkin_month)
                print("CHECKIN DAY::::::::::::::::::::::::::::::",chkin_day)
                self.checkin=chkin_dt
                if self.checkout:
                    #chkout_month = datetime.datetime.strptime(self.checkout, '%Y-%m-%d %H:%M:%S').strftime('%m')
                    chkout_month = self.checkout.strftime('%m')
                    #chkout_day = datetime.datetime.strptime(self.checkout, '%Y-%m-%d %H:%M:%S').strftime('%d')
                    chkout_day = self.checkout.strftime('%d')
                    if self.checkin >= self.checkout:
                        chkout_dt = (chkin_dt + datetime.timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')
                    elif (chkin_month != chkout_month) or (chkin_day != chkout_day):
                        chkout_dt = (chkin_dt + datetime.timedelta(hours=1)).strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        #chkout_dt = datetime.datetime.strptime(self.checkout,'%Y-%m-%d %H:%M:%S')
                        chkout_dt = self.checkout
                    duration = 0
                    self.duration=duration
                    self.checkout=chkout_dt
            else:
                #chkin_dt = datetime.datetime.strptime(self.checkin,'%Y-%m-%d %H:%M:%S')
                chkin_dt = self.checkin
                checkin_date = chkin_dt.replace(hour=15, minute=00, second=00)
                self.checkin=checkin_date
                if self.checkout:
                    #chkout_dt = datetime.datetime.strptime(self.checkout,'%Y-%m-%d %H:%M:%S')
                    chkout_dt = self.checkout
                    checkout_date = chkout_dt.replace(hour=13, minute=00, second=00)
                    checkout_date_dur = chkout_dt.replace(hour=15, minute=00, second=00)
                    if checkout_date <= checkin_date:
                        checkout_date = checkin_date + datetime.timedelta(days=1)
                    dur = checkout_date_dur - checkin_date
                    duration = dur.days
                    self.duration=duration
                    self.checkout=checkout_date

    @api.onchange('checkout')
    def onchange_checkout_date(self):
        print("ONCHANGE CHECKOUT::::::::::::::::::::::::::::::")
        if not (self.checkout):
            return {'value': {}}
        else:
            if self.day_use:
                if self.checkin:
                    #chkin_dt = datetime.datetime.strptime(self.checkin,'%Y-%m-%d %H:%M:%S')
                    chkin_dt = self.checkin
                    #chkout_dt = datetime.datetime.strptime(self.checkout,'%Y-%m-%d %H:%M:%S')
                    chkout_dt = self.checkout
                    chkin_dt_tmp = chkin_dt - datetime.timedelta(hours=1)
                    chkout_dt_tmp = chkout_dt - datetime.timedelta(hours=1)
                    chkin_month = chkin_dt_tmp.strftime('%m')
                    chkin_day = chkin_dt_tmp.strftime('%d')
                    chkout_month = chkout_dt_tmp.strftime('%m')
                    chkout_day = chkout_dt_tmp.strftime('%d')
                    if chkin_dt_tmp >= chkout_dt_tmp:
                        chkout_dt = chkin_dt + datetime.timedelta(hours=1)
                        print("#1::::::::::::::::::::::::::::::::::",chkout_dt)
                    elif (chkin_month != chkout_month) or (chkin_day != chkout_day):
                        chkout_dt = chkin_dt + datetime.timedelta(hours=1)
                        print("CHECKIN MONTH::::::::::::::::::::::::::::::::::",chkin_month)
                        print("CHECKIN DAY::::::::::::::::::::::::::::::::::",chkin_day)
                        print("CHECKOUT MONTH::::::::::::::::::::::::::::::::::",chkout_month)
                        print("CHECKOUT DAY::::::::::::::::::::::::::::::::::",chkout_day)
                        print("#2::::::::::::::::::::::::::::::::::",chkout_dt)
                    else:
                        chkout_dt = chkout_dt
                        print("#3::::::::::::::::::::::::::::::::::",chkout_dt)
                    duration = 0
                    self.duration=duration
                    self.checkin=chkin_dt
                else:
                    #chkout_dt = datetime.datetime.strptime(self.checkout,'%Y-%m-%d %H:%M:%S')
                    chkout_dt = self.checkout
                self.checkout=chkout_dt
            else:
                print("CHECKOUT ELSE::::::::::::::::::::::::::::::::::")
                if self.checkin:
                    print("IF CHECKIN::::::::::::::::::::::::::::::::::")
                    #chkin_dt = datetime.datetime.strptime(self.checkin,'%Y-%m-%d %H:%M:%S')
                    chkin_dt = self.checkin
                    checkin_date = chkin_dt.replace(hour=15, minute=00, second=00)
                    #chkout_dt = datetime.datetime.strptime(self.checkout,'%Y-%m-%d %H:%M:%S')
                    chkout_dt = self.checkout
                    checkout_date = chkout_dt.replace(hour=13, minute=00, second=00)
                    if chkin_dt >= checkout_date:
                        chkout_dt = chkin_dt + datetime.timedelta(days=1)
                        checkout_date = chkout_dt.replace(hour=13, minute=00, second=00)
                    checkout_date_compare = chkout_dt.replace(hour=15, minute=00, second=00)
                    checkout_date_dur = chkout_dt.replace(hour=15, minute=00, second=00)
                    if checkin_date >= checkout_date_compare:
                        checkin_date = checkout_date_dur - datetime.timedelta(days=1)
                    dur = checkout_date_dur - checkin_date
                    duration = dur.days
                    self.duration=duration
                    self.checkin=checkin_date
                else:
                    print("ELSE CHECKIN::::::::::::::::::::::::::::::::::")
                    #chkout_dt = datetime.datetime.strptime(self.checkout,'%Y-%m-%d %H:%M:%S')
                    chkout_dt = self.checkout
                    checkout_date = chkout_dt.replace(hour=13, minute=00, second=00)
                print("CHECKOUT:::::::::::::::::::::::::::::::::: ",checkout_date)
                self.checkout=checkout_date

    def onchange_check_dates(self, checkin_date=False, checkout_date=False,duration=False):
        '''
        This method gives the duration between check in checkout if
        customer will leave only for some hour it would be considers
        as a whole day. If customer will checkin checkout for more or equal
        hours, which configured in company as additional hours than it would
        be consider as full days
        --------------------------------------------------------------------
        @param self: object pointer
        @return: Duration and checkout_date
        '''
        value = {}
        duration = 0
        if checkin_date and checkout_date:
            chkin_dt = (datetime.datetime.strptime
                        (checkin_date, DEFAULT_SERVER_DATETIME_FORMAT))
            chkout_dt = (datetime.datetime.strptime
                         (checkout_date, DEFAULT_SERVER_DATETIME_FORMAT))
            dur = chkout_dt - chkin_dt
            duration = int(dur.days)
        value.update({'duration': duration})
        return value

    @api.model_create_multi
    def create(self, vals_list):
        _logger.info("########################### CREATE BOOKING GROUP ::: %s" % (vals_list))
        for vals in vals_list:
            #print("########################### CREATE BOOKING GROUP ###########################")
            #print(vals)
            """
            Overrides orm create method.
            @param self: The object pointer
            @param vals: dictionary of fields value.
            """
            if not vals:
                vals = {}
            if self.env.context is None:
                self.env.context = {}

            if 'booking_line' in vals:
                if not vals['booking_line']:
                    raise ValidationError('You tried to create reservation without selecting rooms')
            if 'num_adults' in vals:
                if vals['num_adults'] <= 0:
                    raise ValidationError(_('Number of adults is mandatory and should be greater than zero.'))

            percentage,company_id=0,False
            if 'property_id' in vals:
                property_id=vals['property_id']
                property = self.env['tms.property'].browse(property_id)
            else:
                if 'booking_line' in vals:
                    for bk_line in vals['booking_line']:
                        property_id=bk_line[2]['property_id']
                property = self.env['tms.property'].browse(property_id)

            company_id = property.company_id.id

            if 'history_booking' in vals:
                if not vals['history_booking']:
                    vals['reservation_no'] = self.env['ir.sequence'].with_company(company_id).next_by_code('tms.booking')
            else:
                vals['reservation_no'] = self.env['ir.sequence'].with_company(company_id).next_by_code('tms.booking')
            _logger.info("########################### CREATE BOOKING GROUP ################################## %s" % (vals))

        return super(TMSBooking, self).create(vals_list)

    def write(self, vals):
        print("WRITE BOOKING GROUP: ", vals)
        """
        Overrides orm write method.
        @param self: The object pointer
        @param vals: dictionary of fields value.
        update Hotel Room Reservation line history"""
        checkin=self.checkin
        checkout=self.checkout
        checkout_dur=self.checkout
        day_use=self.day_use
        reservation_no=self.reservation_no
        history_booking=self.history_booking
        guest_id = False
        if 'checkin' in vals:
            checkin=vals['checkin']

        if 'checkout' in vals:
            checkout = vals['checkout']
            checkout_dur = vals['checkout']

        if isinstance(checkin, str):
            checkin = datetime.datetime.strptime(checkin, '%Y-%m-%d %H:%M:%S')

        if isinstance(checkout, str):
            checkout = datetime.datetime.strptime(checkout, '%Y-%m-%d %H:%M:%S')
            checkout_dur = checkout

        if 'day_use' in vals:
            day_use=vals['day_use']

        if 'history_booking' in vals:
            history_booking=vals['history_booking']

        if 'reservation_no' in vals:
            reservation_no=vals['reservation_no']

        if not reservation_no:
            if not history_booking:
                company_id = self.property_id.company_id.id
                vals['reservation_no'] = self.env['ir.sequence'].with_company(company_id).next_by_code('tms.booking')

        if day_use:
            dur = checkout - checkin
            duration = 1
            vals['duration'] = 0
            checkin_str = checkin.strftime('%Y-%m-%d %H:%M:%S')
            checkout_str = checkout.strftime('%Y-%m-%d %H:%M:%S')
            if checkin > checkout:
                raise ValidationError(_('Checkout Date must be on same day as Checkin.'))
        else:
            if checkin and checkout:
                checkin = checkin.replace(hour=15, minute=00, second=00)
                checkout = checkout.replace(hour=13, minute=00, second=00)
                checkout_dur = checkout_dur.replace(hour=15, minute=00, second=00)
                dur = checkout_dur - checkin
                duration = dur.days
                vals['duration']=duration
                checkin_str = checkin.strftime('%Y-%m-%d %H:%M:%S')
                checkout_str = checkout.strftime('%Y-%m-%d %H:%M:%S')
                if checkin > checkout:
                    raise ValidationError(_('Checkout Date must be greater then Checkin.'))
                
        return super(TMSBooking, self).write(vals)

    def unlink(self):
        """
        Overrides orm unlink method.
        @param self: The object pointer
        @return: True/False.
        """
        for booking_rec in self:
            if booking_rec.state not in ['request']:
                raise ValidationError(_('You cannot delete Reservation in %s\
                state.') % (booking_rec.state))
        return super(TMSBooking, self).unlink()

class TMSBookingLine(models.Model):
    _name = 'tms.booking.line'
    _description = "Booking Line"
    _rec_name = 'room_id'
    _order = 'checkin desc'

    @api.model
    def default_get(self, fields):
        context = self.env.context
        print("CONTEXT >>>>>>>>", context)
        res = super(TMSBookingLine, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id})
        chkin_dt = False
        if context.get("is_planning") == True:
            print("IS PLANNING <<<<<<<<<<<<<<<<")
            chkin_dt = datetime.datetime.strptime(str(context.get("default_checkin")), '%Y-%m-%d %H:%M:%S')
        else:
            chkin_dt = datetime.datetime.now()
        checkin_date = chkin_dt.replace(hour=15, minute=00, second=00)
        chkout_dt = checkin_date + datetime.timedelta(days=1)
        checkout_date = chkout_dt.replace(hour=13, minute=00, second=00)
        #print("CHECKIN DATE:::::::::::::::::::::::::: ",checkin_date)
        #print("CHECKOUT DATE:::::::::::::::::::::::::: ",checkout_date)

        res.update({'checkin': checkin_date, 'checkout': checkout_date, 'tourist_tax_guests':1})

        tourist_tax_product = self.env['product.product'].search([('tourist_tax','=',True)],limit=1)
        if tourist_tax_product:
            res.update({'tourist_tax_amount':tourist_tax_product.list_price})

        return res

    @api.depends('duration', 'discount', 'price_unit', 'tax_id','extra_beds_amount','tourist_tax_total')
    def _compute_amount(self):
        """
        Compute the amounts of the Booking line.
        """
        for line in self:
            if line.day_use:
                duration = 1
            else:
                duration = line.duration
            price = (line.price_unit + line.extra_beds_amount) * (1 - (line.discount or 0.0) / 100.0)
            tourist_tax = line.tourist_tax_total * 1.0
            print("Tourist Tax:::::::::::::::::::::::::::::::::::::::::::::: ",tourist_tax)
            
            taxes = line.tax_id.compute_all(price, line.property_id.company_id.currency_id, duration, product=line.room_id.product_id, partner=line.booking_id.customer_id)
            line.update({
                'price_tax': sum(t.get('amount', 0.0) for t in taxes.get('taxes', [])),
                'price_total': taxes['total_included'] + tourist_tax,
                'price_subtotal': taxes['total_excluded'],
            })

    @api.depends('checkin')
    def _compute_checkin_label(self):
        for rec in self:
            rec.checkin_label = rec.checkin.strftime("%d/%m/%Y")
            print('CHECKIN LABEL >>>', rec.checkin_label)

    @api.depends('checkout')
    def _compute_checkout_label(self):
        for rec in self:
            rec.checkout_label = rec.checkout.strftime("%d/%m/%Y")
            print('CHECKOUT LABEL >>>', rec.checkout_label)

    @api.depends('state')
    def _compute_state_label(self):
        for rec in self:
            if rec.state == 'request':
                rec.state_label = 'Request'
            if rec.state == 'pending':
                rec.state_label = 'Pending'
            if rec.state == 'confirmed':
                rec.state_label = 'Confirmed'
            if rec.state == 'no_show':
                rec.state_label = 'No Show'
            if rec.state == 'cancelled':
                rec.state_label = 'Cancelled'
            if rec.state == 'hosted':
                rec.state_label = 'Check-in'
            if rec.state == 'checkout':
                rec.state_label = 'Check-out'



    property_id = fields.Many2one('tms.property', 'Property',index=True)
    customer_id= fields.Many2one('res.partner', 'Customer Name', readonly=True,index=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    booking_date = fields.Datetime('Booking Date', required=True, readonly=True,
                                 default=(lambda *a:
                                          time.strftime
                                          (DEFAULT_SERVER_DATETIME_FORMAT)))
    checkin = fields.Datetime(string='Checkin')
    checkout = fields.Datetime(string='Checkout')
    checkin_label = fields.Text(compute='_compute_checkin_label', string='Checkin Label', readonly=True, store=True)
    checkout_label = fields.Text(compute='_compute_checkout_label', string='Checkout Label', readonly=True, store=True)
    duration = fields.Integer(string='Duration')
    room_id = fields.Many2one('tms.room', 'Room',required=True,index=True)
    booking_id = fields.Many2one('tms.booking', 'Booking',required=True,index=True)
    state = fields.Selection([('request', 'Request'),('pending', 'Pending'),
                              ('confirmed', 'Confirmed'),
                              ('no_show', 'No Show'),
                              ('cancelled', 'Cancelled'),
                              ('hosted', 'Checkin'),
                              ('checkout', 'Checkout'),
                              ('stop_sale', 'Stop Sale'),
                              ], 'State', default='request',index=True)
    state_label = fields.Text(compute='_compute_state_label', string='State Label', readonly=True, store=True)
    amount = fields.Float('Amount')
    unitary_amount = fields.Float('Unitary Amount')
    currency_id = fields.Many2one(related='booking_id.currency_id', depends=['booking_id.currency_id'], store=True, string='Currency', readonly=True)
    price_unit = fields.Float('Unit Price', required=True, digits='Product Price', default=0.0)
    price_subtotal = fields.Monetary(compute='_compute_amount', string='Subtotal', readonly=True, store=True)
    price_tax = fields.Float(compute='_compute_amount', string='Total Tax', readonly=True, store=True)
    price_total = fields.Monetary(compute='_compute_amount', string='Total', readonly=True, store=True)
    
    tax_id = fields.Many2many('account.tax', string='Taxes', domain=['|', ('active', '=', False), ('active', '=', True)])
    num_adults = fields.Integer(string='Number of adults')
    num_children = fields.Integer(string='Number of children')
    pricelist_id = fields.Many2one('product.pricelist', 'Pricelist',required=True)
    pricelist_item_id = fields.Many2one('product.pricelist.item', 'Pricelist Item',required=True)
    num_extra_bed = fields.Integer(string='Number of extra beds')
    extra_beds_amount = fields.Float('Extra Beds Amount')
    booking_condition_id = fields.Many2one('tms.booking.condition', related="pricelist_item_id.booking_condition_id", string='Booking Condition', store=True)
    guest_ids = fields.Many2many('res.partner', 'tms_booking__line_res_partner_rel','booking_line_id', 'partner_id',string='Guests')
    folio_line = fields.One2many('tms.booking.folio', 'booking_line_id', string="Folios")
    folio_line_ids = fields.One2many('tms.booking.folio.line', 'booking_line_id', string="Folio Lines")
    #invoice_line = fields.One2many('account.invoice', 'booking_line_id', string="Invoices")
    discount = fields.Float('Discount (%)',default=0.0)
    day_use = fields.Boolean(string='Day Use',default=False)
    origin = fields.Selection([('site', 'Site'),
                              ('pms', 'PMS'),('tourism', 'Tourism CV'),('agency', 'Agency Site')], 'Channel', default='pms')
    currency_symbol = fields.Char(related="booking_id.currency_symbol", string='Currency Symbol')
    folio_count = fields.Integer("Number of Folios", compute='_compute_folio_count')
    history_booking = fields.Boolean(related="booking_id.history_booking", string='History Booking')
    cancellation_reason_id = fields.Many2one('tms.booking.cancellation.reason', 'Reason for cancellation')
    #Tourist Tax
    tourist_tax_nights = fields.Integer(string='Number of Nights (Tourist Tax)')
    tourist_tax_amount = fields.Float('Unitary Amount (Tourist Tax)')
    tourist_tax_guests = fields.Integer(string='Number of Guests (Tourist Tax)')
    tourist_tax_total = fields.Float(string='Total (Tourist Tax)')

    reservation_planning_config = fields.Boolean(string='Reservation Planning Config', default=False)
    stop_sale = fields.Boolean(string='Is stop sale?', default=False)
    checkin_valid = fields.Boolean(string='Checkin Valid', compute='_compute_checkin_valid')
    guests_names = fields.Char(string="Guests",required=True)
    guest_folio_id = fields.Many2one('res.partner', 'Default Guest Folio',required=True)

    @api.depends('folio_line')
    def _compute_folio_count(self):
        for line in self:
            line.folio_count = line.folio_line.search_count([('booking_line_id','=',line.id)])

    @api.depends('checkin')
    def _compute_checkin_valid(self):
        from_dt = datetime.date.today()
        for rec in self:
            checkin_valid = True
            checkin = rec.checkin.date()
            if from_dt < checkin:
                checkin_valid = False
            rec.checkin_valid = checkin_valid

    @api.onchange('guest_ids')
    def onchange_guests_names(self):
        for rec in self:
            guests = []
            count = 0
            for guest in rec.guest_ids:
                if guest.name:
                    guests.append(guest.name)
            result = ' | '.join(guests)
            rec.guests_names = result

    def get_num_extra(self, rec_num_people, rec_num_included_occupancy):
        difference, num_extra_beds = 0, 0
        if rec_num_people > rec_num_included_occupancy:
            difference = rec_num_people - rec_num_included_occupancy
            if difference > 0:
                num_extra_beds = difference
        return num_extra_beds

    def get_num_extra_children(self, rec_num_children, rec_num_adults, rec_num_included_occupancy):
        difference, num_extra_beds, adults_difference = 0, 0, 0
        num_people = rec_num_children + rec_num_adults
        if num_people > rec_num_included_occupancy:
            adults_difference = rec_num_included_occupancy - rec_num_adults
            if adults_difference > 0:
                difference = rec_num_children - adults_difference
            else:
                difference = rec_num_children
            num_extra_beds = difference
        return num_extra_beds

    def action_no_show(self):
        from_dt = datetime.date.today()
        booking_lines = self.env['tms.booking.line']
        checkin = self.checkin.date()
        if from_dt < checkin:
            raise ValidationError(_('You cannot set a No Show before checkin date.'))
        else:
            self.write({'state': 'no_show'})
        return True

    def action_cancelled(self):
        self.write({'state': 'cancelled'})
        return True

    def action_confirmed(self):
        from_dt = datetime.date.today()
        booking_folio_obj = self.env["tms.booking.folio"]
        sale_order_obj = self.env["sale.order"]
        sale_order_line_obj = self.env["sale.order.line"]
        for booking in self:
            if not booking.booking_id.history_booking:
                folio_lines = []
                checkin_date = booking.checkin.strftime('%Y-%m-%d %H:%M:%S')
                checkout_date = booking.checkout.strftime('%Y-%m-%d %H:%M:%S')
                if not booking.checkin < booking.checkout:
                    raise ValidationError(_('Checkout date should be greater than the Checkin date'))

                if booking.booking_id.day_use:
                    duration = 1.0
                else:
                    duration = booking.duration
                print("DURATION::::::::::::::::::::::::::::::::::::::::::::::::::: ",duration)

                booking_pricelist_id = False
                guest_id = False
                if booking.guest_ids:
                    #guest_id = booking.guest_ids[0].id
                    guest_id = booking.guest_folio_id.id
                else:
                    guest_id = booking.booking_id.customer_id.id

                if booking.pricelist_item_id and booking.pricelist_item_id.pricelist_id and not booking_pricelist_id:
                    booking_pricelist_id = booking.pricelist_item_id.pricelist_id.id
                booking_line_name = booking.room_id.product_id and booking.room_id.product_id.name or ''
                booking_line_name += booking.booking_condition_id and booking.booking_condition_id.name or ''

                if booking.tax_id:
                    tax_ids = booking.tax_id

                folio_lines.append((0, 0, {
                    "product_id": booking.room_id.product_id and booking.room_id.product_id.id,
                    "name": booking_line_name or "/",
                    "product_uom_qty": duration,
                    "price_unit": booking.price_unit,
                    "discount": booking.discount,
                    #"price_reduce": booking.price_unit,
                    "booking_line_id": booking.id,
                    "booking_id": booking.booking_id.id,
                    'room_id':booking.room_id.id,
                    #'tax_id':tax_ids,
                    "is_reserved": True}))

                if booking.num_extra_bed > 0:
                    print("NUM EXTRA BEDS > 0:::::::::::::::::::::::::::::::::::::::::::")
                    extra_bed_product = self.env['product.product'].search([('extra_bed','=',True)],limit=1)
                    if extra_bed_product:
                        print("WILL ADD EXTRA BEDS LINE:::::::::::::::::::::::::::::::::::::::::::")
                        folio_lines.append((0, 0, {
                            "product_id": extra_bed_product.id,
                            "name": extra_bed_product.name or "/",
                            "product_uom_qty": duration,
                            "price_unit": booking.extra_beds_amount,
                            "discount": booking.discount,
                            #"price_reduce": booking.extra_beds_amount,
                            "booking_line_id": booking.id,
                            "booking_id": booking.booking_id.id,
                            'room_id':booking.room_id.id,
                            #'tax_id':tax_ids,
                            "is_reserved": True}))

                if booking.tourist_tax_nights > 0:
                    print("NUM NIGHTS TOURIST TAX > 0:::::::::::::::::::::::::::::::::::::::::::")
                    tourist_tax_product = self.env['product.product'].search([('tourist_tax','=',True)],limit=1)
                    if tourist_tax_product:
                        print("WILL ADD TOURIST TAX LINE:::::::::::::::::::::::::::::::::::::::::::")
                        tourist_tax_list = []
                        tourist_tax_ids = self.env['account.tax'].search([('type_tax_use','=','sale'),('amount','=',0)],limit=1)
                        for tour_tax in tourist_tax_ids:
                            tourist_tax_list.append(tour_tax.id)
                        folio_lines.append((0, 0, {
                            "product_id": tourist_tax_product.id,
                            "name": tourist_tax_product.name or "/",
                            "product_uom_qty": booking.tourist_tax_nights,
                            "price_unit": booking.tourist_tax_amount,
                            #"discount": booking.discount,
                            "discount": 0.0, 
                            #"price_reduce": booking.tourist_tax_amount,
                            "booking_line_id": booking.id,
                            "booking_id": booking.booking_id.id,
                            'room_id':booking.room_id.id,
                            #'tax_id':[(6, 0, tourist_tax_list)],
                            "is_reserved": True}))

                folio_vals = {
                            "date_order": booking.booking_date,
                            "property_id": booking.property_id.id,
                            "partner_id": guest_id,
                            "partner_invoice_id": guest_id,
                            "partner_shipping_id": guest_id,
                            "booking_id": booking.booking_id.id,
                            "booking_line_id": booking.id,
                            "state":'draft',
                            "pricelist_id": booking_pricelist_id,
                            'folio_lines': folio_lines,
                        }
                print("FOLIO VALS::::::::::::::::::::::::::::::::::")
                print(folio_vals)
                
                folio_obj = self.env["tms.booking.folio"].create(folio_vals)

                print("AFTER FOLIO VALS::::::::::::::::::::::::::::::::::")
                print(folio_obj.id)
                sale_order = sale_order_obj.search([('id','=',folio_obj.order_id.id)])
                sale_order.write({'booking_id': booking.booking_id.id,'booking_line_id': booking.id})
                sale_order_line = sale_order_line_obj.search([('order_id','=',folio_obj.order_id.id)])
                sale_order_line.write({'booking_line_id': booking.id})
                values = {
                    "room_id": booking.room_id.id,
                    "check_in": booking.checkin,
                    "check_out": booking.checkout,
                    "folio_id": folio_obj.id,
                }
                self.env['tms.folio.room.line'].create(values)
            
            self.write({'state': 'confirmed'})

        return True

    def action_hosted(self):
        from_dt = datetime.date.today()
        booking_folio_obj = self.env["tms.booking.folio"]
        sale_order_obj = self.env["sale.order"]
        sale_order_line_obj = self.env["sale.order.line"]
        for booking in self:
            checkin = booking.checkin.date()
            print("CHECKIN:::::::::::::::::::::::::::::: ",checkin)
            print("TODAY:::::::::::::::::::::::::::::: ",from_dt)
            if from_dt < checkin:
                raise ValidationError(_('You cannot checkin before checkin date.'))
            else:
                checkin_date = booking.checkin.strftime('%Y-%m-%d %H:%M:%S')
                checkout_date = booking.checkout.strftime('%Y-%m-%d %H:%M:%S')
                if not booking.checkin < booking.checkout:
                    raise ValidationError(_('Checkout date should be greater than the Checkin date'))
                
                self.write({'state': 'hosted'})

        return True

    def action_checkout(self):
        booking_lines = self.env['tms.booking.line']
        self.write({'state': 'checkout'})
        bk_not_selected = booking_lines.sudo().search(
            [('booking_id', '=', self.booking_id.id), ('state', '!=', 'checkout'),
             ('id', '!=', self.id)])
        for b in bk_not_selected:
            print("BOOKING LINES STATES::::::::::::::::", b.state)
        if len(bk_not_selected) == 0:
            self.booking_id.write({'state':'done'})
        return True

    @api.model_create_multi
    def create(self, vals_list):
        print("########################### CREATE BOOKING LINE ###########################: ",vals_list)
        for vals in vals_list:
            extra_bed_amount_adults,extra_bed_amount_children,num_extra_adults,num_extra_children,booking_amount = 0,0,0,0,0.0
            if not vals:
                vals = {}
            if self.env.context is None:
                self.env.context = {}
            if 'room_id' not in vals:
                raise ValidationError(_('You tried to add reservation without selecting a room'))
            if 'pricelist_item_id' not in vals:
                raise ValidationError(_('You tried to add reservation without price list item'))
            if 'property_id' not in vals:
                #room = self.env['tms.room'].sudo().search([('id', '=', vals['room_id'])])
                #vals['property_id'] = room.property_id.id
                #if not vals['property_id']:
                raise ValidationError(_('You tried to add reservation without property'))
            if 'checkin' not in vals:
                raise ValidationError(_('You tried to add reservation without checkin'))
            if 'checkout' not in vals:
                raise ValidationError(_('You tried to add reservation without checkout'))
            if 'num_adults' not in vals or not vals['num_adults']:
                raise ValidationError(_('You tried to add reservation without num_adults'))
            if 'num_children' not in vals:
                vals['num_children'] = 0
            if vals['day_use']:
                vals['checkin'] = datetime.datetime.strptime(str(vals['checkin']), '%Y-%m-%d %H:%M:%S')
                vals['checkout'] = datetime.datetime.strptime(str(vals['checkout']), '%Y-%m-%d %H:%M:%S')
            else:
                vals['checkin'] = datetime.datetime.strptime(str(vals['checkin']), '%Y-%m-%d %H:%M:%S').replace(hour=15,minute=00,second=00)
                vals['checkout'] = datetime.datetime.strptime(str(vals['checkout']), '%Y-%m-%d %H:%M:%S').replace(hour=13,minute=00,second=00)

            checkin_dt = (vals['checkin'] + datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

            checkout_dt = (vals['checkout'] - datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

            self.env.cr.execute("select count(*) from tms_booking_line  "
                             "where (checkin,checkout) overlaps \
                             ( timestamp %s, timestamp %s ) "
                             "and room_id = %s "
                             "and state in ('request','confirmed','pending','checkout','hosted', 'stop_sale') ",
                             (checkin_dt, checkout_dt, vals['room_id']))
            res = self.env.cr.fetchone()
            if res:
                count = res[0]
            print("COUNT::::::::::::::::::::::::",count)
            print("CHECKIN::::::::::::::::::::::::",checkin_dt)
            print("CHECKOUT::::::::::::::::::::::::",checkout_dt)
            print("ROOM::::::::::::::::::::::::",vals['room_id'])
            if count > 0:
                raise ValidationError(_('This room already have been reserved in this reservation period.'))
            if 'booking_id' not in vals:
                # guest=[]
                # if vals['guest_ids']:
                #     if len(vals['guest_ids']) == 0:
                #         raise ValidationError(_('You tried to add reservation without selecting a guest.'))
                #     else:
                #         guest=vals['guest_ids'][0][2][-1]
                booking_id = self.env['tms.booking'].create({
                    'property_id': vals['property_id'],
                    'checkin': vals['checkin'],
                    'checkout': vals['checkout'],
                    'customer_id': vals['customer_id'],
                    # 'guest_id': guest,
                    'num_rooms': 1,
                    'duration': vals['duration'],
                    'num_adults': vals['num_adults'],
                    'num_children': vals['num_children'],
                    'origin': 'pms'
                })
                # booking_id.action_confirm_via_planning()
                vals['booking_id'] = booking_id.id
            if 'booking_id' in vals:
                if 'guest_ids' in vals:
                    if len(vals['guest_ids']) == 0:
                        raise ValidationError(_('You tried to add reservation without selecting a guest.'))

                booking_id = self.env['tms.booking'].browse(vals['booking_id'])
                pricelist_item_id = self.env['product.pricelist.item'].browse(vals['pricelist_item_id'])

                vals['booking_id'] = booking_id.id
                vals['customer_id'] = booking_id.customer_id.id

        return super(TMSBookingLine, self).create(vals_list)

    def write(self, vals):
        print("WRITE BOOKING LINE: ", vals)
        """
        Overrides orm write method.
        @param self: The object pointer
        @param vals: dictionary of fields value.
        update Hotel Room Reservation line history"""
        #if 'checkin' in self :
         #   checkin = self.checkin
        #if 'checkout' in self :
         #   checkout=self.checkout
        update_folio_line,folio_duration = False,False
        if 'day_use' in vals:
            day_use = vals['day_use']
        else:
            day_use = self.day_use

        if 'checkin' in vals:
            checkin = vals['checkin']
            update_folio_line = True
        else:
            checkin = self.checkin

        if 'checkout' in vals:
            checkout = vals['checkout']
            update_folio_line = True
        else:
            checkout = self.checkout
            folio_ckeckout = self.checkout
        if 'room_id' in vals:
            room_id = vals['room_id']
        else:
            room_id = self.room_id.id

        if 'duration' in vals:
            duration = vals['duration']
            update_folio_line = True
        else:
            duration = self.duration

        if 'tourist_tax_nights' in vals:
            tourist_tax_nights = vals['tourist_tax_nights']
        else:
            tourist_tax_nights = self.tourist_tax_nights

        if 'tourist_tax_guests' in vals:
            tourist_tax_guests = vals['tourist_tax_guests']
        else:
            tourist_tax_guests = self.tourist_tax_guests
            
        room_obj = self.env['tms.booking.line'].search([('room_id','=',room_id)])
        if 'booking_id' in vals:
            booking_id = vals['booking_id']
        else:
            booking_id = self.id
        print("BOOKINGID WRITE:::::::::::",booking_id)
        booking_obj = self.env['tms.booking.line'].search([('id', '=',booking_id)])

        if isinstance(checkin, str):
            if day_use:
                checkin = datetime.datetime.strptime(checkin, '%Y-%m-%d %H:%M:%S')
            else:
                checkin = datetime.datetime.strptime(checkin, '%Y-%m-%d %H:%M:%S').replace(hour=15, minute=00, second=00)
        if isinstance(checkout, str):
            if day_use:
                checkout = datetime.datetime.strptime(checkout, '%Y-%m-%d %H:%M:%S')
            else:
                checkout = datetime.datetime.strptime(checkout, '%Y-%m-%d %H:%M:%S').replace(hour=13, minute=00, second=00)

        if checkin > checkout:
            raise ValidationError(_('Checkout Date must be greater then Checkin.'))

        checkin_dt = (checkin + datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

        checkout_dt = (checkout - datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

        self.env.cr.execute("select count(*) from tms_booking_line  "
                         "where (checkin,checkout) overlaps \
                         ( timestamp %s, timestamp %s ) "
                         "and room_id = %s "
                         "and state in ('request','confirmed','pending','checkout','hosted') "
                         ,
                         (checkin_dt,
                          checkout_dt,
                          room_id
                          ))
        res = self.env.cr.fetchone()
        print("NUM BOOKINGS:::::::::::::::::::::::::::: ",res[0])
        if res[0] > 1:
            raise ValidationError(_('You tried to create reservation in room %s that already have been reserved in this period.' % (room_obj.room_id.name)))

        if self.id and self.booking_id.id:
            booking_lines = self.env['tms.booking.line'].search([('id','!=',self.id),('booking_id','=',self.booking_id.id)])
            checkin_list, checkout_list, duration_list = [], [], []
            checkin_list.append(checkin)
            checkout_list.append(checkout)
            sum_duration = 0

            for bk_line in booking_lines:
                if isinstance(bk_line.checkin, str):
                    if day_use:
                        checkin = datetime.datetime.strptime(bk_line.checkin, '%Y-%m-%d %H:%M:%S')
                    else:
                        checkin = datetime.datetime.strptime(bk_line.checkin, '%Y-%m-%d %H:%M:%S').replace(hour=15, minute=00, second=00)
                else:
                    checkin = bk_line.checkin
                if isinstance(bk_line.checkout, str):
                    if day_use:
                        checkout = datetime.datetime.strptime(bk_line.checkout, '%Y-%m-%d %H:%M:%S')
                    else:
                        checkout = datetime.datetime.strptime(bk_line.checkout, '%Y-%m-%d %H:%M:%S').replace(hour=13, minute=00, second=00)
                else:
                    checkout = bk_line.checkout
                checkin_list.append(checkin)
                checkout_list.append(checkout)
                sum_duration += bk_line.duration
                #duration_list.append(duration)
        
            booking_group_checkin = min(checkin_list)
            booking_group_checkout = max(checkout_list)

            if update_folio_line:
                _logger.info("UPDATE FOLIO LINE:::::::::::::::::::::::::::::::::::::::::")
                
                room_folio_line_obj = self.env['tms.booking.folio.line'].search([('booking_line_id', '=',self.id),('is_room','=',True)],limit=1)
                if room_folio_line_obj:
                    _logger.info("WILL UPDATE FOLIO LINE::::::::::::::::::::::::::::::::::::::::: : %s" % (room_folio_line_obj.id))
                    _logger.info("NEW DURATION::::::::::::::::::::::::::::::::::::::::: : %s" % (duration))
                    room_folio_line_obj.write({'product_uom_qty':duration})

                tourist_tax_folio_line_obj = self.env['tms.booking.folio.line'].search([('booking_line_id', '=',self.id),('is_tourist_tax','=',True)],limit=1)
                if tourist_tax_folio_line_obj:
                    _logger.info("WILL UPDATE FOLIO LINE::::::::::::::::::::::::::::::::::::::::: : %s" % (tourist_tax_folio_line_obj.id))
                    _logger.info("NEW DURATION::::::::::::::::::::::::::::::::::::::::: : %s" % (duration))
                    tourist_tax_folio_line_obj.write({'product_uom_qty':tourist_tax_nights * tourist_tax_guests})

        return super(TMSBookingLine, self).write(vals)

    def _compute_tax_id(self):
        for line in self:
            taxes = line.room_id.product_id.taxes_id
            line.tax_id = taxes

    @api.onchange('checkin','checkout')
    def onchange_dates(self):
        if not (self.checkin and self.checkout):
            return {'value': {}}
        else:
            if self.day_use:
                checkin = self.checkin
                checkout = self.checkout
            else:
                checkin = self.checkin.replace(hour=15, minute=00,second=00)
                checkout = self.checkout.replace(hour=13, minute=00,second=00)
                checkout_dur = self.checkout.replace(hour=15, minute=00,second=00)

            if checkin > checkout:
                checkout = self.checkin.replace(hour=13, minute=00, second=00) + datetime.timedelta(days=1)
                checkout_dur = checkout.replace(hour=15, minute=00, second=00)
                #raise ValidationError(_('Checkout Date must be greater then Checkin.'))
            
            '''if not self.history_booking:
                if checkin < datetime.datetime.now().replace(hour=15, minute=00,second=00,microsecond=00):
                    self.checkin = datetime.datetime.now().replace(hour=15, minute=00,second=00,microsecond=00)
                    raise ValidationError(_('Checkin date must be greater then today.'))'''

            checkin_dt = (checkin + datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

            checkout_dt = (checkout - datetime.timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')

            if self.day_use:
                self.duration = 0
            else:
                self.duration = (checkout_dur-checkin).days
                print("SELF DURATION >>>>>>>>>", self.duration)
            
            if self.duration > 10:
                self.tourist_tax_nights = 10
            else:
                self.tourist_tax_nights = self.duration
            
            self.checkin = checkin
            self.checkout = checkout
        
        if self.room_id:
            print("IF ROOM ID:::::::::::::::::::::::::::::::::::: ",self.room_id)
            self.env.cr.execute("select count(*) from tms_booking_line  "
                             "where (checkin,checkout) overlaps \
                             ( timestamp %s, timestamp %s ) "
                             "and room_id = %s "
                             "and state in ('request','confirmed','pending','checkout','hosted') "
                              ,
                             (checkin_dt,
                              checkout_dt,
                              self.room_id.id
                              ))
            res = self.env.cr.fetchone()
            if res[0] > 1:
                raise ValidationError(_('You tried to create reservation in room %s that already have been reserved in this period.' % (self.room_id.name)))
            if self.pricelist_item_id:
                self.extra_beds_amount = float(self.pricelist_item_id.additional_price * self.num_extra_bed)

    @api.onchange('room_id')
    def onchange_room(self):
        if not (self.room_id):
            return {'value': {}}
        else:
            self._compute_tax_id()
            self.pricelist_item_id=False
            self.pricelist_id=False

    @api.onchange('pricelist_item_id')
    def onchange_pricelist(self):
        duration=0
        if not (self.pricelist_item_id):
            return {'value': {}}
        else:
            self.onchange_num_adults()
            self.onchange_num_children()
            room_unit_price = self.pricelist_item_id.fixed_price
            self.price_unit=room_unit_price
            if self.day_use:
                duration=1
            else:
                duration=self.duration
            total_price = duration * room_unit_price
            total_price = total_price - (total_price * (self.discount / 100))
            self.amount=total_price

    def get_num_extra_beds(self, rec_num_adults, rec_num_children):
        difference, num_extra_beds, num_people = 0, 0, 0
        num_people = rec_num_adults + rec_num_children
        if num_people <= self.pricelist_item_id.max_occupancy:
            difference = num_people - self.pricelist_item_id.max_adults
            if difference > 0:
                num_extra_beds = difference
        return num_extra_beds

    @api.onchange('num_adults')
    def onchange_num_adults(self):
        difference, num_extra_beds, num_people = 0, 0, 0
        if not self.pricelist_item_id:
            self.num_adults = 0
        else:
            self.num_adults = self.pricelist_item_id.max_adults
            num_people = self.num_adults + self.num_children
            if num_people > self.pricelist_item_id.max_occupancy:
                self.num_adults = 0
                self.num_extra_bed = self.get_num_extra_beds(self.num_adults, self.num_children)
                return {'warning': {
                    'title': 'Max Occupancy Exceeded!',
                    'message': 'Number of people exceeds the maximum occupancy for this room pricelist, which is %s!' % (
                    self.pricelist_item_id.max_occupancy)
                }
                }
            elif num_people <= self.pricelist_item_id.max_occupancy:
                difference = num_people - self.pricelist_item_id.max_adults
                if difference > 0:
                    num_extra_beds = difference
            self.num_extra_bed = num_extra_beds

    @api.onchange('num_children')
    def onchange_num_children(self):
        difference, num_extra_beds, num_people = 0, 0, 0
        if not self.pricelist_item_id:
            self.num_children = 0
        else:
            num_people = self.num_adults + self.num_children
            if num_people > self.pricelist_item_id.max_occupancy:
                self.num_children = 0
                self.num_extra_bed = self.get_num_extra_beds(self.num_adults, self.num_children)
                return {'warning': {
                    'title': 'Max Occupancy Exceeded!',
                    'message': 'Number of people exceeds the maximum occupancy for this room pricelist, which is %s!' % (
                    self.pricelist_item_id.max_occupancy)
                }
                }
            elif num_people <= self.pricelist_item_id.max_occupancy:
                difference = num_people - self.pricelist_item_id.max_adults
                if difference > 0:
                    num_extra_beds = difference
            self.num_extra_bed = num_extra_beds

    @api.onchange('num_extra_bed', 'extra_beds_amount')
    def onchange_num_extra_bed(self):
        if not self.pricelist_item_id:
            self.num_extra_bed = 0
        else:
            pricelist = self.pricelist_item_id
            extra_bed_amount_adults, extra_bed_amount_children = 0, 0
            if (pricelist.max_occupancy <= 0) or (pricelist.max_occupancy == pricelist.max_adults):
                self.num_extra_bed = 0
                self.extra_beds_amount = 0
                return {'warning': {
                                        'title': 'Beds Unavailability!',
                                        'message': 'Currently Extra Beds are not available.'
                                    }
                }
            if pricelist.max_occupancy > pricelist.max_adults:
                allowed_beds = int(pricelist.max_occupancy - pricelist.max_adults)
                if self.num_extra_bed > allowed_beds:
                    bedstring = 'bed is'
                    if allowed_beds > 1:
                        bedstring = 'beds are'
                    self.num_extra_bed = 0
                    self.extra_beds_amount = 0
                    return {'warning': {
                                        'title': 'Beds Unavailability!',
                                        'message': 'Only %s %s allowed to book.'%(str(allowed_beds), bedstring)
                                    }
                    }
                else:
                    if self.day_use:
                        self.extra_beds_amount = float(pricelist.additional_price * self.num_extra_bed) * 1
                    else:
                        self.extra_beds_amount = float(pricelist.additional_price * self.num_extra_bed)

    @api.onchange('tourist_tax_nights', 'tourist_tax_amount','tourist_tax_guests')
    def onchange_tourist_tax(self):
        self.tourist_tax_total = self.tourist_tax_nights * self.tourist_tax_amount * self.tourist_tax_guests * 1.0
        
class TMSBookingGuest(models.Model):
    _name = 'tms.booking.guest'
    _rec_name = 'partner_id'
		
    booking_line_id = fields.Many2one('tms.booking.line', 'Room')
    booking_id = fields.Many2one('tms.booking', 'Booking')
    partner_id = fields.Many2one('res.partner', 'Guest', required=True)
    reason_travel_id = fields.Many2one('tms.reason.travel', 'Reason')
    email = fields.Char(related='partner_id.email', string='Email', store=True)
    phone = fields.Char(related='partner_id.phone', string='Phone', store=True)
    mobile = fields.Char(related='partner_id.mobile', string='Mobile', store=True)
    nationality_id = fields.Many2one('res.country', 'Nationality')
    origin_id = fields.Many2one('res.country', 'Place of origin')
    state = fields.Selection(string='State', related='booking_line_id.state', store=True)

class TMSPropertyOccupancyRate(models.Model):
    _name = 'tms.property.occupancy.rate'
    _rec_name = 'property_id'
		
    property_id = fields.Many2one('tms.property', 'Property',index=True)
    reference_date = fields.Date(string='Reference Date',index=True)
    month = fields.Integer(string='Month Number',index=True)
    year = fields.Integer(string='Year',index=True)
    occupancy_rate = fields.Float(string='Occupancy Rate',index=True)
    month_string = fields.Selection([('1','January'),
                              ('2', 'February'),
                              ('3', 'March'),
                              ('4', 'April'),
                              ('5', 'May'),
                              ('6', 'June'),
                              ('7', 'July'),
                              ('8', 'August'),
                              ('9', 'September'),
                              ('10', 'October'),
                              ('11', 'November'),
                              ('12', 'December'),
                              ], 'Month')

