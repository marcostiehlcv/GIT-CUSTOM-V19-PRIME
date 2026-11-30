from datetime import datetime

from odoo import api, fields, models, _


class AgeGroupReportWizard(models.TransientModel):
    _name = "tms.bookings.report.wizard"
    _description = "Bookings Report Wizard"

    @api.model
    def _default_property_id(self):
        if self.env.user.property_id:
            return self.env.user.property_id
        return self.env['tms.property'].search([('company_id', '=', self.env.company.id)], limit=1)

    property_id = fields.Many2one('tms.property', 'Property', default=_default_property_id, index=True, required=True)
    date_from = fields.Date(string='Date from', required=True)
    date_to = fields.Date(string='Date to', required=True)

    def action_print_bookings_report(self):
        lang = self.env.user.lang

        country_lang = 'pt_PT' if lang == 'pt_PT' else 'en_US'
        property_id = self.read()[0].get('property_id')[0]
        self.env.cr.execute(""" 
                select
                coalesce (rp.name, 'ND') as Guests,
                pt.name->>'%s' as room, 
                tbc."name" as conditions,
                TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') as checkin,
                TO_CHAR(tbl.checkout ::DATE , 'yyyy-mm-dd') as checkout,
                tbl.duration as duration
                from tms_booking_line tbl
                left join tms_booking tb on tb.id = tbl.booking_id 
                left join tms_room tr on tr.id = tbl.room_id 
                left join product_product pp on pp.id = tr.product_id 
                left join product_template pt on pt.id = pp.product_tmpl_id 
                left join tms_booking__line_res_partner_rel tblrpr on tblrpr.booking_line_id = tbl.id
                left join tms_booking_condition tbc on tbc.id = tbl.booking_condition_id 
                left join res_partner rp on rp.id = tblrpr.partner_id 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                order by tbl.checkin asc
                """%(country_lang,property_id, str(self.date_from), str(self.date_to)))
        query_data = self.env.cr.dictfetchall()

        self.env.cr.execute(""" 
                select
                count(*)
                from tms_booking_line tbl
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                """%(property_id, str(self.date_from), str(self.date_to)))
        query_total_bookings_data = self.env.cr.fetchone()

        data = {
            'form_data': self.read()[0],
            'bookings_data': query_data,
            'total_bookings': query_total_bookings_data[0],
        }
        return self.env.ref('tms_reports.action_report_bookings').report_action(self, data=data)
