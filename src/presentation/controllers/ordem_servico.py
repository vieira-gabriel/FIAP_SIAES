from datetime import datetime
from uuid import UUID

from application.dtos.ordem_servico import CriteriosDaListagem
from application.use_cases.criar_os import (
    CriarOS,
    DadosDoNovoCliente,
    DadosDoNovoVeiculo,
    ItemPecaNaAbertura,
)
from application.use_cases.detalhar_ordem_servico import DetalharOrdemServico
from application.use_cases.listar_ordens_servico import ListarOrdensServico
from domain.value_objects.documento import Documento
from domain.value_objects.placa import Placa
from domain.value_objects.status_os import StatusOS
from presentation.presenters.ordem_servico import (
    apresentar_detalhe_os,
    apresentar_os,
    apresentar_resumos_os,
)
from presentation.schemas.ordem_servico import (
    AbrirOSRequest,
    OSDetalheResponse,
    OSResponse,
    OSResumoResponse,
)


async def abrir_os_controller(
    dados: AbrirOSRequest,
    atendente_id: UUID,
    caso_de_uso: CriarOS,
) -> OSResponse:
    os = await caso_de_uso.executar(
        Documento.de_texto(dados.documento),
        Placa(dados.placa),
        atendente_id,
        cliente_novo=(
            DadosDoNovoCliente(dados.cliente.nome, dados.cliente.email, dados.cliente.telefone)
            if dados.cliente
            else None
        ),
        veiculo_novo=(
            DadosDoNovoVeiculo(dados.veiculo.marca, dados.veiculo.modelo, dados.veiculo.ano)
            if dados.veiculo
            else None
        ),
        servicos_ids=[item.servico_id for item in dados.servicos],
        pecas_solicitadas=[
            ItemPecaNaAbertura(item.peca_id, item.quantidade) for item in dados.pecas
        ],
    )
    return apresentar_os(os)


async def listar_os_controller(
    caso_de_uso: ListarOrdensServico,
    documento: str | None,
    placa: str | None,
    status: StatusOS | None,
    mecanico_id: UUID | None,
    abertura_de: datetime | None,
    abertura_ate: datetime | None,
) -> list[OSResumoResponse]:
    resumos = await caso_de_uso.executar(
        CriteriosDaListagem(
            documento=Documento.de_texto(documento) if documento else None,
            placa=Placa(placa) if placa else None,
            status=status,
            mecanico_id=mecanico_id,
            abertura_de=abertura_de,
            abertura_ate=abertura_ate,
        )
    )
    return apresentar_resumos_os(resumos)


async def detalhar_os_controller(
    id: UUID,
    momento_consulta: datetime,
    caso_de_uso: DetalharOrdemServico,
) -> OSDetalheResponse:
    return apresentar_detalhe_os(await caso_de_uso.executar(id, momento_consulta))
