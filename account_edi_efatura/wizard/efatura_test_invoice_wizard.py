import random

from odoo import api, fields, models, Command, _
from odoo.exceptions import UserError, ValidationError


class EfaturaTestInvoiceWizard(models.TransientModel):
    _name = 'efatura.test.invoice.wizard'
    _description = 'Efatura Test Invoice Generator'

    partner_id = fields.Many2one('res.partner',string='Customer',required=True,domain="[('company_id', 'in', [False, company_id])]")
    company_id = fields.Many2one('res.company',string='Company',required=True,default=lambda self: self.env.company)
    journal_id = fields.Many2one('account.journal',string='Sales Journal',required=True,domain="[('type', '=', 'sale'), ('company_id', '=', company_id)]",default=lambda self: self._default_journal())
    product_ids = fields.Many2many('product.product',string='Products',domain="[('sale_ok', '=', True)]",help='Products that can be randomly selected for invoice lines.')
    invoice_count = fields.Integer(string='Number of Invoices',default=1,required=True)
    lines_per_invoice = fields.Integer(string='Lines per Invoice',default=10,required=True)
    quantity_min = fields.Float(string='Minimum Quantity',default=1.0,required=True)
    quantity_max = fields.Float(string='Maximum Quantity',default=10.0,required=True)
    quantity_integer = fields.Boolean(
        string='Integer Quantities',
        default=False,
        help='If enabled, quantities will be generated as integers.'
    )

    price_min = fields.Float(string='Minimum Unit Price',default=10.0,required=True)
    price_max = fields.Float(string='Maximum Unit Price',default=100.0,required=True)
    price_integer = fields.Boolean(
        string='Integer Unit Prices',
        default=False,
        help='If enabled, unit prices will be generated as integers.'
    )
    
    discount_enabled = fields.Boolean(string='Random Discount',default=False)
    discount_min = fields.Float(string='Minimum Discount (%)',default=0.0)
    discount_max = fields.Float(string='Maximum Discount (%)',default=20.0)
    tax_ids = fields.Many2many('account.tax',string='Taxes',domain="[('type_tax_use', '=', 'sale'), ('company_id', '=', company_id)]",help='Taxes applied to generated invoice lines.')
    post_invoices = fields.Boolean(string='Post Invoices',default=True,help='Automatically post generated invoices.')
    invoice_date = fields.Date(string='Invoice Date',default=fields.Date.context_today,required=True)
    reference_prefix = fields.Char(string='Reference Prefix',default='TEST-EFATURA',help='Prefix used in the invoice reference field.')
    generated_invoice_ids = fields.Many2many('account.move',string='Generated Invoices',readonly=True)
    generated_count = fields.Integer(string='Generated',compute='_compute_generated_count')


    @api.model
    def _default_journal(self):
        return self.env['account.journal'].search([
            ('type', '=', 'sale'),
            ('company_id', '=', self.env.company.id),
        ], limit=1)

    @api.depends('generated_invoice_ids')
    def _compute_generated_count(self):
        for wizard in self:
            wizard.generated_count = len(wizard.generated_invoice_ids)

    @api.constrains(
        'invoice_count',
        'lines_per_invoice',
        'quantity_min',
        'quantity_max',
        'price_min',
        'price_max',
        'discount_min',
        'discount_max',
    )
    def _check_values(self):
        for wizard in self:

            if wizard.invoice_count < 1:
                raise ValidationError(
                    _('Number of invoices must be greater than zero.')
                )

            if wizard.lines_per_invoice < 1:
                raise ValidationError(
                    _('Number of lines must be greater than zero.')
                )

            if wizard.quantity_min <= 0:
                raise ValidationError(
                    _('Minimum quantity must be greater than zero.')
                )

            if wizard.quantity_max < wizard.quantity_min:
                raise ValidationError(
                    _('Maximum quantity cannot be lower than minimum quantity.')
                )

            if wizard.price_min < 0:
                raise ValidationError(
                    _('Minimum price cannot be negative.')
                )

            if wizard.price_max < wizard.price_min:
                raise ValidationError(
                    _('Maximum price cannot be lower than minimum price.')
                )

            if wizard.discount_min < 0 or wizard.discount_max < 0:
                raise ValidationError(
                    _('Discount cannot be negative.')
                )

            if wizard.discount_max < wizard.discount_min:
                raise ValidationError(
                    _('Maximum discount cannot be lower than minimum discount.')
                )

    def _get_products(self):
        self.ensure_one()

        if self.product_ids:
            products = self.product_ids
        else:
            products = self.env['product.product'].search([
                ('sale_ok', '=', True),
            ], limit=100)

        if not products:
            raise UserError(
                _(
                    'No saleable products were found. '
                    'Please select at least one product.'
                )
            )

        return products

    def _get_random_quantity(self):
        self.ensure_one()

        if self.quantity_integer:
            return random.randint(
                int(self.quantity_min),
                int(self.quantity_max),
            )

        quantity = random.uniform(
            self.quantity_min,
            self.quantity_max,
        )

        return round(quantity, 2)

    def _get_random_price(self):
        self.ensure_one()

        if self.price_integer:
            return random.randint(
                int(self.price_min),
                int(self.price_max),
            )

        price = random.uniform(
            self.price_min,
            self.price_max,
        )

        return round(price, 2)

    def _get_random_discount(self):
        self.ensure_one()

        if not self.discount_enabled:
            return 0.0

        discount = random.uniform(
            self.discount_min,
            self.discount_max,
        )

        return round(discount, 2)

    def _prepare_invoice_line(self, product, sequence):
        self.ensure_one()

        quantity = self._get_random_quantity()
        price_unit = self._get_random_price()
        discount = self._get_random_discount()

        vals = {
            'product_id': product.id,
            'name': product.display_name,
            'quantity': quantity,
            'price_unit': price_unit,
            'discount': discount,
            'sequence': sequence,
        }

        if self.tax_ids:
            vals['tax_ids'] = [
                Command.set(self.tax_ids.ids)
            ]

        return Command.create(vals)

    def _prepare_invoice(self, invoice_number, products):
        self.ensure_one()

        invoice_lines = []

        for sequence in range(1, self.lines_per_invoice + 1):

            product = random.choice(products)

            invoice_lines.append(
                self._prepare_invoice_line(
                    product,
                    sequence,
                )
            )

        return {
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id,
            'company_id': self.company_id.id,
            'journal_id': self.journal_id.id,
            'invoice_date': self.invoice_date,
            'date': self.invoice_date,
            'ref': '{}-{:05d}'.format(
                self.reference_prefix or 'TEST-EFATURA',
                invoice_number,
            ),
            'invoice_line_ids': invoice_lines,
        }

    def action_generate(self):
        self.ensure_one()

        # Validate everything before starting
        self._check_values()

        products = self._get_products()

        invoices = self.env['account.move']

        for invoice_number in range(
            1,
            self.invoice_count + 1,
        ):

            vals = self._prepare_invoice(
                invoice_number,
                products,
            )

            invoice = self.env['account.move'].create(vals)

            invoices |= invoice

            if self.post_invoices:
                invoice.action_post()

        self.generated_invoice_ids = [
            Command.set(invoices.ids)
        ]

        # Return generated invoices
        if len(invoices) == 1:
            return {
                'type': 'ir.actions.act_window',
                'name': _('Generated Invoice'),
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': invoices.id,
                'target': 'current',
            }

        return {
            'type': 'ir.actions.act_window',
            'name': _('Generated Test Invoices'),
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [
                ('id', 'in', invoices.ids),
            ],
            'target': 'current',
        }