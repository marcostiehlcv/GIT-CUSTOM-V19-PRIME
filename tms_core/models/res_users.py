# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
import datetime

class ResUsers(models.Model):
    _inherit = "res.users"

    property_id = fields.Many2one('tms.property', 'Property')

    def tms_get_next_sequence(self, prefix, model, sequence_field, property_id=False):
        now, current_year = datetime.datetime.now(), ''
        current_year = str(now.year)
		
        if not property_id:
            raise ValidationError('Missing Required field: Property Id')
        
        if property_id:
            property = self.env['tms.property'].browse(property_id)
                        
            sequence_code = property.sequence_code
            if not sequence_code:
                raise ValidationError(_('Sequence code not found for Property %s'%(property.name)))

            sequence_format = '/'.join([prefix, sequence_code]) + '/'
            res_id = self.env[model].search([(sequence_field, 'ilike', sequence_format)], order="name desc", limit=1)
            result = self.get_next_sequence(res_id, sequence_format)

        return result

    def get_next_sequence(self, res_id, sequence_format):
        result = False
        if not res_id:
            result = sequence_format + '000001'
        else:
            last_sequence = res_id.name.split('/')[-1]
            if last_sequence.isdigit():
                new_sequence = str(int(last_sequence) + 1)
                while len(new_sequence) < 6:
                    new_sequence = '0' + new_sequence
                result = sequence_format + new_sequence
        return result

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
