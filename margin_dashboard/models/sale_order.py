from odoo import api, fields, models
import json


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    total_margin = fields.Float('Total Margin', compute='_compute_margins', store=True)
    margin_percentage = fields.Float('Margin %', compute='_compute_margins', store=True)
    margin_data = fields.Text('Margin Data', compute='_compute_margins', store=True)
    delivery_time_display = fields.Char('Delivery Time Display', compute='_compute_portal_display')
    margin_indicator = fields.Char('Margin Indicator', compute='_compute_portal_display')
    margin_badge_class = fields.Char('Margin Badge Class', compute='_compute_portal_display')
    margin_badge_text = fields.Char('Margin Badge Text', compute='_compute_portal_display')

    @api.depends('commitment_date', 'date_order', 'margin_percentage')
    def _compute_portal_display(self):
        """Compute display fields for portal views"""
        for order in self:
            # Calculate delivery time display
            if order.commitment_date:
                delivery_days = (order.commitment_date.date() - order.date_order.date()).days
                if delivery_days <= 0:
                    order.delivery_time_display = "Immediate delivery"
                elif delivery_days == 1:
                    order.delivery_time_display = "Next day delivery"
                elif delivery_days <= 3:
                    order.delivery_time_display = f"{delivery_days} days delivery"
                elif delivery_days <= 7:
                    order.delivery_time_display = f"1 week delivery"
                else:
                    order.delivery_time_display = f"{delivery_days} days delivery"
            else:
                order.delivery_time_display = "Standard delivery"

            # Calculate margin indicator for managers
            margin_pct = order.margin_percentage or 0

            if margin_pct >= 25:
                # High margin - Green
                order.margin_indicator = "High"
                order.margin_badge_class = "badge bg-success"
                order.margin_badge_text = f"High Margin ({margin_pct:.1f}%)"
            elif margin_pct >= 10:
                # Medium margin - Yellow
                order.margin_indicator = "Medium"
                order.margin_badge_class = "badge bg-warning text-dark"
                order.margin_badge_text = f"Medium Margin ({margin_pct:.1f}%)"
            elif margin_pct >= 0:
                # Low margin - Orange
                order.margin_indicator = "Low"
                order.margin_badge_class = "badge bg-warning"
                order.margin_badge_text = f"Low Margin ({margin_pct:.1f}%)"
            else:
                # Negative margin - Red
                order.margin_indicator = "Loss"
                order.margin_badge_class = "badge bg-danger"
                order.margin_badge_text = f"Loss ({margin_pct:.1f}%)"

    @api.depends('order_line.price_subtotal', 'order_line.product_id.standard_price', 'order_line.product_uom_qty')
    def _compute_margins(self):
        for order in self:
            total_cost = 0
            total_revenue = 0
            margin_data = []

            for line in order.order_line:
                if line.product_id and line.product_uom_qty > 0:
                    # 1. Get base material cost
                    material_cost = line.product_id.standard_price * line.product_uom_qty

                    # 2. Calculate landed cost components
                    freight_cost = material_cost * 0.03  # 3% freight
                    customs_cost = material_cost * 0.02  # 2% customs
                    other_cost = material_cost * 0.01  # 1% other costs

                    # 3. Total landed cost
                    landed_cost = material_cost + freight_cost + customs_cost + other_cost

                    # 4. Get overhead from configuration
                    overhead_cost = self._get_overhead_for_line(line, landed_cost)

                    # 5. Total cost = landed cost + overhead
                    total_line_cost = landed_cost + overhead_cost

                    # 6. Calculate margin
                    line_revenue = line.price_subtotal
                    line_margin = line_revenue - total_line_cost

                    # 7. Accumulate totals
                    total_cost += total_line_cost
                    total_revenue += line_revenue

                    # 8. Build detailed data
                    margin_data.append({
                        'product_name': line.product_id.name,
                        'qty': float(line.product_uom_qty),
                        'unit_price': float(line.price_unit),
                        'revenue': float(line_revenue),
                        'landed_cost': float(landed_cost),
                        'overhead': float(overhead_cost),
                        'total_cost': float(total_line_cost),
                        'line_margin': float(line_margin),
                        'margin_percentage': float((line_margin / line_revenue * 100) if line_revenue else 0),
                        'cost_breakdown': {
                            'material_cost': float(material_cost),
                            'freight': float(freight_cost),
                            'customs': float(customs_cost),
                            'other': float(other_cost),
                            'subtotal_landed': float(landed_cost),
                            'overhead': float(overhead_cost),
                            'total_cost': float(total_line_cost)
                        }
                    })

            # Set order totals
            order.total_margin = total_revenue - total_cost
            order.margin_percentage = (order.total_margin / total_revenue * 100) if total_revenue else 0
            order.margin_data = json.dumps(margin_data) if margin_data else json.dumps([])

    def _get_overhead_for_line(self, line, landed_cost):
        """Get overhead for a specific order line using margin configuration"""

        # Try to get configuration for this product's category
        config = self.env['margin.config'].get_overhead_for_product(
            line.product_id.id,
            line.product_id.categ_id.id if line.product_id.categ_id else None
        )

        if config and config.overhead_type == 'percentage':
            # Percentage of landed cost (not material cost)
            return landed_cost * (config.overhead_value / 100)
        elif config and config.overhead_type == 'fixed':
            # Fixed amount per unit
            return config.overhead_value * line.product_uom_qty
        else:
            # Fallback: 15% of landed cost
            return landed_cost * 0.15

    def action_open_margin_dashboard(self):
        """Open margin dashboard in popup"""
        # Force recomputation before opening
        self._compute_margins()

        return {
            'type': 'ir.actions.client',
            'tag': 'margin_dashboard_popup',
            'name': f'Margin Dashboard - {self.name}',
            'target': 'new',
            'params': {
                'sale_order_id': self.id,
                'order_name': self.name,
                'total_margin': self.total_margin,
                'margin_percentage': self.margin_percentage,
                'margin_data': self.margin_data,
                'amount_total': self.amount_total,
            }
        }


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        for line in lines:
            if line.order_id:
                line.order_id._compute_margins()
        return lines

    def write(self, vals):
        result = super().write(vals)
        # Trigger recalculation when key fields change
        if any(field in vals for field in ['price_unit', 'product_uom_qty', 'product_id', 'discount']):
            orders = self.mapped('order_id')
            orders._compute_margins()
        return result

    def unlink(self):
        orders = self.mapped('order_id')
        result = super().unlink()
        orders._compute_margins()
        return result