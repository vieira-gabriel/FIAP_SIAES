from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from domain.entities.cliente import Cliente
from domain.entities.ordem_servico import ItemPeca, ItemServico, OrdemServico
from domain.entities.usuario import Usuario
from domain.entities.veiculo import Veiculo
from domain.value_objects.documento import Documento
from domain.value_objects.placa import Placa
from domain.value_objects.status_os import StatusOS


@dataclass(frozen=True)
class CriteriosDaListagem:
    """Critérios como chegam da requisição, antes de documento e placa virarem identificadores."""

    documento: Documento | None = None
    placa: Placa | None = None
    status: StatusOS | None = None
    mecanico_id: UUID | None = None
    abertura_de: datetime | None = None
    abertura_ate: datetime | None = None


@dataclass(frozen=True)
class OrdemServicoDTO:
    """Representação de saída da OS na abertura e nas transições (RF-13, RF-16 a RF-23)."""

    id: UUID
    numero: str
    status: str
    cliente_id: UUID
    veiculo_id: UUID
    atendente_id: UUID
    mecanico_id: UUID | None
    data_abertura: datetime
    servicos: tuple["ItemServicoDTO", ...] = ()
    pecas: tuple["ItemPecaDTO", ...] = ()

    @classmethod
    def de_entidade(cls, os: OrdemServico) -> "OrdemServicoDTO":
        return cls(
            id=os.id,
            numero=os.numero.valor,
            status=os.status.value,
            cliente_id=os.cliente_id,
            veiculo_id=os.veiculo_id,
            atendente_id=os.atendente_id,
            mecanico_id=os.mecanico_id,
            data_abertura=os.data_abertura,
            servicos=tuple(ItemServicoDTO.de_entidade(item) for item in os.servicos),
            pecas=tuple(ItemPecaDTO.de_entidade(item) for item in os.pecas),
        )


@dataclass(frozen=True)
class ResumoDaOrdemServico:
    """Representação de saída da OS na listagem (RF-14)."""

    id: UUID
    numero: str
    status: str
    cliente_nome: str
    placa: str
    mecanico_nome: str | None
    data_abertura: datetime
    valor_total: Decimal | None

    @classmethod
    def de_entidades(
        cls,
        os: OrdemServico,
        cliente: Cliente,
        veiculo: Veiculo,
        mecanico: Usuario | None,
    ) -> "ResumoDaOrdemServico":
        return cls(
            id=os.id,
            numero=os.numero.valor,
            status=os.status.value,
            cliente_nome=cliente.nome,
            placa=veiculo.placa.valor,
            mecanico_nome=mecanico.nome if mecanico else None,
            data_abertura=os.data_abertura,
            valor_total=os.orcamento.total.valor if os.orcamento else None,
        )


@dataclass(frozen=True)
class ClienteResumoDTO:
    id: UUID
    nome: str


@dataclass(frozen=True)
class VeiculoResumoDTO:
    id: UUID
    placa: str
    marca: str
    modelo: str


@dataclass(frozen=True)
class ItemServicoDTO:
    servico_id: UUID
    nome: str
    preco_congelado: Decimal
    tempo_estimado_minutos: int

    @classmethod
    def de_entidade(cls, item: ItemServico) -> "ItemServicoDTO":
        return cls(
            servico_id=item.servico_id,
            nome=item.nome,
            preco_congelado=item.preco_congelado.valor,
            tempo_estimado_minutos=item.tempo_estimado_minutos,
        )


@dataclass(frozen=True)
class ItemPecaDTO:
    peca_id: UUID
    nome: str
    quantidade: int
    preco_unitario_congelado: Decimal
    prazo_reposicao_dias: int
    quantidade_reservada: int
    quantidade_pendente: int

    @classmethod
    def de_entidade(cls, item: ItemPeca) -> "ItemPecaDTO":
        return cls(
            peca_id=item.peca_id,
            nome=item.nome,
            quantidade=item.quantidade,
            preco_unitario_congelado=item.preco_unitario_congelado.valor,
            prazo_reposicao_dias=item.prazo_reposicao_dias,
            quantidade_reservada=item.quantidade_reservada,
            quantidade_pendente=item.quantidade_pendente,
        )


@dataclass(frozen=True)
class OrcamentoDTO:
    subtotal_servicos: Decimal
    subtotal_pecas: Decimal
    total: Decimal


@dataclass(frozen=True)
class RegistroHistoricoDTO:
    status_anterior: str | None
    status_novo: str
    data_hora: datetime
    origem: str
    usuario_id: UUID | None
    motivo: str | None


@dataclass(frozen=True)
class DetalheDaOrdemServico:
    """Representação de saída detalhada da OS (RF-15, RF-25)."""

    id: UUID
    numero: str
    status: str
    data_abertura: datetime
    data_inicio_execucao: datetime | None
    data_finalizacao: datetime | None
    cliente: ClienteResumoDTO
    veiculo: VeiculoResumoDTO
    atendente_id: UUID
    mecanico_id: UUID | None
    servicos: tuple[ItemServicoDTO, ...]
    pecas: tuple[ItemPecaDTO, ...]
    orcamento: OrcamentoDTO | None
    estimativa_entrega: datetime | None
    historico: tuple[RegistroHistoricoDTO, ...]

    @classmethod
    def de_entidades(
        cls,
        os: OrdemServico,
        cliente: Cliente,
        veiculo: Veiculo,
        estimativa_entrega: datetime | None,
    ) -> "DetalheDaOrdemServico":
        return cls(
            id=os.id,
            numero=os.numero.valor,
            status=os.status.value,
            data_abertura=os.data_abertura,
            data_inicio_execucao=os.data_inicio_execucao,
            data_finalizacao=os.data_finalizacao,
            cliente=ClienteResumoDTO(id=cliente.id, nome=cliente.nome),
            veiculo=VeiculoResumoDTO(
                id=veiculo.id,
                placa=veiculo.placa.valor,
                marca=veiculo.marca,
                modelo=veiculo.modelo,
            ),
            atendente_id=os.atendente_id,
            mecanico_id=os.mecanico_id,
            servicos=tuple(ItemServicoDTO.de_entidade(item) for item in os.servicos),
            pecas=tuple(ItemPecaDTO.de_entidade(item) for item in os.pecas),
            orcamento=(
                OrcamentoDTO(
                    subtotal_servicos=os.orcamento.subtotal_servicos.valor,
                    subtotal_pecas=os.orcamento.subtotal_pecas.valor,
                    total=os.orcamento.total.valor,
                )
                if os.orcamento is not None
                else None
            ),
            estimativa_entrega=estimativa_entrega,
            historico=tuple(
                RegistroHistoricoDTO(
                    status_anterior=r.status_anterior.value if r.status_anterior else None,
                    status_novo=r.status_novo.value,
                    data_hora=r.data_hora,
                    origem=r.origem.value,
                    usuario_id=r.usuario_id,
                    motivo=r.motivo,
                )
                for r in os.historico
            ),
        )
