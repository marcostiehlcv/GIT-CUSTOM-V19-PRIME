# -*- coding: utf-8 -*-
###############################################################################
#
#    Prime Consulting, SA
#
###############################################################################
from odoo import api, fields, models, _
import logging
from odoo.exceptions import AccessError, UserError, ValidationError

_logger = logging.getLogger(__name__)

class AccountAccount(models.Model):
    _inherit = "account.account"

    account_type = fields.Selection(selection_add=[
        ('view', 'View Type')
    ], ondelete={'view': 'cascade'})
    internal_group = fields.Selection(selection_add=[
        ('view', 'View Type')
    ], ondelete={'view': 'cascade'})
    
    @api.model
    def _move_domain_get(self, domain=None):
        context = dict(self.env.context or {})
        domain = domain and safe_eval(str(domain)) or []
        
        date_field = 'date'
        if context.get('aged_balance'):
            date_field = 'date_maturity'
        if context.get('date_to'):
            domain += [(date_field, '<=', context['date_to'])]
        if context.get('date_from'):
            if not context.get('strict_range'):
                domain += ['|', (date_field, '>=', context['date_from']), ('account_id.include_initial_balance', '=', True)]
            elif context.get('initial_bal'):
                domain += [(date_field, '<', context['date_from'])]
            else:
                domain += [(date_field, '>=', context['date_from'])]

        if context.get('journal_ids'):
            domain += [('journal_id', 'in', context['journal_ids'])]

        state = context.get('state')
        if state and state.lower() != 'all':
            domain += [('move_id.state', '=', state)]

        '''if context.get('company_id'):
            domain += [('company_id', '=', context['company_id'])]'''

        if 'company_ids' in context:
            domain += [('company_ids', 'in', context['company_ids'])]

        if context.get('reconcile_date'):
            domain += ['|', ('reconciled', '=', False), '|', ('matched_debit_ids.create_date', '>', context['reconcile_date']), ('matched_credit_ids.create_date', '>', context['reconcile_date'])]

        return domain
    
    
    @api.depends('move_line_ids','move_line_ids.amount_currency','move_line_ids.debit','move_line_ids.credit')
    def compute_values(self):
        default_domain = self._move_domain_get()
        for account in self:
            balance = 0.0
            credit = 0.0
            debit = 0.0
            
            try:
                sub_accounts = self.with_context({'show_parent_account':True}).search([('id','child_of',[account.id])])
                search_domain = default_domain[:]
                search_domain.insert(0,('account_id','in',sub_accounts.ids))
                search_domain.insert(0,('parent_state','!=','draft'))
                for aml in self.env['account.move.line'].search(search_domain):
                    balance += aml.debit - aml.credit
                    credit += aml.credit
                    debit += aml.debit
            except Exception:
                pass
            account.balance = balance
            account.credit = credit
            account.debit = debit
    
    move_line_ids = fields.One2many('account.move.line','account_id','Journal Entry Lines')
    balance = fields.Float(compute="compute_values", digits='Product Price', string='Balance')
    credit = fields.Float(compute="compute_values",digits='Product Price', string='Credit')
    debit = fields.Float(compute="compute_values",digits='Product Price', string='Debit')
    parent_id = fields.Many2one('account.account','Parent Account',ondelete="set null",index=True)
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many('account.account','parent_id', 'Child Accounts')
    sequence = fields.Integer('Sequence', index=1)
    old_account = fields.Boolean('Old Account', index=1,default=False)
    account_code = fields.Char('Account Code', index=1)
    
    
    _parent_name = "parent_id"
    _parent_store = True
    #_parent_order = 'code, name'
    _order = 'sequence'

    def update_account_codes(self):
        accounts = self.env['account.account'].search([])
        count = 0
        for rec in accounts:
            if rec.account_code:
                rec.write({'code':rec.account_code})
                count += 1
                print("COUNT::::::::::::::::::::::::::::::::::::::: ",count)

    '''def update_wrong_accounts(self):
        accounts = self.env['account.account'].search([('code','in',['12100003','12100001','999999','12100000','999001','999002','15310000','12100002'])])
        print("LEN ACCOUNTS::::::::::::::::::::::::::::::::::: ",len(accounts))
        count = 0
        for rec in accounts:
            account_name,account_code,account_parent_id,can_delete='','',False,False
            if rec.code == '12100003':
                account_obj = self.env['account.account'].search([('code','=','22111')],limit=1)
                account_name = 'Pagamentos emitidos, não compensados'
                account_code = '221119999'                
                account_parent_id = account_obj.id
            elif rec.code == '12100001':
                account_obj = self.env['account.account'].search([('code','=','121000001')],limit=1)
                account_name = 'Pagamentos'
                account_code = '121000001'
                can_delete = True
            elif rec.code == '999999':
                account_obj = self.env['account.account'].search([('code','=','5512')],limit=1)
                account_name = 'Pagamentos'
                account_code = '551200001'
                account_parent_id = account_obj.id
            elif rec.code == '12100000':
                account_obj = self.env['account.account'].search([('code','=','153100001')],limit=1)
                account_name = 'Pagamentos'
                account_code = '153100001'
                can_delete = True
            elif rec.code == '999001':
                account_obj = self.env['account.account'].search([('code','=','7848')],limit=1)
                account_name = 'Pagamentos'
                account_code = '784800001'
                account_parent_id = account_obj.id
            elif rec.code == '999002':
                account_obj = self.env['account.account'].search([('code','=','782')],limit=1)
                account_name = 'Pagamentos'
                account_code = '782000001'
                account_parent_id = account_obj.id
            elif rec.code == '15310000':
                account_obj = self.env['account.account'].search([('code','=','722')],limit=1)
                account_name = 'Pagamentos'
                account_code = '722000001'
                account_parent_id = account_obj.id
            elif rec.code == '12100002':
                account_obj = self.env['account.account'].search([('code','=','21111')],limit=1)
                account_name = 'Pagamentos'
                account_code = '211110999'
                account_parent_id = account_obj.id

            if account_obj:
                if not account_parent_id:
                    account_parent_id = account_obj.parent_id.id

                if can_delete:
                    account_obj.unlink()
            
            self.env.cr.commit()
            rec.write({'name':account_name,'code':account_code,'parent_id':account_parent_id})
            count += 1
            print("COUNT::::::::::::::::::::::::::::::::::::::: ",count)'''

    def update_wrong_accounts(self):
        accounts = self.env['account.account'].search([('code','in',['120002','120003','120004','120005','153001','999001','999002','999999'])])
        print("LEN ACCOUNTS::::::::::::::::::::::::::::::::::: ",len(accounts))
        count = 0
        for rec in accounts:
            account_name,account_code,account_parent_id,can_delete='','',False,False
            if rec.code == '12100003':
                account_obj = self.env['account.account'].search([('code','=','22111')],limit=1)
                account_name = 'Pagamentos emitidos, não compensados'
                account_code = '221119999'                
                account_parent_id = account_obj.id
            elif rec.code == '12100001':
                account_obj = self.env['account.account'].search([('code','=','121000001')],limit=1)
                account_name = 'Pagamentos'
                account_code = '121000001'
                can_delete = True
            elif rec.code == '999999':
                account_obj = self.env['account.account'].search([('code','=','5512')],limit=1)
                account_name = 'Pagamentos'
                account_code = '551200001'
                account_parent_id = account_obj.id
            elif rec.code == '12100000':
                account_obj = self.env['account.account'].search([('code','=','153100001')],limit=1)
                account_name = 'Pagamentos'
                account_code = '153100001'
                can_delete = True
            elif rec.code == '999001':
                account_obj = self.env['account.account'].search([('code','=','7848')],limit=1)
                account_name = 'Pagamentos'
                account_code = '784800001'
                account_parent_id = account_obj.id
            elif rec.code == '999002':
                account_obj = self.env['account.account'].search([('code','=','782')],limit=1)
                account_name = 'Pagamentos'
                account_code = '782000001'
                account_parent_id = account_obj.id
            elif rec.code == '15310000':
                account_obj = self.env['account.account'].search([('code','=','722')],limit=1)
                account_name = 'Pagamentos'
                account_code = '722000001'
                account_parent_id = account_obj.id
            elif rec.code == '12100002':
                account_obj = self.env['account.account'].search([('code','=','21111')],limit=1)
                account_name = 'Pagamentos'
                account_code = '211110999'
                account_parent_id = account_obj.id

            if account_obj:
                if not account_parent_id:
                    account_parent_id = account_obj.parent_id.id

                if can_delete:
                    account_obj.unlink()
            
            self.env.cr.commit()
            rec.write({'name':account_name,'code':account_code,'parent_id':account_parent_id})
            count += 1
            print("COUNT::::::::::::::::::::::::::::::::::::::: ",count)
    
    @api.model_create_multi
    def create(self, vals_list):
        accounts = super().create(vals_list)

        company_ids = set(accounts.mapped('company_ids').ids)

        if company_ids:
            self._recompute_accounts_sequence(company_ids)

        return accounts

    # ---------------------------------------------------------
    # WRITE
    # ---------------------------------------------------------

    def write(self, vals):
        # Only these fields can affect the account ordering.
        ordering_fields = {
            'parent_id',
            'code',
            'company_ids',
            'old_account',
        }

        affected_companies = set()

        if ordering_fields.intersection(vals):
            affected_companies.update(self.mapped('company_ids').ids)

        result = super().write(vals)

        if ordering_fields.intersection(vals):
            affected_companies.update(self.mapped('company_ids').ids)

            if affected_companies:
                self._recompute_accounts_sequence(affected_companies)

        return result

    # ---------------------------------------------------------
    # UPDATE ACCOUNT SEQUENCE
    # ---------------------------------------------------------

    def _recompute_accounts_sequence(self, company_ids=None):

        if not company_ids:
            return

        Account = self.env['account.account'].sudo()

        for company_id in company_ids:

            accounts = Account.search([
                ('company_ids', 'in', [company_id]),
            ])

            if not accounts:
                continue

            # Build the hierarchy in memory.
            children_by_parent = {}

            for account in accounts:
                parent_id = account.parent_id.id or False

                children_by_parent.setdefault(
                    parent_id, self.env['account.account']
                )

                children_by_parent[parent_id] |= account

            # Sort accounts by code.
            for parent_id in children_by_parent:
                children_by_parent[parent_id] = children_by_parent[
                    parent_id
                ].sorted(key=lambda a: (a.code or '', a.id))

            # Get root accounts.
            root_accounts = children_by_parent.get(
                False, self.env['account.account']
            ).filtered(lambda a: not a.old_account)

            ordered_accounts = []
            visited = set()

            def traverse(account):
                if account.id in visited:
                    return

                visited.add(account.id)
                ordered_accounts.append(account)

                for child in children_by_parent.get(
                    account.id, self.env['account.account']
                ):
                    traverse(child)

            # Traverse the complete hierarchy.
            for root in root_accounts:
                traverse(root)

            # Update sequence.
            for sequence, account in enumerate(
                ordered_accounts, start=1
            ):
                if account.sequence != sequence:
                    account.write({
                        'sequence': sequence,
                    })

        return True

    def unlink(self):
        view_accounts = self.filtered(
            lambda account: account.account_type == 'view'
        )

        if view_accounts:
            companies = view_accounts.mapped('company_ids')

            for company in companies:
                company_accounts = view_accounts.filtered(
                    lambda account: company in account.company_ids
                )

                if not company.can_delete_view_account:
                    raise UserError(_(
                        "You cannot delete view accounts for company '%s'. "
                        "Enable the option 'Can Delete View Accounts' "
                        "in the company settings first.",
                        company.name,
                    ))

        return super().unlink()
        
class AccountJournal(models.Model):
    _inherit = "account.journal"
    
    @api.model
    def _prepare_liquidity_account(self, name, company, currency_id, type):
        res = super(AccountJournal, self)._prepare_liquidity_account(name, company, currency_id, type)
        # Seek the next available number for the account code
        code_digits = company.accounts_code_digits or 0
        if type == 'bank':
            account_code_prefix = company.bank_account_code_prefix or ''
        else:
            account_code_prefix = company.cash_account_code_prefix or company.bank_account_code_prefix or ''

        liquidity_type = self.env.ref('account_parent.data_account_type_view')
        parent_id = self.env['account.account'].search([('code','=',account_code_prefix),
                                                        ('company_ids','in',company.id),('user_type_id','=',liquidity_type.id)], limit=1)
        
        if parent_id:
            res.update({'parent_id':parent_id.id})
        return res

