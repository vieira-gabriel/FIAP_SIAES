from uuid import UUID

from application.use_cases.atualizar_servico import AtualizarServico
from application.use_cases.cadastrar_servico import CadastrarServico
from application.use_cases.detalhar_servico import DetalharServico
from application.use_cases.excluir_servico import ExcluirServico
from application.use_cases.listar_servicos import ListarServicos
from domain.value_objects.valor import Valor
from presentation.presenters.servico import apresentar_servico, apresentar_servicos
from presentation.schemas.servico import ServicoRequest, ServicoResponse


async def cadastrar_servico_controller(
    dados: ServicoRequest,
    caso_de_uso: CadastrarServico,
) -> ServicoResponse:
    servico = await caso_de_uso.executar(
        dados.codigo,
        dados.nome,
        dados.descricao,
        Valor(dados.valor_base),
        dados.tempo_estimado_minutos,
    )
    return apresentar_servico(servico)


async def listar_servicos_controller(caso_de_uso: ListarServicos) -> list[ServicoResponse]:
    return apresentar_servicos(await caso_de_uso.executar())


async def detalhar_servico_controller(
    id: UUID,
    caso_de_uso: DetalharServico,
) -> ServicoResponse:
    return apresentar_servico(await caso_de_uso.executar(id))


async def atualizar_servico_controller(
    id: UUID,
    dados: ServicoRequest,
    caso_de_uso: AtualizarServico,
) -> ServicoResponse:
    servico = await caso_de_uso.executar(
        id,
        dados.codigo,
        dados.nome,
        dados.descricao,
        Valor(dados.valor_base),
        dados.tempo_estimado_minutos,
    )
    return apresentar_servico(servico)


async def excluir_servico_controller(id: UUID, caso_de_uso: ExcluirServico) -> None:
    await caso_de_uso.executar(id)
