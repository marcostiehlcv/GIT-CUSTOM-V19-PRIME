/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { AccountTypeSelection } from "@account/components/account_type_selection/account_type_selection";

// Estender a classe original
class AccountTypeSelectionExtended extends AccountTypeSelection {
    setup() {
        // Chamar o setup original para manter toda a lógica padrão
        super.setup();

        // Função auxiliar para filtrar opções por prefixo
        const getChoicesForGroup = (group) => {
            return this.choices.filter(x => x.value.startsWith(group));
        };

        // Adicionar 'view' às opções disponíveis
        // Nota: 'this.choices' já inclui as opções do Python (graças ao super)
        // Mas garantimos que 'view' esteja presente
        const viewChoice = this.choices.find(c => c.value === 'view');
        if (!viewChoice) {
            // Opcional: forçar inclusão (normalmente já vem do Python)
            this.choices.push({ value: 'view', label: _t("View Type") });
        }

        // Recriar as seções com o novo grupo
        this.sections = [
            {
                label: _t('Balance Sheet'),
                name: "balance_sheet"
            },
            {
                label: _t('Profit & Loss'),
                name: "profit_and_loss"
            },
            // ⚠️ Opcional: adicionar uma nova seção se quiser
            // {
            //     label: _t('Custom'),
            //     name: "custom"
            // }
        ];

        this.groups = [
            {
                label: _t('Assets'),
                choices: getChoicesForGroup('asset'),
                section: "balance_sheet",
            },
            {
                label: _t('Liabilities'),
                choices: getChoicesForGroup('liability'),
                section: "balance_sheet",
            },
            {
                label: _t('Equity'),
                choices: getChoicesForGroup('equity'),
                section: "balance_sheet",
            },
            {
                label: _t('Income'),
                choices: getChoicesForGroup('income'),
                section: "profit_and_loss",
            },
            {
                label: _t('Expense'),
                choices: getChoicesForGroup('expense'),
                section: "profit_and_loss",
            },
            {
                label: _t('Other'),
                choices: [
                    ...getChoicesForGroup('off_balance'),
                    // 👇 Adicionar 'view' à seção "Other"
                    { value: 'view', label: _t("View Type") }
                ],
                section: "profit_and_loss", // ou "balance_sheet" se preferir
            },
            // ⚠️ Alternativa: criar uma seção própria
            // {
            //     label: _t('Custom'),
            //     choices: [{ value: 'view', label: _t("View Type") }],
            //     section: "custom",
            // }
        ];
    }
}

// Substituir o componente original no registro
const accountTypeSelectionExtended = {
    ...registry.category("fields").get("account_type_selection"),
    component: AccountTypeSelectionExtended,
};

registry.category("fields").add("account_type_selection", accountTypeSelectionExtended, { force: true });