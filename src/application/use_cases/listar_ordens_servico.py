from collections.abc import Awaitable, Callable, Iterable
from dataclasses import replace
from uuid import UUID

from application.dtos.ordem_servico import (
    CriteriosDaListagem,
    ListagemDeOrdensServico,
    ResumoDaOrdemServico,
)
from domain.repositories.cliente_repository import ClienteRepository
from domain.repositories.ordem_servico_repository import OrdemServicoRepository
from domain.repositories.usuario_repository import UsuarioRepository
from domain.repositories.veiculo_repository import VeiculoRepository
from domain.value_objects.filtro_ordens_servico import FiltroOrdensServico


class ListarOrdensServico:
    """OS filtradas por status, mecânico, cliente, veículo e período de abertura (RF-14).

    Documento ou placa sem cadastro não têm OS, então a listagem volta vazia, e não com 404. A
    placa vale para todos os veículos que a tiveram, inclusive os excluídos (RF-09).
    """

    def __init__(
        self,
        ordens: OrdemServicoRepository,
        clientes: ClienteRepository,
        veiculos: VeiculoRepository,
        usuarios: UsuarioRepository,
    ):
        self._ordens = ordens
        self._clientes = clientes
        self._veiculos = veiculos
        self._usuarios = usuarios

    async def executar(self, criterios: CriteriosDaListagem) -> ListagemDeOrdensServico:
        filtro = FiltroOrdensServico(
            status=criterios.status,
            mecanico_id=criterios.mecanico_id,
            abertura_de=criterios.abertura_de,
            abertura_ate=criterios.abertura_ate,
        )
        if criterios.documento is not None:
            cliente = await self._clientes.buscar_por_documento(criterios.documento)
            if cliente is None:
                return ListagemDeOrdensServico(
                    itens=(), total=0, limit=criterios.limit, offset=criterios.offset
                )
            filtro = replace(filtro, cliente_id=cliente.id)
        if criterios.placa is not None:
            veiculos_da_placa = await self._veiculos.listar_por_placa(criterios.placa)
            if not veiculos_da_placa:
                return ListagemDeOrdensServico(
                    itens=(), total=0, limit=criterios.limit, offset=criterios.offset
                )
            filtro = replace(
                filtro, veiculos_ids=frozenset(veiculo.id for veiculo in veiculos_da_placa)
            )

        ordens, total = await self._ordens.listar(
            filtro, limit=criterios.limit, offset=criterios.offset
        )
        clientes = await _buscar_todos(
            {os.cliente_id for os in ordens}, self._clientes.buscar_por_id
        )
        veiculos = await _buscar_todos(
            {os.veiculo_id for os in ordens}, self._veiculos.buscar_por_id
        )
        mecanicos = await _buscar_todos(
            {os.mecanico_id for os in ordens if os.mecanico_id is not None},
            self._usuarios.buscar_por_id,
        )
        itens = tuple(
            ResumoDaOrdemServico.de_entidades(
                os=os,
                cliente=clientes[os.cliente_id],
                veiculo=veiculos[os.veiculo_id],
                mecanico=mecanicos.get(os.mecanico_id),
            )
            for os in ordens
        )
        return ListagemDeOrdensServico(
            itens=itens, total=total, limit=criterios.limit, offset=criterios.offset
        )


async def _buscar_todos[T](
    ids: Iterable[UUID], buscar: Callable[[UUID], Awaitable[T | None]]
) -> dict[UUID, T | None]:
    """Cada identificador é lido uma vez, mesmo que vários registros o citem."""
    return {id: await buscar(id) for id in ids}
