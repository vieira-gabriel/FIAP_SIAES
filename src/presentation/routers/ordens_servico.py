from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from application.dtos.ordem_servico import CriteriosDaListagem
from application.ports.token_service import UsuarioAutenticado
from application.use_cases.aprovar_orcamento_no_balcao import AprovarOrcamentoNoBalcao
from application.use_cases.atribuir_mecanico import AtribuirMecanico
from application.use_cases.cancelar_os import CancelarOS
from application.use_cases.concluir_manutencao import ConcluirManutencao
from application.use_cases.criar_os import (
    CriarOS,
    DadosDoNovoCliente,
    DadosDoNovoVeiculo,
)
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
from presentation.container import (
    AvisoAoCliente,
    obter_aprovar_orcamento_no_balcao,
    obter_atribuir_mecanico,
    obter_aviso_ao_cliente,
    obter_cancelar_os,
    obter_concluir_manutencao,
    obter_criar_os,
    obter_detalhar_ordem_servico,
    obter_entregar_veiculo,
    obter_finalizar_orcamento,
    obter_incluir_peca_na_os,
    obter_incluir_servico_na_os,
    obter_iniciar_execucao,
    obter_listar_ordens_servico,
    obter_rejeitar_orcamento_no_balcao,
    obter_remover_peca_da_os,
    obter_remover_servico_da_os,
)
from presentation.middlewares.dependencies import exigir_perfis
from presentation.schemas.erro import ErroResponse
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

router = APIRouter(
    prefix="/ordens-servico",
    tags=["Ordens de serviço"],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ErroResponse, "description": "Token ausente."},
        status.HTTP_403_FORBIDDEN: {"model": ErroResponse, "description": "Perfil sem permissão."},
    },
)

# RF-13: a abertura é do Atendente e do Gerente.
_ABERTURA = exigir_perfis(PerfilUsuario.ATENDENTE, PerfilUsuario.GERENTE)
# RF-16: a atribuição do mecânico é do Mecânico e do Gerente.
_ATRIBUICAO = exigir_perfis(PerfilUsuario.MECANICO, PerfilUsuario.GERENTE)
# RF-17: os itens e a conclusão do orçamento são do Mecânico e do Gerente.
_DIAGNOSTICO = exigir_perfis(PerfilUsuario.MECANICO, PerfilUsuario.GERENTE)
# RF-23: só o Gerente cancela a OS.
_CANCELAMENTO = exigir_perfis(PerfilUsuario.GERENTE)
# RF-20: o início da execução é do Mecânico atribuído e do Gerente; a OS confere o mecânico.
_EXECUCAO = exigir_perfis(PerfilUsuario.MECANICO, PerfilUsuario.GERENTE)
# RF-21: a conclusão é do Mecânico atribuído e do Gerente; a OS confere o mecânico.
_CONCLUSAO = exigir_perfis(PerfilUsuario.MECANICO, PerfilUsuario.GERENTE)
# RF-22: a entrega é da equipe de atendimento; o Mecânico não pode.
_ENTREGA = exigir_perfis(PerfilUsuario.ATENDENTE, PerfilUsuario.GERENTE)
# RF-26: a decisão que o cliente dá no balcão é registrada pela equipe de atendimento.
_BALCAO = exigir_perfis(PerfilUsuario.ATENDENTE, PerfilUsuario.GERENTE)
# RF-14, RF-15: a consulta é de todos os perfis.
_CONSULTA = exigir_perfis(PerfilUsuario.ATENDENTE, PerfilUsuario.MECANICO, PerfilUsuario.GERENTE)

_NAO_ENCONTRADO = {
    status.HTTP_404_NOT_FOUND: {
        "model": ErroResponse,
        "description": "Cliente ou veículo não cadastrado e sem os dados para cadastrá-lo.",
    }
}
_ABERTURA_INVALIDA = {
    status.HTTP_400_BAD_REQUEST: {
        "model": ErroResponse,
        "description": "Documento, placa ou dados de cadastro inválidos.",
    }
}
_FILTRO_INVALIDO = {
    status.HTTP_400_BAD_REQUEST: {
        "model": ErroResponse,
        "description": (
            "Documento ou placa inválidos, período sem fuso horário ou com início posterior ao fim."
        ),
    }
}
_MECANICO_OBRIGATORIO = {
    status.HTTP_400_BAD_REQUEST: {
        "model": ErroResponse,
        "description": "O Gerente não informou o `mecanico_id`.",
    }
}
_QUANTIDADE_INVALIDA = {
    status.HTTP_400_BAD_REQUEST: {
        "model": ErroResponse,
        "description": "Quantidade que não é um inteiro maior que zero.",
    }
}
_ITEM_NAO_ENCONTRADO = {
    status.HTTP_404_NOT_FOUND: {
        "model": ErroResponse,
        "description": "OS, serviço, peça ou item da OS não encontrado.",
    }
}
_ITEM_RECUSADO = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": ErroResponse,
        "description": (
            "OS fora de `EM_DIAGNOSTICO`, serviço ou peça excluído, item repetido ou "
            "dados fora do formato."
        ),
    }
}
_REGRA_VIOLADA = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": ErroResponse,
        "description": "Placa de outro cliente, documento já cadastrado ou dados fora do formato.",
    }
}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses=_ABERTURA_INVALIDA | _NAO_ENCONTRADO | _REGRA_VIOLADA,
)
async def abrir_os(
    dados: AbrirOSRequest,
    usuario: Annotated[UsuarioAutenticado, Depends(_ABERTURA)],
    abrir: Annotated[CriarOS, Depends(obter_criar_os, scope="function")],
) -> OSResponse:
    """Abre a OS em `RECEBIDA`. Cliente e veículo que não existem são cadastrados se os dados
    forem informados no corpo (RF-04, RF-07, RF-13)."""
    os = await abrir.executar(
        Documento.de_texto(dados.documento),
        Placa(dados.placa),
        usuario.usuario_id,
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
    return OSResponse.de_entidade(os)


@router.get("", responses=_FILTRO_INVALIDO)
async def listar_os(
    _usuario: Annotated[UsuarioAutenticado, Depends(_CONSULTA)],
    listar: Annotated[ListarOrdensServico, Depends(obter_listar_ordens_servico)],
    documento: Annotated[
        str | None,
        Query(
            description="CPF ou CNPJ do cliente, com ou sem pontuação.", examples=["529.982.247-25"]
        ),
    ] = None,
    placa: Annotated[
        str | None,
        Query(
            description="Placa do veículo, de qualquer veículo que a teve.", examples=["ABC1D23"]
        ),
    ] = None,
    status: Annotated[StatusOS | None, Query(description="Status atual da OS.")] = None,
    mecanico_id: Annotated[
        UUID | None,
        Query(
            description="Mecânico atribuído à OS.",
            examples=["3fa85f64-5717-4562-b3fc-2c963f66afa6"],
        ),
    ] = None,
    abertura_de: Annotated[
        datetime | None,
        Query(
            description="Início do período de abertura, com fuso horário.",
            examples=["2026-10-01T00:00:00-03:00"],
        ),
    ] = None,
    abertura_ate: Annotated[
        datetime | None,
        Query(
            description="Fim do período de abertura, com fuso horário.",
            examples=["2026-10-31T23:59:59-03:00"],
        ),
    ] = None,
) -> list[OSResumoResponse]:
    """As OS que atendem a todos os filtros informados, das mais recentes às mais antigas
    (RF-14). Sem filtros, lista todas."""
    resumos = await listar.executar(
        CriteriosDaListagem(
            documento=Documento.de_texto(documento) if documento else None,
            placa=Placa(placa) if placa else None,
            status=status,
            mecanico_id=mecanico_id,
            abertura_de=abertura_de,
            abertura_ate=abertura_ate,
        )
    )
    return [OSResumoResponse.de_resumo(resumo) for resumo in resumos]


@router.get(
    "/{id}",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErroResponse, "description": "OS não encontrada."}
    },
)
async def detalhar_os(
    id: UUID,
    _usuario: Annotated[UsuarioAutenticado, Depends(_CONSULTA)],
    detalhar: Annotated[DetalharOrdemServico, Depends(obter_detalhar_ordem_servico)],
) -> OSDetalheResponse:
    """Todos os dados da OS, com itens, quantidades reservadas e pendentes, histórico e a
    estimativa de entrega do momento da consulta (RF-15, RF-25)."""
    detalhe = await detalhar.executar(id, datetime.now(UTC))
    return OSDetalheResponse.de_detalhe(detalhe)


@router.post(
    "/{id}/mecanico",
    responses=_MECANICO_OBRIGATORIO
    | {
        status.HTTP_404_NOT_FOUND: {
            "model": ErroResponse,
            "description": "OS ou mecânico não encontrado.",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErroResponse,
            "description": "OS fora de `RECEBIDA` ou usuário que não é um mecânico ativo.",
        },
    },
)
async def atribuir_mecanico(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_ATRIBUICAO)],
    atribuir: Annotated[AtribuirMecanico, Depends(obter_atribuir_mecanico, scope="function")],
    dados: AtribuirMecanicoRequest | None = None,
) -> OSResponse:
    """O Mecânico assume a OS, e o Gerente a atribui ao mecânico informado em `mecanico_id`. A OS
    passa de `RECEBIDA` para `EM_DIAGNOSTICO` (RF-16)."""
    mecanico_id = dados.mecanico_id if dados else None
    if mecanico_id is None and usuario.perfil == PerfilUsuario.MECANICO:
        mecanico_id = usuario.usuario_id
    os = await atribuir.executar(id, mecanico_id, usuario.usuario_id)
    return OSResponse.de_entidade(os)


@router.post(
    "/{id}/servicos",
    status_code=status.HTTP_201_CREATED,
    responses=_ITEM_NAO_ENCONTRADO | _ITEM_RECUSADO,
)
async def incluir_servico(
    id: UUID,
    dados: IncluirServicoRequest,
    _usuario: Annotated[UsuarioAutenticado, Depends(_DIAGNOSTICO)],
    incluir: Annotated[IncluirServicoNaOS, Depends(obter_incluir_servico_na_os, scope="function")],
) -> OSItensResponse:
    """Inclui um serviço ativo do catálogo na OS, que precisa estar em `EM_DIAGNOSTICO` (RF-17)."""
    return OSItensResponse.de_entidade(await incluir.executar(id, dados.servico_id))


@router.delete(
    "/{id}/servicos/{servico_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ITEM_NAO_ENCONTRADO | _ITEM_RECUSADO,
)
async def remover_servico(
    id: UUID,
    servico_id: UUID,
    _usuario: Annotated[UsuarioAutenticado, Depends(_DIAGNOSTICO)],
    remover: Annotated[RemoverServicoDaOS, Depends(obter_remover_servico_da_os, scope="function")],
) -> None:
    """Tira o serviço da OS, que precisa estar em `EM_DIAGNOSTICO` (RF-17)."""
    await remover.executar(id, servico_id)


@router.post(
    "/{id}/pecas",
    status_code=status.HTTP_201_CREATED,
    responses=_QUANTIDADE_INVALIDA | _ITEM_NAO_ENCONTRADO | _ITEM_RECUSADO,
)
async def incluir_peca(
    id: UUID,
    dados: IncluirPecaRequest,
    _usuario: Annotated[UsuarioAutenticado, Depends(_DIAGNOSTICO)],
    incluir: Annotated[IncluirPecaNaOS, Depends(obter_incluir_peca_na_os, scope="function")],
) -> OSItensResponse:
    """Inclui uma peça ativa do catálogo na OS, com a quantidade, que precisa estar em
    `EM_DIAGNOSTICO`. A reserva no estoque só acontece na conclusão do orçamento (RF-17, RF-18)."""
    return OSItensResponse.de_entidade(await incluir.executar(id, dados.peca_id, dados.quantidade))


@router.delete(
    "/{id}/pecas/{peca_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ITEM_NAO_ENCONTRADO | _ITEM_RECUSADO,
)
async def remover_peca(
    id: UUID,
    peca_id: UUID,
    _usuario: Annotated[UsuarioAutenticado, Depends(_DIAGNOSTICO)],
    remover: Annotated[RemoverPecaDaOS, Depends(obter_remover_peca_da_os, scope="function")],
) -> None:
    """Tira a peça da OS, que precisa estar em `EM_DIAGNOSTICO` (RF-17)."""
    await remover.executar(id, peca_id)


@router.post(
    "/{id}/orcamento",
    responses=_ITEM_NAO_ENCONTRADO | _ITEM_RECUSADO,
)
async def concluir_orcamento(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_DIAGNOSTICO)],
    finalizar: Annotated[FinalizarOrcamento, Depends(obter_finalizar_orcamento, scope="function")],
    aviso: Annotated[AvisoAoCliente, Depends(obter_aviso_ao_cliente)],
) -> OSItensResponse:
    """Congela os valores vigentes do catálogo e envia o orçamento ao cliente: a OS passa de
    `EM_DIAGNOSTICO` para `AGUARDANDO_APROVACAO` (RF-17)."""
    return OSItensResponse.de_entidade(
        aviso.agendar(await finalizar.executar(id, usuario.usuario_id))
    )


@router.post(
    "/{id}/cancelamento",
    responses={
        status.HTTP_400_BAD_REQUEST: {
            "model": ErroResponse,
            "description": "O motivo contém o caractere '<'.",
        },
        status.HTTP_404_NOT_FOUND: {"model": ErroResponse, "description": "OS não encontrada."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErroResponse,
            "description": "Motivo em branco ou OS fora de `RECEBIDA` a `EM_EXECUCAO`.",
        },
    },
)
async def cancelar_os(
    id: UUID,
    dados: CancelarOSRequest,
    gerente: Annotated[UsuarioAutenticado, Depends(_CANCELAMENTO)],
    cancelar: Annotated[CancelarOS, Depends(obter_cancelar_os, scope="function")],
    aviso: Annotated[AvisoAoCliente, Depends(obter_aviso_ao_cliente)],
) -> OSResponse:
    """Cancela a OS com o motivo e devolve as peças reservadas ao estoque (RF-23, RF-18)."""
    return OSResponse.de_entidade(
        aviso.agendar(await cancelar.executar(id, gerente.usuario_id, dados.motivo))
    )


@router.post(
    "/{id}/execucao",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErroResponse, "description": "OS não encontrada."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErroResponse,
            "description": "A OS não está em `AGUARDANDO_EXECUCAO`.",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ErroResponse,
            "description": "Perfil sem permissão, ou mecânico que não é o atribuído à OS.",
        },
    },
)
async def iniciar_execucao(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_EXECUCAO)],
    iniciar: Annotated[IniciarExecucao, Depends(obter_iniciar_execucao, scope="function")],
    aviso: Annotated[AvisoAoCliente, Depends(obter_aviso_ao_cliente)],
) -> OSItensResponse:
    """A OS passa de `AGUARDANDO_EXECUCAO` para `EM_EXECUCAO`, o início é gravado e as peças
    reservadas recebem a baixa definitiva no estoque (RF-20)."""
    return OSItensResponse.de_entidade(
        aviso.agendar(await iniciar.executar(id, usuario.usuario_id))
    )


@router.post(
    "/{id}/conclusao",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErroResponse, "description": "OS não encontrada."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErroResponse,
            "description": "A OS não está em `EM_EXECUCAO`.",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ErroResponse,
            "description": "Perfil sem permissão, ou mecânico que não é o atribuído à OS.",
        },
    },
)
async def concluir_manutencao(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_CONCLUSAO)],
    concluir: Annotated[ConcluirManutencao, Depends(obter_concluir_manutencao, scope="function")],
    aviso: Annotated[AvisoAoCliente, Depends(obter_aviso_ao_cliente)],
) -> OSItensResponse:
    """A OS passa de `EM_EXECUCAO` para `FINALIZADA`, o momento da conclusão é gravado e os itens
    deixam de aceitar alterações (RF-21)."""
    return OSItensResponse.de_entidade(
        aviso.agendar(await concluir.executar(id, usuario.usuario_id))
    )


@router.post(
    "/{id}/entrega",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErroResponse, "description": "OS não encontrada."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": ErroResponse,
            "description": "A OS não está em `FINALIZADA`.",
        },
    },
)
async def entregar_veiculo(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_ENTREGA)],
    entregar: Annotated[EntregarVeiculo, Depends(obter_entregar_veiculo, scope="function")],
) -> OSItensResponse:
    """A OS passa de `FINALIZADA` para `ENTREGUE`, estado final, só para Atendente e Gerente
    (RF-22)."""
    return OSItensResponse.de_entidade(await entregar.executar(id, usuario.usuario_id))


_DECISAO_RECUSADA = {
    status.HTTP_404_NOT_FOUND: {"model": ErroResponse, "description": "OS não encontrada."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "model": ErroResponse,
        "description": "A OS não está em `AGUARDANDO_APROVACAO`.",
    },
}


@router.post("/{id}/orcamento/aprovacao", responses=_DECISAO_RECUSADA)
async def aprovar_orcamento_no_balcao(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_BALCAO)],
    aprovar: Annotated[
        AprovarOrcamentoNoBalcao, Depends(obter_aprovar_orcamento_no_balcao, scope="function")
    ],
) -> OSItensResponse:
    """Registra a aprovação que o cliente deu no balcão, com o funcionário no histórico: a OS vai
    a `AGUARDANDO_EXECUCAO`, ou a `AGUARDANDO_PECA` com peça pendente (RF-26)."""
    return OSItensResponse.de_entidade(await aprovar.executar(id, usuario.usuario_id))


@router.post("/{id}/orcamento/rejeicao", responses=_DECISAO_RECUSADA)
async def rejeitar_orcamento_no_balcao(
    id: UUID,
    usuario: Annotated[UsuarioAutenticado, Depends(_BALCAO)],
    rejeitar: Annotated[
        RejeitarOrcamentoNoBalcao, Depends(obter_rejeitar_orcamento_no_balcao, scope="function")
    ],
    aviso: Annotated[AvisoAoCliente, Depends(obter_aviso_ao_cliente)],
) -> OSItensResponse:
    """Registra a rejeição que o cliente deu no balcão: a OS é cancelada e as peças reservadas
    voltam ao estoque (RF-26, RF-18)."""
    return OSItensResponse.de_entidade(
        aviso.agendar(await rejeitar.executar(id, usuario.usuario_id))
    )
