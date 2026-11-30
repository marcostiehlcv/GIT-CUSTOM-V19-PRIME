from datetime import datetime

from odoo import api, fields, models, _


class GuestsReportWizard(models.TransientModel):
    _name = "tms.guests.report.wizard"
    _description = "Guests Report Wizard"

    @api.model
    def _default_property_id(self):
        if self.env.user.property_id:
            return self.env.user.property_id
        return self.env['tms.property'].search([('company_id', '=', self.env.company.id)], limit=1)

    property_id = fields.Many2one('tms.property', 'Property', default=_default_property_id, index=True, required=True)
    date_from = fields.Date(string='Date from', required=True)
    date_to = fields.Date(string='Date to', required=True)

    def action_print_guests_report(self):
        lang = self.env.user.lang

        country_lang = 'pt_PT' if lang == 'pt_PT' else 'en_US'
        property_id = self.read()[0].get('property_id')[0]
        self.env.cr.execute('''  
                select
                coalesce (sum(case 
                    when date_part('year', age(rp.birthday))<=20 then 1
                    else 0
                end), 0) as less_20, 
                coalesce (sum(case 
                    when date_part('year', age(rp.birthday))>=21 and date_part('year', age(rp.birthday))<=35 then 1
                    else 0
                end), 0) as range_21_35,
                coalesce (sum(case 
                    when date_part('year', age(rp.birthday))>=36 and date_part('year', age(rp.birthday))<=50 then 1
                    else 0
                end), 0) as range_36_50,
                coalesce (sum(case 
                    when date_part('year', age(rp.birthday))>=51 and date_part('year', age(rp.birthday))<=65 then 1
                    else 0
                end), 0) as range_51_65,
                coalesce (sum(case 
                    when date_part('year', age(rp.birthday))>=66 then 1
                    else 0
                end), 0) as more_65
                    from tms_booking_line tbl
                    left join tms_booking__line_res_partner_rel tblrpr on tblrpr.booking_line_id = tbl.id
                    left join res_partner rp on rp.id = tblrpr.partner_id 
                    where tbl.property_id = %s
                    and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                    and tbl.state in ('confirmed','pending','checkout','hosted')
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_data = self.env.cr.dictfetchall()

        self.env.cr.execute('''  
                select
                coalesce (rc."name", 'ND') as country,
                count(rp.id) as total_partners
                from tms_booking_line tbl
                left join tms_booking__line_res_partner_rel tblrpr on tblrpr.booking_line_id = tbl.id
                left join res_partner rp on rp.id = tblrpr.partner_id 
                left join res_country rc on rc.id = rp.country_id 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                and rp.id is not null
                group by 1
                order by 2 desc
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_guests_country_data = self.env.cr.dictfetchall()

        self.env.cr.execute('''  
              select
                count(rp.id) total_guests
                from tms_booking_line tbl
                left join tms_booking__line_res_partner_rel tblrpr on tblrpr.booking_line_id = tbl.id
                left join res_partner rp on rp.id = tblrpr.partner_id 
                left join res_country rc on rc.id = rp.country_id 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','pending','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_total_guests_data = self.env.cr.fetchone()


        data = {
            'form_data': self.read()[0],
            'age_group_data': query_data,
            'guests_country_data': query_guests_country_data,
            'total_guests_data': query_total_guests_data[0],
        }
        return self.env.ref('tms_reports.action_report_guests').report_action(self, data=data)
