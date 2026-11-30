# -*- coding: utf-8 -*-
# Copyright 2016 Onestein (<http://www.onestein.eu>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from lxml import etree

from odoo import api, fields, models, tools, SUPERUSER_ID, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval
from odoo.tools.translate import _
from datetime import datetime, date

import re


re_digits_nondigits = re.compile(r'\d+|\D+')

def _commafy(s):
            r = []
            for i, c in enumerate(reversed(s)):
                if i and (not (i % 3)):
                    r.insert(0, '.')
                r.insert(0, c)
            return ''.join(r)

def FormatWithCommas(value):
            format = '%.2f'
            parts = re_digits_nondigits.findall(format % (value,))
            for i in xrange(len(parts)):
                s = parts[i]
                if s.isdigit():
                    parts[i] = _commafy(s)
                    break
            return ''.join(parts)

def SeparaCommas(value):
            res  = str(FormatWithCommas(value)).split('.')
            result=''
            size=len(res)
            j = []
            for i in range (0,size):
                     j.append(i)
                     if i == 0:
                           result +=res[i]
                     elif  (i +1) == size:
                           result += '$'+res[i]
                     else:
                           result +='.'+res[i]
                    
            return result

# Portuguese added by AMA
# Updated by NSS 
#-------------------------------------------------------------

to_19_pt = ( 'Zero',  'Um',   'Dois',  u'Três', 'Quatro',   'Cinco',   'Seis',
          'Sete', 'Oito', 'Nove', 'Dez',   'Onze', 'Doze', 'Treze',
          'Quatorze', 'Quinze', 'Dezasseis', 'Dezassete', 'Dezoito', 'Dezanove' )
tens_pt  = ( 'Vinte', 'Trinta', 'Quarenta', 'Cinquenta', 'Sessenta', 'Setenta', 'Oitenta', 'Noventa')
cent_pt  = ('Cento','Duzentos','Trezentos','Quatrocentos','Quinhentos','Seiscentos','Setecentos','Oitocentos','Novecentos')
denom_pt = ( '',
          'Mil',     u'Milhão',     u'Milhões',         'Milhares',       u'Bilhão',       u'Bilhões',       u'Quadriliões',
          'Quintilião', u'Sextilião',      u'Septilião',    u'Octilião',      u'Nonilião',
          'Décilião',    'Undecilião',     'Duodecilião',  'Tredecilião',   'Quatuordecilião',
          'Sexdecilião', 'Septendecilião', 'Octodecilião', 'Icosilião', 'Vigintilião' )

# convert a value < 100 to Portuguese.
def _convert_nn_pt(val):
    if val < 20:
        return to_19_pt[val]
    for (dcap, dval) in ((k, 20 + (10 * v)) for (v, k) in enumerate(tens_pt)):
        if dval + 10 > val:
            if val % 10:
                return dcap + ' e ' + to_19_pt[val % 10]
            return dcap

# convert a value < 1000 to portuguese, special cased because it is the level that kicks 
# off the < 100 special case.  The rest are more general.  This also allows you to
# get strings in the form of 'forty-five hundred' if called directly.
def _convert_nnn_pt(val):
    word = ''
    (mod, rem) = (val % 100, val // 100)
    if rem > 0:
        if rem in[1,2,3,4,5,6,7,8,9] and mod == 0:
            if rem == 1:
                word = 'Cem'
            else:
                word = cent_pt [rem-1] #'Cem'
        else:
            word = cent_pt [rem-1] #to_19_pt[rem] + ' Cento'
            
        if mod > 0:
            word = word + ' e '
    if mod > 0:
        word = word + _convert_nn_pt(mod)
    return word

def portuguese_number(val):
    if val < 100:
        return _convert_nn_pt(val)
    if val < 1000:
         return _convert_nnn_pt(val)
    for (didx, dval) in ((v - 1, 1000 ** v) for v in range(len(denom_pt))):
        if dval > val:
            mod = 1000 ** didx
            l = val // mod
            r = val - (l * mod)
            if l == 1 and denom_pt[didx] == 'Mil':
                ret = denom_pt[didx]
            else:
                ret = _convert_nnn_pt(l) + ' ' + denom_pt[didx]    
            if r > 0:
                ret = ret + ', ' + portuguese_number(r)
            return ret

def amount_to_text_pt(number, currency):
    number = '%.2f' % number
    units_name = currency
    list = str(number).split('.')
    start_word = portuguese_number(abs(int(list[0])))
    end_word = portuguese_number(int(list[1]))
    cents_number = int(list[1])
    cents_name = (cents_number > 1) and ' e Cêntimos' or ' e Cêntimos'
    final_result = start_word +' '+units_name 
    return final_result

def amount_text(amount,currency_name):
    if currency_name == 'EUR':
        moeda = amount_to_text_pt(int(amount),'euros')
    else:
        moeda = amount_to_text_pt(int(amount),'escudos')
    return  moeda


class TMSBookingFolio(models.Model):
    _inherit = 'tms.booking.folio'

    def action_print(self):
        return self.env.ref('tms_reports.action_report_tms_booking_folio').report_action(self)

    def get_amount_in_words(self, amount=0.0,currency_name=''):
        rec_amount = float(amount)
        amount_in_words = str(amount_text(rec_amount,currency_name))
        return amount_in_words or '-'

    def get_int_amount(self, amount):
        rec_amount = int(float(amount))
        amount_in_words = str(rec_amount)
        return amount_in_words or '-'

    def action_folio_send(self):
        ''' Opens a wizard to compose an email, with relevant mail template loaded by default '''
        self.ensure_one()
        template_id = self.env.ref('tms_reports.tms_folio_email_template').id
        lang = self.env.context.get('lang')
        template = self.env['mail.template'].browse(template_id)
        if template.lang:
            lang = template._render_lang(self.ids)[self.id]
        ctx = {
            'default_model': 'tms.booking.folio',
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            #'custom_layout': "mail.mail_notification_paynow",
            'proforma': self.env.context.get('proforma', False),
            'force_email': True,
            'model_description': self.with_context(lang=lang).type_name,
        }
        return {
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(False, 'form')],
            'view_id': False,
            'target': 'new',
            'context': ctx,
        }

    def get_total_amount_reports(self):
        total_amount = self.amount_total
        total_amount_str = '{:0,.2f}'.format(total_amount)
        
        if self.partner_id.lang == 'en_US':
            total_amount_str = total_amount_str + ' CVE'
        elif self.partner_id.lang == 'pt_PT':
            total_amount_str = total_amount_str.replace('.','#')
            total_amount_str = total_amount_str.replace(',','.')
            total_amount_str = total_amount_str.replace('#',',')
            total_amount_str = total_amount_str + ' CVE'
        return total_amount_str
