from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

_MAIOR_INTEIRO = 2_147_483_647

TABELA_CORRESPONDENCIA_STATUS = """| Status do enunciado | Status do sistema |
| :-- | :-- |
| Recebida | `RECEBIDA` |
| Diagnóstico | `EM_DIAGNOSTICO` |
| Aguardando Aprovação | `AGUARDANDO_APROVACAO` |
| Execução | `AGUARDANDO_PECA`, `AGUARDANDO_EXECUCAO`, `EM_EXECUCAO` |
| Finalizada | `FINALIZADA` |
| Entregue | `ENTREGUE` |
| (não citado) | `CANCELADA` |"""


class ClienteNovoRequest(BaseModel):
    """Dados para cadastrar o cliente no mesmo fluxo, quando o documento ainda não existe."""

    nome: str = Field(min_length=1, max_length=200, examples=["Maria Silva"])
    email: str = Field(min_length=3, max_length=254, examples=["maria@exemplo.com"])
    telefone: str = Field(min_length=1, max_length=30, examples=["(11) 98765-4321"])


class VeiculoNovoRequest(BaseModel):
    """Dados para cadastrar o veículo no mesmo fluxo, quando a placa ainda não existe."""

    marca: str = Field(min_length=1, max_length=50, examples=["Fiat"])
    modelo: str = Field(min_length=1, max_length=100, examples=["Uno"])
    ano: int = Field(examples=[2015])


class AtribuirMecanicoRequest(BaseModel):
    """O Mecânico omite o campo, porque atribui a OS a si mesmo; o Gerente informa o mecânico."""

    mecanico_id: UUID | None = Field(
        default=None, examples=["3fa85f64-5717-4562-b3fc-2c963f66afa6"]
    )


class CancelarOSRequest(BaseModel):
    motivo: str = Field(examples=["Cliente desistiu do serviço"])


class AbrirOSRequest(BaseModel):
    documento: str = Field(min_length=1, max_length=20, examples=["529.982.247-25"])
    placa: str = Field(min_length=1, max_length=12, examples=["ABC1D23"])
    cliente: ClienteNovoRequest | None = None
    veiculo: VeiculoNovoRequest | None = None


class OSResponse(BaseModel):
    id: UUID
    numero: str = Field(examples=["529-7F3A9C2B"])
    status: str = Field(examples=["RECEBIDA"])
    cliente_id: UUID
    veiculo_id: UUID
    atendente_id: UUID
    mecanico_id: UUID | None
    data_abertura: datetime


class OSResumoResponse(BaseModel):
    id: UUID
    numero: str = Field(examples=["529-7F3A9C2B"])
    status: str = Field(examples=["RECEBIDA"])
    cliente_nome: str
    placa: str
    mecanico_nome: str | None
    data_abertura: datetime
    valor_total: Decimal | None


class ClienteResumo(BaseModel):
    id: UUID
    nome: str


class VeiculoResumo(BaseModel):
    id: UUID
    placa: str
    marca: str
    modelo: str


class ItemServicoResponse(BaseModel):
    servico_id: UUID
    nome: str
    preco_congelado: Decimal
    tempo_estimado_minutos: int


class ItemPecaResponse(BaseModel):
    peca_id: UUID
    nome: str
    quantidade: int
    preco_unitario_congelado: Decimal
    prazo_reposicao_dias: int
    quantidade_reservada: int
    quantidade_pendente: int


class OrcamentoResponse(BaseModel):
    subtotal_servicos: Decimal
    subtotal_pecas: Decimal
    total: Decimal


class RegistroHistoricoResponse(BaseModel):
    status_anterior: str | None
    status_novo: str
    data_hora: datetime
    origem: str
    usuario_id: UUID | None
    motivo: str | None


class OSDetalheResponse(BaseModel):
    id: UUID
    numero: str
    status: str
    data_abertura: datetime
    data_inicio_execucao: datetime | None
    data_finalizacao: datetime | None
    cliente: ClienteResumo
    veiculo: VeiculoResumo
    atendente_id: UUID
    mecanico_id: UUID | None
    servicos: list[ItemServicoResponse]
    pecas: list[ItemPecaResponse]
    orcamento: OrcamentoResponse | None
    estimativa_entrega: datetime | None
    historico: list[RegistroHistoricoResponse]


class IncluirServicoRequest(BaseModel):
    servico_id: UUID = Field(examples=["3fa85f64-5717-4562-b3fc-2c963f66afa6"])


class IncluirPecaRequest(BaseModel):
    peca_id: UUID = Field(examples=["3fa85f64-5717-4562-b3fc-2c963f66afa6"])
    quantidade: int = Field(le=_MAIOR_INTEIRO, examples=[2])


class OSItensResponse(BaseModel):
    """A OS depois de uma mudança nos itens ou na conclusão do orçamento: o status, os itens e o
    orçamento (nulo enquanto os valores não foram congelados)."""

    id: UUID
    numero: str = Field(examples=["529-7F3A9C2B"])
    status: str = Field(examples=["EM_DIAGNOSTICO"])
    servicos: list[ItemServicoResponse]
    pecas: list[ItemPecaResponse]
    orcamento: OrcamentoResponse | None
