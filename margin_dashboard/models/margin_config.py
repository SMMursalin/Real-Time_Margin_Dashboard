from odoo import api, fields, models


class MarginConfig(models.Model):
    _name = 'margin.config'
    _description = 'Margin Configuration'
    _rec_name = 'name'

    name = fields.Char('Configuration Name', required=True)
    overhead_type = fields.Selection([
        ('percentage', 'Percentage of Cost'),
        ('fixed', 'Fixed per Unit')
    ], default='percentage', required=True)
    overhead_value = fields.Float('Overhead Value', required=True, default=15.0)

    # Make these fields optional in case product.category doesn't have the expected fields
    product_category_ids = fields.Many2many(
        'product.category',
        string='Product Categories',
        help='Leave empty to apply to all products'
    )

    # Make analytical accounts optional too
    analytical_account_ids = fields.Many2many(
        'account.analytic.account',
        string='Analytical Accounts',
        help='Leave empty to apply to all analytical accounts'
    )

    active = fields.Boolean(default=True)

    @api.model
    def get_overhead_for_product(self, product_id, category_id=None):
        """Helper method to get overhead configuration for a product"""
        domain = [('active', '=', True)]

        # First try to find config specific to the product category
        if category_id:
            specific_config = self.search(domain + [('product_category_ids', 'in', [category_id])], limit=1)
            if specific_config:
                return specific_config

        # Fallback to general config (no specific categories)
        general_config = self.search(domain + [('product_category_ids', '=', False)], limit=1)
        if general_config:
            return general_config

        # Create default config if none exists
        default_config = self.create({
            'name': 'Default Configuration',
            'overhead_type': 'percentage',
            'overhead_value': 15.0
        })
        return default_config