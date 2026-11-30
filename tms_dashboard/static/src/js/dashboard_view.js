/** @odoo-module **/

import {
    Component,
    onWillStart,
    onMounted,
    onWillUnmount,
    useState,
    useRef,
} from "@odoo/owl";

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";


export class TMSDashboard extends Component {

    static template = "tms_dashboard.TMSDashboard";


    setup() {

        this.orm = useService("orm");
        this.action = useService("action");

        /*
         * ================================================================
         * STATE
         * ================================================================
         */

        this.state = useState({

            isManager: false,

            period: "this_month",

            stats: {
                guests: 0,
                reservations: 0,
                stays: 0,
                revenue: 0,
            },

            propertyStats: {
                guests_today: 0,
                stays_today: 0,
                arrivals_today: 0,
                departures_today: 0,
            },

            occupancyGoal: [],

            roomsAvailability: [],

            topRevenueByRoomTypology: [],

            topRevenueByRoomCondition: [],

            topRevenueByPricelist: [],
        });


        /*
         * ================================================================
         * CHART REFERENCES
         * ================================================================
         */

        this.canvasOccupancyYear = useRef("canvasOccupancyYear");
        this.canvasOccupancyMonth = useRef("canvasOccupancyMonth");
        this.canvasOccupancyWeek = useRef("canvasOccupancyWeek");

        this.canvasBookingChannel = useRef("canvasBookingChannel");
        this.canvasBookingTypology = useRef("canvasBookingTypology");
        this.canvasBookingMotive = useRef("canvasBookingMotive");

        this.gaugeContainer = useRef("gaugeContainer");


        /*
         * ================================================================
         * CHART INSTANCES
         *
         * NÃO colocar estas instâncias dentro de useState().
         * Chart.js cria objetos complexos que não precisam de
         * reatividade Owl.
         * ================================================================
         */

        this.chartInstances = {};

        this.gaugeInstance = null;

        this.isComponentMounted = false;


        /*
         * ================================================================
         * INITIAL DATA
         * ================================================================
         */

        onWillStart(async () => {
            await this.fetchInitialData();
        });


        /*
         * ================================================================
         * MOUNT
         * ================================================================
         */

		onMounted(() => {
			this.isComponentMounted = true;

			if (!this.state.isManager) {
				return;
			}

			//this.initGauge();
			this.renderCharts();
		});

        /*
         * ================================================================
         * UNMOUNT
         * ================================================================
         */

        onWillUnmount(() => {

            this.isComponentMounted = false;

            this.destroyAllCharts();

            if (this.gaugeInstance) {
                try {
                    if (typeof this.gaugeInstance.destroy === "function") {
                        this.gaugeInstance.destroy();
                    }
                } catch (error) {
                    console.warn(
                        "Erro ao destruir Gauge:",
                        error
                    );
                }

                this.gaugeInstance = null;
            }
        });
    }


    /*
     * ====================================================================
     * INITIAL DATA
     * ====================================================================
     */

    async fetchInitialData() {

        try {

            /*
             * Manager check
             */

            this.state.isManager = await this.orm.call(
                "tms.property.occupancy.rate",
                "check_user_group"
            );


            /*
             * Today's statistics
             */

            const propStats = await this.orm.call(
                "tms.booking",
                "property_stats"
            );

            this.state.propertyStats = {
                guests_today: propStats?.guests_today ?? 0,
                stays_today: propStats?.stays_today ?? 0,
                arrivals_today: propStats?.arrivals_today ?? 0,
                departures_today: propStats?.departures_today ?? 0,
            };


            /*
             * Period statistics
             */

            await this.updatePeriodData(this.state.period);


            /*
             * Manager-only data
             */

            if (!this.state.isManager) {
                return;
            }


            /*
             * Occupancy goal
             */

            const occGoal = await this.orm.call(
                "tms.booking",
                "get_occupancy_goal"
            );

            this.state.occupancyGoal =
                Array.isArray(occGoal?.goals)
                    ? occGoal.goals
                    : [];


            /*
             * Rooms availability
             */

            const roomsAvail = await this.orm.call(
                "tms.booking",
                "get_rooms_availability"
            );

            this.state.roomsAvailability =
                Array.isArray(roomsAvail?.rooms_availability)
                    ? roomsAvail.rooms_availability
                    : [];


            /*
             * Revenue by room typology
             */

            const typology = await this.orm.call(
                "tms.booking",
                "get_top_room_typology_revenue"
            );

            this.state.topRevenueByRoomTypology =
                Array.isArray(
                    typology?.top_revenue_by_room_typology
                )
                    ? typology.top_revenue_by_room_typology
                    : [];


            /*
             * Revenue by room condition
             */

            const condition = await this.orm.call(
                "tms.booking",
                "get_top_room_condition_revenue"
            );

            this.state.topRevenueByRoomCondition =
                Array.isArray(
                    condition?.top_revenue_by_room_condition
                )
                    ? condition.top_revenue_by_room_condition
                    : [];


            /*
             * Revenue by pricelist
             */

            const pricelist = await this.orm.call(
                "tms.booking",
                "get_top_pricelist_revenue"
            );

            this.state.topRevenueByPricelist =
                Array.isArray(
                    pricelist?.top_revenue_by_pricelist
                )
                    ? pricelist.top_revenue_by_pricelist
                    : [];

        } catch (error) {

            console.error(
                "Erro ao carregar dados do dashboard:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * PERIOD
     * ====================================================================
     */

    // ADICIONE ESTE GETTER (Propriedade Computada)
    get gaugeRotationStyle() {
        // O array vem assim: [min_rooms, max_rooms, decimal(0.125), percentage(12.5), avg_stay]
        // Precisamos do índice 3 (12.5) para o cálculo correto da rotação!
        let rawValue = this.state.occupancyGoal[3];
        
        // Fallback de segurança: se o índice 3 vier vazio, tenta o 2
        if (rawValue === undefined || rawValue === null || rawValue === "") {
            rawValue = this.state.occupancyGoal[2];
        }

        // Converter para número de forma segura (remove "%" se existir)
        let percentage = parseFloat(String(rawValue).replace('%', '')) || 0;

        // Matemática do Gauge (garantir que está entre 0 e 100)
        const clamped = Math.min(Math.max(percentage, 0), 100);
        const x = clamped / 100; 
        
        // Cálculo da rotação: -0.5 é 0%, 0.0 é 100%
        const turns = -0.5 + (x * 0.5);

        return `rotate(${turns}turn)`;
    }
	
    onPeriodChange(ev) {

        const period = ev.target.value;

        this.updatePeriodData(period);
    }


    async updatePeriodData(period) {

        this.state.period = period;

        const methodMap = {

            this_year: "tms_year",

            this_quarter: "tms_quarter",

            this_month: "tms_month",

            this_week: "tms_week",
        };


        const method = methodMap[period];

        if (!method) {
            return;
        }


        try {

            const result = await this.orm.call(
                "tms.property.occupancy.rate",
                method
            );


            this.state.stats = {

                guests: result?.record_guests ?? 0,

                reservations:
                    result?.record_reservations ?? 0,

                stays:
                    result?.record_stays ?? 0,

                revenue:
                    result?.record_revenue ?? 0,
            };

        } catch (error) {

            console.error(
                `Erro ao buscar dados para ${period}:`,
                error
            );
        }
    }


    /*
     * ====================================================================
     * CRM
     * ====================================================================
     */

    openCrmLeads(domain = []) {

        this.action.doAction({

            type: "ir.actions.act_window",

            name: _t("My Leads"),

            res_model: "crm.lead",

            views: [
                [false, "list"],
                [false, "form"],
            ],

            domain: domain,

            target: "current",
        });
    }


    myLead() {
        this.openCrmLeads();
    }


    opportunity() {

        this.openCrmLeads([
            ["type", "=", "opportunity"],
        ]);
    }


    expRevenue() {

        this.openCrmLeads([
            ["type", "=", "opportunity"],
            ["active", "=", true],
        ]);
    }


    revenueCard() {

        this.openCrmLeads([
            ["type", "=", "opportunity"],
            ["stage_id", "=", 4],
        ]);
    }


    /*
     * ====================================================================
     * CHARTS
     * ====================================================================
     */
	async renderCharts() {
		if (!this.state.isManager || !this.isComponentMounted) {
			return;
		}

		await Promise.all([
			this.renderBookingByChannelGraph(),
			this.renderBookingByTypologyGraph(),
			this.renderBookingByMotiveGraph(),
			this.renderOccupancyYearGraph(),
			this.renderOccupancyMonthGraph(),
			this.renderOccupancyWeekGraph(),
		]);
	}

    /*
     * ====================================================================
     * DESTROY CHART
     * ====================================================================
     */

    _destroyChart(key) {

        const chart = this.chartInstances[key];

        if (!chart) {
            return;
        }


        try {

            if (typeof chart.destroy === "function") {
                chart.destroy();
            }

        } catch (error) {

            console.warn(
                `Erro ao destruir chart "${key}":`,
                error
            );
        }


        delete this.chartInstances[key];
    }


    destroyAllCharts() {

        Object.keys(this.chartInstances).forEach(
            (key) => this._destroyChart(key)
        );

        this.chartInstances = {};
    }


    /*
     * ====================================================================
     * CREATE DOUGHNUT
     * ====================================================================
     */

    _createDoughnutChart(
        canvasEl,
        key,
        labels,
        dataValues,
        colors
    ) {

        if (!canvasEl) {
            return;
        }


        if (
            !Array.isArray(labels) ||
            !Array.isArray(dataValues)
        ) {
            console.warn(
                `Dados inválidos para chart "${key}"`
            );

            return;
        }


        if (typeof Chart === "undefined") {

            console.error(
                "Chart.js não está disponível."
            );

            return;
        }


        this._destroyChart(key);


        const ctx = canvasEl.getContext("2d");

        if (!ctx) {
            return;
        }


        this.chartInstances[key] = new Chart(ctx, {

            type: "doughnut",

            data: {

                labels: labels,

                datasets: [
                    {
                        data: dataValues,

                        backgroundColor: colors,

                        borderWidth: 1,
                    },
                ],
            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                plugins: {

                    legend: {
                        position: "right",
                    },
                },
            },
        });
    }


    /*
     * ====================================================================
     * CREATE LINE CHART
     * ====================================================================
     */

    _createLineChart(
        canvasEl,
        key,
        labels,
        datasets
    ) {

        if (!canvasEl) {
            return;
        }


        if (!Array.isArray(labels)) {
            return;
        }


        if (!Array.isArray(datasets)) {
            return;
        }


        if (typeof Chart === "undefined") {

            console.error(
                "Chart.js não está disponível."
            );

            return;
        }


        this._destroyChart(key);


        const ctx = canvasEl.getContext("2d");

        if (!ctx) {
            return;
        }


        this.chartInstances[key] = new Chart(ctx, {

            type: "line",

            data: {

                labels: labels,

                datasets: datasets,
            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                scales: {

                    y: {
                        beginAtZero: true,
                    },
                },
            },
        });
    }


    /*
     * ====================================================================
     * BOOKING BY CHANNEL
     * ====================================================================
     */

    async renderBookingByChannelGraph() {

        try {

            const canvas =
                this.canvasBookingChannel?.el;

            if (!canvas) {
                return;
            }


            const res = await this.orm.call(
                "tms.booking",
                "get_booking_by_channel_pie"
            );


            if (
                !Array.isArray(res) ||
                res.length < 2
            ) {
                return;
            }


            const dataValues =
                Array.isArray(res[0])
                    ? res[0]
                    : [];

            const labels =
                Array.isArray(res[1])
                    ? res[1]
                    : [];


            this._createDoughnutChart(

                canvas,

                "channel",

                labels,

                dataValues,

                [
                    "#5758BB",
                    "#736ec9",
                    "#8c85d6",
                    "#a59de4",
                    "#beb5f1",
                    "#d6ceff",
                ]
            );

        } catch (error) {

            console.error(
                "Erro Canal:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * BOOKING BY TYPOLOGY
     * ====================================================================
     */

    async renderBookingByTypologyGraph() {

        try {

            const canvas =
                this.canvasBookingTypology?.el;

            if (!canvas) {
                return;
            }


            const res = await this.orm.call(
                "tms.booking",
                "get_booking_by_typology_pie"
            );


            if (
                !Array.isArray(res) ||
                res.length < 2
            ) {
                return;
            }


            this._createDoughnutChart(

                canvas,

                "typology",

                Array.isArray(res[1])
                    ? res[1]
                    : [],

                Array.isArray(res[0])
                    ? res[0]
                    : [],

                [
                    "#1289a7",
                    "#339ab8",
                    "#4babc9",
                    "#60bcdb",
                    "#74ceed",
                    "#88e0ff",
                ]
            );

        } catch (error) {

            console.error(
                "Erro Tipologia:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * BOOKING BY MOTIVE
     * ====================================================================
     */

    async renderBookingByMotiveGraph() {

        try {

            const canvas =
                this.canvasBookingMotive?.el;

            if (!canvas) {
                return;
            }


            const res = await this.orm.call(
                "tms.booking",
                "get_booking_by_motive_pie"
            );


            if (
                !Array.isArray(res) ||
                res.length < 2
            ) {
                return;
            }


            this._createDoughnutChart(

                canvas,

                "motive",

                Array.isArray(res[1])
                    ? res[1]
                    : [],

                Array.isArray(res[0])
                    ? res[0]
                    : [],

                [
                    "#833471",
                    "#9b5088",
                    "#b36ca0",
                    "#cb89b9",
                    "#e4a5d2",
                    "#fdc3ec",
                ]
            );

        } catch (error) {

            console.error(
                "Erro Motivo:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * OCCUPANCY - YEAR
     * ====================================================================
     */

    async renderOccupancyYearGraph() {

        try {

            const canvas =
                this.canvasOccupancyYear?.el;

            if (!canvas) {
                return;
            }


            const res = await this.orm.call(
                "tms.booking",
                "get_occupancy_rate_this_year",
                ["occupancy_by_year"]
            );


            if (!res) {
                return;
            }


            const datasets = [

                {
                    label: _t("This Year"),

                    data: Array.isArray(res.count_this_year)
                        ? res.count_this_year
                        : [],

                    borderColor: "#7C7BAD",

                    backgroundColor: "#7c7bad85",

                    pointStyle: "circle",

                    pointRadius: 5,

                    fill: false,
                },

                {
                    label: _t("YTD"),

                    data: Array.isArray(res.count_ytd)
                        ? res.count_ytd
                        : [],

                    borderColor: "#833471",

                    backgroundColor: "#cb89b9",

                    pointStyle: "circle",

                    pointRadius: 5,

                    fill: false,
                },

                {
                    label: _t("Last Year"),

                    data: Array.isArray(res.count_last_year)
                        ? res.count_last_year
                        : [],

                    borderColor: "#FF6384",

                    backgroundColor: "#FFACBE",

                    pointStyle: "circle",

                    pointRadius: 5,

                    fill: false,

                    hidden: true,
                },
            ];


            this._createLineChart(

                canvas,

                "occYear",

                Array.isArray(res.month)
                    ? res.month
                    : [],

                datasets
            );

        } catch (error) {

            console.error(
                "Erro Ocupação Ano:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * OCCUPANCY - MONTH
     * ====================================================================
     */

    async renderOccupancyMonthGraph() {

        try {

            const canvas =
                this.canvasOccupancyMonth?.el;

            if (!canvas) {
                return;
            }


            const res = await this.orm.call(
                "tms.booking",
                "get_occupancy_rate_this_month",
                ["month"]
            );


            if (!res) {
                return;
            }


            const datasets = [

                {
                    label: _t("This Month"),

                    data: Array.isArray(res.count_this_month)
                        ? res.count_this_month
                        : [],

                    borderColor: "#7C7BAD",

                    backgroundColor: "#7c7bad85",

                    pointStyle: "circle",

                    pointRadius: 2,

                    fill: false,
                },

                {
                    label: _t("Homologous Month"),

                    data: Array.isArray(res.count_last_year_month)
                        ? res.count_last_year_month
                        : [],

                    borderColor: "#FF6384",

                    backgroundColor: "#FFACBE",

                    pointStyle: "circle",

                    pointRadius: 5,

                    fill: false,

                    hidden: true,
                },
            ];


            this._createLineChart(

                canvas,

                "occMonth",

                Array.isArray(res.date)
                    ? res.date
                    : [],

                datasets
            );

        } catch (error) {

            console.error(
                "Erro Ocupação Mês:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * OCCUPANCY - WEEK
     * ====================================================================
     */

    async renderOccupancyWeekGraph() {

        try {

            const canvas =
                this.canvasOccupancyWeek?.el;

            if (!canvas) {
                return;
            }


            const res = await this.orm.call(
                "tms.booking",
                "get_occupancy_rate_this_week",
                ["week"]
            );


            if (!res) {
                return;
            }


            const datasets = [

                {
                    label: _t("This Week"),

                    data: Array.isArray(res.count_this_week)
                        ? res.count_this_week
                        : [],

                    borderColor: "#7C7BAD",

                    backgroundColor: "#7c7bad85",

                    pointStyle: "circle",

                    pointRadius: 5,

                    fill: false,
                },

                {
                    label: _t("Last Week"),

                    data: Array.isArray(res.count_last_week)
                        ? res.count_last_week
                        : [],

                    borderColor: "#FF6384",

                    backgroundColor: "#FFACBE",

                    pointStyle: "circle",

                    pointRadius: 5,

                    fill: false,

                    hidden: true,
                },
            ];


            this._createLineChart(

                canvas,

                "occWeek",

                Array.isArray(res.date)
                    ? res.date
                    : [],

                datasets
            );

        } catch (error) {

            console.error(
                "Erro Ocupação Semana:",
                error
            );
        }
    }


    /*
     * ====================================================================
     * GAUGE
     * ====================================================================
     */

    initGauge() {

        if (!this.state.isManager) {
            return;
        }


        const container =
            this.gaugeContainer?.el;

        if (!container) {
            return;
        }


        if (typeof Gauge === "undefined") {

            console.warn(
                "Gauge não está disponível no frontend."
            );

            return;
        }


        /*
         * Se já existe, não criar outro.
         */

        if (this.gaugeInstance) {
            return;
        }


        /*
         * get_occupancy_goal():
         *
         * goals = [
         *     occupied_rooms,
         *     total_rooms,
         *     decimal_rate,
         *     percentage,
         *     average_stay
         * ]
         */

        const gaugeValue =
            Number(this.state.occupancyGoal[2] ?? 0);


        try {

            this.gaugeInstance =
                new Gauge(container);

            this.gaugeInstance.value(
                gaugeValue
            );

        } catch (error) {

            console.error(
                "Erro ao inicializar Gauge:",
                error
            );

            this.gaugeInstance = null;
        }
    }
}


/*
 * ========================================================================
 * ACTION REGISTRY
 * ========================================================================
 */

registry
    .category("actions")
    .add("tms_dashboard", TMSDashboard);