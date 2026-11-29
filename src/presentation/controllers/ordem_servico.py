from datetime import datetime
from uuid import UUID

from application.dtos.ordem_servico import CriteriosDaListagem
from application.use_cases.aprovar_orcamento_no_balcao import AprovarOrcamentoNoBalcao
from application.use_cases.atribuir_mecanico import AtribuirMecanico
from application.use_cases.cancelar_os import CancelarOS
from application.use_cases.concluir_manutencao import ConcluirManutencao
from application.use_cases.criar_os import CriarOS, DadosDoNovoCliente, DadosDoNovoVeiculo
from application.use_cases.detalhar_ordem_servico import DetalharOrdemServico
from application.use_cases.entregar_veiculo import EntregarVeiculo
from application.use_cases.finalizar_orcamento import FinalizarOrcamento
from application.use_cases.incluir_peca_na_os import IncluirPecaNaOS
from application.use_cases.incluir_servico_na_os import IncluirServicoNaOS
from application.use_cases.iniciar_execucao import IniciarExecucao
from application.use_cases.listar_ordens_servico import ListarOrdensServico
from application.use_cases.rejeitar_orcamento_no_balcao import RejeitarOrcamentoNoBalcao
from application.use_cases.remover_peca_da_os import RemoverPecaDaOS
from application.use_cases.remover_servico_da_os import RemoverServicoDaOS
from domain.value_objects.documento import Documento
from domain.value_objects.perfil_usuario import PerfilUsuario
from domain.value_objects.placa import Placa
from domain.value_objects.status_os import StatusOS
from presentation.presenters.ordem_servico import (
    apresentar_detalhe_os,
    apresentar_os,
    apresentar_os_itens,
    apresentar_resumos_os,
)
from presentation.schemas.ordem_servico import (
    AbrirOSRequest,
    AtribuirMecanicoRequest,
    CancelarOSRequest,
    IncluirPecaRequest,
    IncluirServicoRequest,
    OSDetalheResponse,
    OSItensResponse,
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


async def atribuir_mecanico_controller(
    id: UUID,
    usuario_id: UUID,
    perfil: PerfilUsuario,
    dados: AtribuirMecanicoRequest | None,
    caso_de_uso: AtribuirMecanico,
) -> OSResponse:
    mecanico_id = dados.mecanico_id if dados else None
    if mecanico_id is None and perfil == PerfilUsuario.MECANICO:
        mecanico_id = usuario_id
    return apresentar_os(await caso_de_uso.executar(id, mecanico_id, usuario_id))


async def incluir_servico_controller(
    id: UUID,
    dados: IncluirServicoRequest,
    caso_de_uso: IncluirServicoNaOS,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, dados.servico_id))


async def remover_servico_controller(
    id: UUID,
    servico_id: UUID,
    caso_de_uso: RemoverServicoDaOS,
) -> None:
    await caso_de_uso.executar(id, servico_id)


async def incluir_peca_controller(
    id: UUID,
    dados: IncluirPecaRequest,
    caso_de_uso: IncluirPecaNaOS,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, dados.peca_id, dados.quantidade))


async def remover_peca_controller(
    id: UUID,
    peca_id: UUID,
    caso_de_uso: RemoverPecaDaOS,
) -> None:
    await caso_de_uso.executar(id, peca_id)


async def concluir_orcamento_controller(
    id: UUID,
    usuario_id: UUID,
    caso_de_uso: FinalizarOrcamento,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, usuario_id))


async def cancelar_os_controller(
    id: UUID,
    dados: CancelarOSRequest,
    usuario_id: UUID,
    caso_de_uso: CancelarOS,
) -> OSResponse:
    return apresentar_os(await caso_de_uso.executar(id, usuario_id, dados.motivo))


async def iniciar_execucao_controller(
    id: UUID,
    usuario_id: UUID,
    caso_de_uso: IniciarExecucao,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, usuario_id))


async def concluir_manutencao_controller(
    id: UUID,
    usuario_id: UUID,
    caso_de_uso: ConcluirManutencao,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, usuario_id))


async def entregar_veiculo_controller(
    id: UUID,
    usuario_id: UUID,
    caso_de_uso: EntregarVeiculo,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, usuario_id))


async def aprovar_orcamento_no_balcao_controller(
    id: UUID,
    usuario_id: UUID,
    caso_de_uso: AprovarOrcamentoNoBalcao,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, usuario_id))


async def rejeitar_orcamento_no_balcao_controller(
    id: UUID,
    usuario_id: UUID,
    caso_de_uso: RejeitarOrcamentoNoBalcao,
) -> OSItensResponse:
    return apresentar_os_itens(await caso_de_uso.executar(id, usuario_id))
