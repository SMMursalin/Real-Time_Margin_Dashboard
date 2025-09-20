/** @odoo-module **/

import { Component, useState, onMounted } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class MarginDashboardPopup extends Component {
    static template = "margin_dashboard.PopupTemplate";

    setup() {
        this.state = useState({
            isLoading: true,
            showBreakdown: false,
            marginData: [],
            summary: {
                totalRevenue: 0,
                totalCogs: 0,
                netMargin: 0,
                marginPercentage: 0
            },
            selectedProduct: null,
            autoRefresh: true
        });

        this.orm = useService("orm");
        this.notification = useService("notification");

        onMounted(() => {
            this.loadData();

            // Set up auto-refresh every 5 seconds if enabled
            this.refreshInterval = setInterval(() => {
                if (this.state.autoRefresh) {
                    this.refreshData();
                }
            }, 5000);
        });
    }

    willUnmount() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
    }

    async loadData() {
        try {
            const params = this.props.action.params;
            console.log('Loading margin dashboard data:', params);

            if (params.margin_data) {
                this.state.marginData = JSON.parse(params.margin_data);
                console.log('Parsed margin data:', this.state.marginData);
            }

            // Calculate summary from detailed data
            const totalRevenue = this.state.marginData.reduce((sum, item) => sum + (item.revenue || 0), 0);
            const totalCogs = this.state.marginData.reduce((sum, item) => sum + (item.total_cost || 0), 0);
            const netMargin = totalRevenue - totalCogs;

            this.state.summary = {
                totalRevenue: totalRevenue,
                totalCogs: totalCogs,
                netMargin: netMargin,
                marginPercentage: totalRevenue ? (netMargin / totalRevenue * 100) : 0
            };

            this.state.isLoading = false;
            this.state.showBreakdown = true; // Auto-show breakdown

        } catch (error) {
            console.error('Error loading margin data:', error);
            this.notification.add('Error loading margin data', { type: 'danger' });
            this.state.isLoading = false;
        }
    }

    async refreshData() {
        try {
            const params = this.props.action.params;

            // Fetch fresh data from server
            const freshData = await this.orm.call(
                'sale.order',
                'read',
                [params.sale_order_id],
                { fields: ['margin_data', 'total_margin', 'margin_percentage', 'amount_total'] }
            );

            if (freshData && freshData[0] && freshData[0].margin_data) {
                const newMarginData = JSON.parse(freshData[0].margin_data);

                // Only update if data changed
                if (JSON.stringify(newMarginData) !== JSON.stringify(this.state.marginData)) {
                    this.state.marginData = newMarginData;

                    // Recalculate summary
                    const totalRevenue = newMarginData.reduce((sum, item) => sum + (item.revenue || 0), 0);
                    const totalCogs = newMarginData.reduce((sum, item) => sum + (item.total_cost || 0), 0);
                    const netMargin = totalRevenue - totalCogs;

                    this.state.summary = {
                        totalRevenue: totalRevenue,
                        totalCogs: totalCogs,
                        netMargin: netMargin,
                        marginPercentage: totalRevenue ? (netMargin / totalRevenue * 100) : 0
                    };

                    console.log('Data refreshed automatically');
                }
            }
        } catch (error) {
            console.error('Error refreshing data:', error);
        }
    }

    toggleBreakdown() {
        this.state.showBreakdown = !this.state.showBreakdown;
    }

    toggleAutoRefresh() {
        this.state.autoRefresh = !this.state.autoRefresh;
        this.notification.add(
            `Auto-refresh ${this.state.autoRefresh ? 'enabled' : 'disabled'}`,
            { type: 'info' }
        );
    }

    showCostDetails(product) {
        this.state.selectedProduct = product;
        console.log('Selected product for details:', product);
    }

    closeCostDetails() {
        this.state.selectedProduct = null;
    }

    formatCurrency(value) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 2
        }).format(value || 0);
    }

    formatPercentage(value) {
        return `${(value || 0).toFixed(2)}%`;
    }

    getMarginClass(margin) {
        if (margin > 0) return 'text-success fw-bold';
        if (margin < 0) return 'text-danger fw-bold';
        return 'text-muted';
    }

    getMarginIcon(margin) {
        if (margin > 0) return '📈';
        if (margin < 0) return '📉';
        return '📊';
    }

    close() {
        this.props.close();
    }
}

registry.category("actions").add("margin_dashboard_popup", MarginDashboardPopup);