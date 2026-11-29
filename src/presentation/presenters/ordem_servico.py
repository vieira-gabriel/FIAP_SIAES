from application.dtos.ordem_servico import (
    DetalheDaOrdemServico,
    OrdemServicoDTO,
    OSItensDTO,
    ResumoDaOrdemServico,
)
from presentation.schemas.ordem_servico import (
    ClienteResumo,
    ItemPecaResponse,
    ItemServicoResponse,
    OrcamentoResponse,
    OSDetalheResponse,
    OSItensResponse,
    OSResponse,
    OSResumoResponse,
    RegistroHistoricoResponse,
    VeiculoResumo,
)


def apresentar_os(os: OrdemServicoDTO) -> OSResponse:
    return OSResponse(
        id=os.id,
        numero=os.numero,
        status=os.status,
        cliente_id=os.cliente_id,
        veiculo_id=os.veiculo_id,
        atendente_id=os.atendente_id,
        mecanico_id=os.mecanico_id,
        data_abertura=os.data_abertura,
    )


def apresentar_resumo_os(resumo: ResumoDaOrdemServico) -> OSResumoResponse:
    return OSResumoResponse(
        id=resumo.id,
        numero=resumo.numero,
        status=resumo.status,
        cliente_nome=resumo.cliente_nome,
        placa=resumo.placa,
        mecanico_nome=resumo.mecanico_nome,
        data_abertura=resumo.data_abertura,
        valor_total=resumo.valor_total,
    )


def apresentar_resumos_os(resumos: list[ResumoDaOrdemServico]) -> list[OSResumoResponse]:
    return [apresentar_resumo_os(resumo) for resumo in resumos]


def apresentar_detalhe_os(detalhe: DetalheDaOrdemServico) -> OSDetalheResponse:
    return OSDetalheResponse(
        id=detalhe.id,
        numero=detalhe.numero,
        status=detalhe.status,
        data_abertura=detalhe.data_abertura,
        data_inicio_execucao=detalhe.data_inicio_execucao,
        data_finalizacao=detalhe.data_finalizacao,
        cliente=ClienteResumo(id=detalhe.cliente.id, nome=detalhe.cliente.nome),
        veiculo=VeiculoResumo(
            id=detalhe.veiculo.id,
            placa=detalhe.veiculo.placa,
            marca=detalhe.veiculo.marca,
            modelo=detalhe.veiculo.modelo,
        ),
        atendente_id=detalhe.atendente_id,
        mecanico_id=detalhe.mecanico_id,
        servicos=[
            ItemServicoResponse(
                servico_id=item.servico_id,
                nome=item.nome,
                preco_congelado=item.preco_congelado,
                tempo_estimado_minutos=item.tempo_estimado_minutos,
            )
            for item in detalhe.servicos
        ],
        pecas=[
            ItemPecaResponse(
                peca_id=item.peca_id,
                nome=item.nome,
                quantidade=item.quantidade,
                preco_unitario_congelado=item.preco_unitario_congelado,
                prazo_reposicao_dias=item.prazo_reposicao_dias,
                quantidade_reservada=item.quantidade_reservada,
                quantidade_pendente=item.quantidade_pendente,
            )
            for item in detalhe.pecas
        ],
        orcamento=(
            OrcamentoResponse(
                subtotal_servicos=detalhe.orcamento.subtotal_servicos,
                subtotal_pecas=detalhe.orcamento.subtotal_pecas,
                total=detalhe.orcamento.total,
            )
            if detalhe.orcamento is not None
            else None
        ),
        estimativa_entrega=detalhe.estimativa_entrega,
        historico=[
            RegistroHistoricoResponse(
                status_anterior=r.status_anterior,
                status_novo=r.status_novo,
                data_hora=r.data_hora,
                origem=r.origem,
                usuario_id=r.usuario_id,
                motivo=r.motivo,
            )
            for r in detalhe.historico
        ],
    )


def apresentar_os_itens(os: OSItensDTO) -> OSItensResponse:
    return OSItensResponse(
        id=os.id,
        numero=os.numero,
        status=os.status,
        servicos=[
            ItemServicoResponse(
                servico_id=item.servico_id,
                nome=item.nome,
                preco_congelado=item.preco_congelado,
                tempo_estimado_minutos=item.tempo_estimado_minutos,
            )
            for item in os.servicos
        ],
        pecas=[
            ItemPecaResponse(
                peca_id=item.peca_id,
                nome=item.nome,
                quantidade=item.quantidade,
                preco_unitario_congelado=item.preco_unitario_congelado,
                prazo_reposicao_dias=item.prazo_reposicao_dias,
                quantidade_reservada=item.quantidade_reservada,
                quantidade_pendente=item.quantidade_pendente,
            )
            for item in os.pecas
        ],
        orcamento=(
            OrcamentoResponse(
                subtotal_servicos=os.orcamento.subtotal_servicos,
                subtotal_pecas=os.orcamento.subtotal_pecas,
                total=os.orcamento.total,
            )
            if os.orcamento is not None
            else None
        ),
    )
