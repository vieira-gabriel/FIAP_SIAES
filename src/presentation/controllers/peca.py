from uuid import UUID

from application.use_cases.ajustar_quantidade_fisica_da_peca import AjustarQuantidadeFisicaDaPeca
from application.use_cases.atualizar_peca import AtualizarPeca
from application.use_cases.cadastrar_peca import CadastrarPeca
from application.use_cases.detalhar_peca import DetalharPeca
from application.use_cases.excluir_peca import ExcluirPeca
from application.use_cases.listar_pecas import ListarPecas
from application.use_cases.repor_peca import ReporPeca
from domain.value_objects.valor import Valor
from presentation.presenters.peca import apresentar_peca, apresentar_pecas
from presentation.schemas.peca import (
    AjusteQuantidadeFisicaRequest,
    CadastrarPecaRequest,
    PecaRequest,
    PecaResponse,
    ReposicaoRequest,
)


async def cadastrar_peca_controller(
    dados: CadastrarPecaRequest,
    caso_de_uso: CadastrarPeca,
) -> PecaResponse:
    peca = await caso_de_uso.executar(
        dados.codigo_referencia,
        dados.nome,
        Valor(dados.preco_unitario),
        dados.prazo_reposicao_dias,
        dados.quantidade_fisica_inicial,
    )
    return apresentar_peca(peca)


async def listar_pecas_controller(caso_de_uso: ListarPecas) -> list[PecaResponse]:
    return apresentar_pecas(await caso_de_uso.executar())


async def detalhar_peca_controller(
    id: UUID,
    caso_de_uso: DetalharPeca,
) -> PecaResponse:
    return apresentar_peca(await caso_de_uso.executar(id))


async def atualizar_peca_controller(
    id: UUID,
    dados: PecaRequest,
    caso_de_uso: AtualizarPeca,
) -> PecaResponse:
    peca = await caso_de_uso.executar(
        id,
        dados.codigo_referencia,
        dados.nome,
        Valor(dados.preco_unitario),
        dados.prazo_reposicao_dias,
    )
    return apresentar_peca(peca)


async def excluir_peca_controller(id: UUID, caso_de_uso: ExcluirPeca) -> None:
    await caso_de_uso.executar(id)


async def repor_peca_controller(
    id: UUID,
    dados: ReposicaoRequest,
    caso_de_uso: ReporPeca,
) -> PecaResponse:
    return apresentar_peca(await caso_de_uso.executar(id, dados.quantidade))


async def ajustar_quantidade_fisica_controller(
    id: UUID,
    dados: AjusteQuantidadeFisicaRequest,
    caso_de_uso: AjustarQuantidadeFisicaDaPeca,
) -> PecaResponse:
    return apresentar_peca(await caso_de_uso.executar(id, dados.quantidade_fisica))
