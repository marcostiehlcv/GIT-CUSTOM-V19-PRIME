from datetime import datetime

from odoo import api, fields, models, _


class TouristTaxReportWizard(models.TransientModel):
    _name = "tms.tourist.tax.report.wizard"
    _description = "Tourist Tax Report Wizard"

    @api.model
    def _default_property_id(self):
        if self.env.user.property_id:
            return self.env.user.property_id
        return self.env['tms.property'].search([('company_id', '=', self.env.company.id)], limit=1)

    property_id = fields.Many2one('tms.property', 'Property', default=_default_property_id, index=True, required=True)
    date_from = fields.Date(string='Date from', required=True)
    date_to = fields.Date(string='Date to', required=True)

    def action_print_tourist_tax_report(self):
        property_id = self.read()[0].get('property_id')[0]       
        self.env.cr.execute('''  
                select tb.reservation_no as reservation_no, tbl.checkin as checkin , tbl.checkout as checkout, tbl.duration as duration, tbl.tourist_tax_guests as totla_guest , tbl.tourist_tax_total as tourist_tax_total  
                from tms_booking tb
                left join tms_booking_line tbl on (tb.id = tbl.booking_id) 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                and tb.reservation_no is not null
                order by tbl.checkin asc
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_list_reservations = self.env.cr.dictfetchall()
        
        self.env.cr.execute('''  
                select sum(tbl.tourist_tax_guests) total_guests , sum(tbl.tourist_tax_total) as tourist_tax_grand_total
                from tms_booking tb
                left join tms_booking_line tbl on (tb.id = tbl.booking_id) 
                where tbl.property_id = %s
                and tbl.state in ('confirmed','checkout','hosted')
                and TO_CHAR(tbl.checkin::DATE , 'yyyy-mm-dd') BETWEEN '%s' AND '%s'
                and tb.reservation_no is not null
                 ''' % (property_id, str(self.date_from), str(self.date_to)))
        query_grand_totals = self.env.cr.fetchone()

        data = {
            'form_data': self.read()[0],
            'list_reservations': query_list_reservations,
            'total_guests_data': query_grand_totals[0],
            'total_tourist_tax_data': query_grand_totals[1],
        }
        return self.env.ref('tms_reports.action_report_tourist_tax').report_action(self, data=data)
