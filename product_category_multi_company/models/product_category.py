from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductCategory(models.Model):
    _inherit = "product.category"

    _check_company_auto = True

    company_id = fields.Many2one(
        comodel_name="res.company",
        string="Company",
        default=lambda self: self.env.company,
        index=True,
    )

    parent_id = fields.Many2one(
        check_company=True,
    )

    @api.constrains("parent_id", "company_id")
    def _check_category_company_hierarchy(self):
        """
        Ensure that a company-specific category cannot have
        descendants belonging to another company or shared categories.
        """

        for category in self:
            stack = [(category, child) for child in category.child_id]

            while stack:
                parent, child = stack.pop()

                if parent.company_id and (
                    parent.company_id != child.company_id
                ):
                    raise ValidationError(
                        _(
                            "The category %(parent)s belongs to "
                            "company %(company)s and cannot have "
                            "the child category %(child)s, which "
                            "belongs to another company or is shared."
                        ) % {
                            "parent": parent.name,
                            "company": parent.company_id.name,
                            "child": child.name,
                        }
                    )

                for descendant in child.child_id:
                    stack.append((child, descendant))