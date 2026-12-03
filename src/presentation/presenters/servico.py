from application.dtos.servico import ServicoDTO
from presentation.schemas.servico import ServicoResponse


def apresentar_servico(servico: ServicoDTO) -> ServicoResponse:
    return ServicoResponse(
        id=servico.id,
        codigo=servico.codigo,
        nome=servico.nome,
        descricao=servico.descricao,
        valor_base=servico.valor_base,
        tempo_estimado_minutos=servico.tempo_estimado_minutos,
    )


def apresentar_servicos(servicos: list[ServicoDTO]) -> list[ServicoResponse]:
    return [apresentar_servico(servico) for servico in servicos]
