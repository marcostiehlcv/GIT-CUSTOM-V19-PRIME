# -*- coding: utf-8 -*-
#############################################################################
#
#    Prime Consulting, SA
#
#############################################################################

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

import logging
_logger = logging.getLogger(__name__)

_eu_country_vat = {
    'GR': 'EL'
}


_ref_my_vat = {
    'al': 'ALJ91402501L',
    'ar': 'AR200-5536168-2 or 20055361682',
    'at': 'ATU12345675',
    'au': '83 914 571 673',
    'be': 'BE0477472701',
    'bg': 'BG1234567892',
    'ch': 'CHE-123.456.788 TVA or CH TVA 123456',  # Swiss by Yannick Vaucher @ Camptocamp
    'cl': 'CL76086428-5',
    'co': 'CO213123432-1 or CO213.123.432-1',
    'cv': 'CV123456789',
    'cy': 'CY10259033P',
    'cz': 'CZ12345679',
    'de': 'DE123456788',
    'dk': 'DK12345674',
    'do': 'DO1-01-85004-3 or 101850043',
    'ec': 'EC1792060346-001',
    'ee': 'EE123456780',
    'el': 'EL12345670',
    'es': 'ESA12345674',
    'fi': 'FI12345671',
    'fr': 'FR23334175221',
    'gb': 'GB123456782',
    'gr': 'GR12345670',
    'hu': 'HU12345676',
    'hr': 'HR01234567896',  # Croatia, contributed by Milan Tribuson
    'ie': 'IE1234567FA',
    'in': "12AAAAA1234AAZA",
    'is': 'IS062199',
    'it': 'IT12345670017',
    'lt': 'LT123456715',
    'lu': 'LU12345613',
    'lv': 'LV41234567891',
    'mc': 'FR53000004605',
    'mt': 'MT12345634',
    'mx': 'MXGODE561231GR8 or GODE561231GR8',
    'nl': 'NL123456782B90',
    'no': 'NO123456785',
    'pe': '10XXXXXXXXY or 20XXXXXXXXY or 15XXXXXXXXY or 16XXXXXXXXY or 17XXXXXXXXY',
    'pl': 'PL1234567883',
    'pt': 'PT123456789',
    'ro': 'RO1234567897',
    'rs': 'RS101134702',
    'ru': 'RU123456789047',
    'se': 'SE123456789701',
    'si': 'SI12345679',
    'sk': 'SK2022749619',
    'sm': 'SM24165',
    'tr': 'TR1234567890 (VERGINO) or TR17291716060 (TCKIMLIKNO)'  # Levent Karakas @ Eska Yazilim A.S.
}

class res_partner(models.Model):
    _inherit = "res.partner"
    _name = "res.partner"
    
    nif = fields.Char(string='NIF', required=False, help='Fiscal Identification Number')
    document_number = fields.Char(string='Document Number', required=False, help='Document Number') 
    birthday = fields.Date(string='Birthday')
    business_idea = fields.Text(string='Business Idea')
    activity_sector = fields.Selection([('agriculture','Agriculture')
	,('commerce','Commerce'),('industry','Industry')
	,('services','Services'),('hotels','Hotels')
	,('hospital','Hospital'),('restoration','Restoration')
	,('transportation','Transportation'),('naval_industry','Naval Industry')],'Activity Sector')
    dns = fields.Char(string='DNS', size=300,help='DNS')
    mobile = fields.Char(string='Mobile')
    fax = fields.Char(string='Fax')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    same_vat_partner_id = fields.Many2one('res.partner', string='Partner with same Tax ID', compute='_compute_same_vat_partner_id', store=False)
    same_company_registry_partner_id= fields.Many2one('res.partner', string='Partner with same Company Registry', compute='_compute_same_vat_partner_id', store=False)

    @api.onchange('vat')
    def _onchange_vat(self):
        _logger.info("ONCHANGE VAT:::::::::::::::::::::::::::")
        for rec in self:
            if rec.vat:
                #print("ANTES LOWER::::::::::::::::::::::::::")
                vat_country, vat_number = self.vat[:2].lower(), self.vat[2:].replace(' ', '')
                #print("DEPOIS LOWER::::::::::::::::::::::::::")
                rec.nif = vat_number

    '''@api.constrains('vat', 'country_id')
    def check_vat(self):
        if self.env.context.get('company_id'):
            company = self.env['res.company'].browse(self.env.context['company_id'])
        else:
            company = self.env.company
        if company.vat_check_vies:
            # force full VIES online check
            check_func = self.vies_vat_check
        else:
            # quick and partial off-line checksum validation
            check_func = self.simple_vat_check
        for partner in self:
            if not partner.vat:
                continue
            #check with country code as prefix of the TIN
            vat_country, vat_number = self._split_vat(partner.vat)
            country_code = partner.commercial_partner_id.country_id.code
            #print("COUNTRY CODE:::::::::::::::::::::::::: ",country_code)
            #print("VAT COUNTRY:::::::::::::::::::::::::: ",vat_country)
            #print("VAT NUMBER:::::::::::::::::::::::::: ",vat_number)
            if country_code:
                if country_code.lower() == 'cv':
                    #print("#1:::::::::::::::::::::::::: ",len(vat_number))
                    #print("#2:::::::::::::::::::::::::: ",len(vat_country))
                    if vat_country.lower() != 'cv' or len(vat_number) != 9:
                        vat_no = "'CC##' (CC=Country Code, ##=VAT Number)"
                        vat_no = _ref_my_vat.get(country_code.lower()) or vat_no
                        error_msg = _(
                            'The VAT number [%(vat)s] for partner [%(name)s] does not seem to be valid. \nNote: the expected format is %(format)s',
                            vat=self.vat,
                            name=self.name,
                            format=vat_no
                        )
                        raise ValidationError(error_msg)'''

    @api.model_create_multi
    def create(self, vals_list):
        """Set company nif of contacts"""
        # Obter todos os parent_ids únicos para fazer browse em batch
        parent_ids = list({v.get('parent_id') for v in vals_list if v.get('parent_id')})
        
        # Criar mapeamento de parent_id -> nif
        parent_nif_map = {}
        if parent_ids:
            parents = self.browse(parent_ids)
            parent_nif_map = {p.id: p.nif or 0 for p in parents}
        
        # Processar cada registo
        for vals in vals_list:
            parent_id = vals.get('parent_id')
            if parent_id:
                vals['nif'] = parent_nif_map.get(parent_id, 0)
            vals['company_id'] = self.env.company.id
            
        return super().create(vals_list)
    
    @api.model
    def cron_update_contacts_nif(self):
        """Scheculer function to set company nif on all its contacts
        """
        partners = self.search([('is_company','=',True), ('nif','!=',0)])
        for partner in partners:
            for contact in partner.child_ids:
                contact.write({'nif': partner.nif})

    @api.depends('vat', 'company_id', 'company_registry', 'country_id')
    def _compute_same_vat_partner_id(self):
        for partner in self:
            # use _origin to deal with onchange()
            partner_id = partner._origin.id
            # active_test = False because if a partner has been deactivated you still want to raise the error,
            # so that you can reactivate it instead of creating a new one, which would lose its history.
            Partner = self.with_context(active_test=False).sudo()
            vats = [partner.vat]
            should_check_vat = partner.vat and len(partner.vat) != 1

            if should_check_vat and partner.country_id and 'EU_PREFIX' in partner.country_id.country_group_codes:
                if partner.vat[:2].isalpha():
                    vats.append(partner.vat[2:])
                else:
                    vats.append(partner.country_id.code + partner.vat)
                    if new_code := EU_EXTRA_VAT_CODES.get(partner.country_id.code):
                        vats.append(new_code + partner.vat)
            domain = [
                ('vat', 'in', vats),
            ]
            if partner.country_id:
                domain += [('country_id', 'in', [partner.country_id.id, False])]
            if partner.company_id:
                domain += [('company_id', '=', partner.company_id.id)]
            if partner_id:
                domain += [('id', '!=', partner_id), '!', ('id', 'child_of', partner_id)]
            # For VAT number being only one character, we will skip the check just like the regular check_vat

            print("DOMAIN:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: - ",domain)

            partner.same_vat_partner_id = should_check_vat and not partner.parent_id and Partner.search(domain, limit=1)
            # check company_registry
            domain = [
                ('company_registry', '=', partner.company_registry),
                ('company_id', '=', partner.company_id.id),
            ]
            if partner_id:
                domain += [('id', '!=', partner_id), '!', ('id', 'child_of', partner_id)]

            print("DOMAIN:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: - ",domain)

            partner.same_company_registry_partner_id = bool(partner.company_registry) and not partner.parent_id and Partner.search(domain, limit=1)
            print("SAME PARTNER VAT:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: - ",partner.same_vat_partner_id)
            print("SAME COMPANY REGISTRY:::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::::: - ",partner.same_company_registry_partner_id)
            
