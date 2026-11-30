import logging

_logger = logging.getLogger(__name__)

def post_init_hook(env):
    """Atualiza a ação de faturas de cliente após a instalação."""
    try:
        action = env.ref('account.action_move_out_invoice_type', raise_if_not_found=False)
        if action:
            action.write({
                'domain': "[('move_type', '=', 'out_invoice'), ('invoice_receipt', '=', False), ('sales_receipt', '=', False)]",
                'context': "{'default_move_type': 'out_invoice', 'default_invoice_receipt': False, 'default_sales_receipt': False}",
                'view_mode': 'list,kanban,form,graph,pivot',
            })
            _logger.info("Ação 'account.action_move_out_invoice_type' atualizada com sucesso.")
        else:
            _logger.warning("Ação 'account.action_move_out_invoice_type' não encontrada.")
    except Exception as e:
        _logger.error("Erro ao atualizar ação: %s", e)