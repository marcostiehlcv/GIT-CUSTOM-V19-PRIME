from datetime import datetime

from odoo import api, fields, models, _


class AgeGroupReportWizard(models.TransientModel):
    _name = "tms.rooms.report.wizard"
    _description = "Age Group Report Wizard"

    @api.model
    def _default_property_id(self):
        if self.env.user.property_id:
            return self.env.user.property_id
        return self.env['tms.property'].search([('company_id', '=', self.env.company.id)], limit=1)

    property_id = fields.Many2one('tms.property', 'Property', default=_default_property_id, index=True, required=True)
    date_from = fields.Date(string='Date from', required=True)
    date_to = fields.Date(string='Date to', required=True)

    def action_print_rooms_report(self):
        lang = self.env.user.lang

        country_lang = 'pt_PT' if lang == 'pt_PT' else 'en_US'
        property_id = self.read()[0].get('property_id')[0]
        self.env.cr.execute('''  
                select
                pt.name->>'%s' as room,
                count(*) as total
                from tms_booking_line tbl
                left join tms_room tr on tr.id = tbl.room_id 
                left join product_product pp on pp.id = tr.product_id 
                left join product_template pt on pt.id = pp.product_tmpl_id 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                group by 1
                 ''' % (country_lang,property_id, str(self.date_from), str(self.date_to)))
        query_bookings_by_room_data = self.env.cr.dictfetchall()

        self.env.cr.execute('''  
                select
                pc."name" as room_type,
                count(*) as total
                from tms_booking_line tbl
                left join tms_room tr on tr.id = tbl.room_id 
                left join product_category pc on pc.id = tr.room_type_id 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                group by 1
                order by 2 desc
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_bookings_by_room_typology_data = self.env.cr.dictfetchall()

        self.env.cr.execute('''  
                select
                tbc."name" as booking_condition,
                count(*) as total
                from tms_booking_line tbl
                left join tms_booking_condition tbc on tbc.id = tbl.booking_condition_id 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                group by 1
                order by 2 desc
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_bookings_by_conditions_data = self.env.cr.dictfetchall()

        total_bookings = self.env['tms.booking.line'].search_count(
            [('state', 'in', ['confirmed', 'pending', 'checkout', 'hosted'])])

        data = {
            'form_data': self.read()[0],
            'bookings_by_rooms_data': query_bookings_by_room_data,
            'bookings_by_room_typology_data': query_bookings_by_room_typology_data,
            'bookings_by_conditions_data': query_bookings_by_conditions_data,
            'total_bookings': total_bookings,
        }
        return self.env.ref('tms_reports.action_report_rooms').report_action(self, data=data)
