"""Webhook de decisão do orçamento pela rota HTTP, com PostgreSQL real: uma situação da tabela da
seção 4.4 do blueprint por teste (RF-28, ADR 0007, RNF-13)."""

from uuid import uuid4

import pytest
from sqlalchemy import text

from domain.entities.usuario import Usuario
from domain.value_objects.perfil_usuario import PerfilUsuario
from presentation.main import app

ROTA = "/webhooks/orcamento"
ABERTURA = {
    "documento": "529.982.247-25",
    "placa": "ABC1D23",
    "cliente": {"nome": "Maria Silva", "email": "maria@exemplo.com", "telefone": "11987654321"},
    "veiculo": {"marca": "Fiat", "modelo": "Uno", "ano": 2015},
}
PECA = {
    "codigo_referencia": "FLT-001",
    "nome": "Filtro de óleo",
    "preco_unitario": "35.90",
    "prazo_reposicao_dias": 3,
    "quantidade_fisica_inicial": 5,
}


async def _inserir_usuario(conexao, perfil: PerfilUsuario) -> Usuario:
    usuario = Usuario(
        nome=perfil.value.title(),
        email=f"{perfil.value.lower()}-{uuid4().hex[:8]}@oficina.com",
        senha_hash="hash",
        perfil=perfil,
    )
    await conexao.execute(
        text(
            "INSERT INTO usuarios (id, nome, email, senha_hash, perfil, ativo) "
            "VALUES (:id, :nome, :email, :senha_hash, :perfil, true)"
        ),
        {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "senha_hash": usuario.senha_hash,
            "perfil": perfil.value,
        },
    )
    return usuario


def _token(usuario: Usuario) -> dict[str, str]:
    return {"Authorization": f"Bearer {app.state.token_service.emitir(usuario)}"}


def _chave() -> dict[str, str]:
    return {"X-API-Key": app.state.chave_do_webhook}


class Oficina:
    """Uma peça com saldo e a OS que a reserva, levada até `AGUARDANDO_APROVACAO` pelas rotas."""

    def __init__(self, cliente_http, gerente: Usuario, atendente: Usuario, mecanico: Usuario):
        self.http = cliente_http
        self.gerente = gerente
        self.atendente = atendente
        self.mecanico = mecanico
        self.peca_id = ""
        self.os: dict = {}

    async def preparar(self) -> None:
        peca = await self.http.post("/pecas", json=PECA, headers=_token(self.gerente))
        self.peca_id = peca.json()["id"]
        aberta = await self.http.post(
            "/ordens-servico", json=ABERTURA, headers=_token(self.atendente)
        )
        self.os = aberta.json()
        base = f"/ordens-servico/{self.os['id']}"
        await self.http.post(f"{base}/mecanico", headers=_token(self.mecanico))
        await self.http.post(
            f"{base}/pecas",
            json={"peca_id": self.peca_id, "quantidade": 2},
            headers=_token(self.mecanico),
        )
        resposta = await self.http.post(f"{base}/orcamento", headers=_token(self.mecanico))
        assert resposta.status_code == 200

    def notificacao(self, decisao: str = "APROVADO", id_notificacao: str = "pagamento-9f2c"):
        return {
            "id_notificacao": id_notificacao,
            "numero_os": self.os["numero"],
            "decisao": decisao,
        }

    async def notificar(self, corpo: dict, cabecalhos: dict | None = None):
        return await self.http.post(
            ROTA, json=corpo, headers=_chave() if cabecalhos is None else cabecalhos
        )

    async def detalhe(self) -> dict:
        resposta = await self.http.get(
            f"/ordens-servico/{self.os['id']}", headers=_token(self.gerente)
        )
        return resposta.json()

    async def estoque(self) -> tuple[int, int]:
        resposta = await self.http.get(f"/pecas/{self.peca_id}", headers=_token(self.gerente))
        corpo = resposta.json()
        return corpo["quantidade_reservada"], corpo["saldo_disponivel"]


@pytest.fixture
async def oficina(cliente_http, conexao) -> Oficina:
    oficina = Oficina(
        cliente_http,
        await _inserir_usuario(conexao, PerfilUsuario.GERENTE),
        await _inserir_usuario(conexao, PerfilUsuario.ATENDENTE),
        await _inserir_usuario(conexao, PerfilUsuario.MECANICO),
    )
    await oficina.preparar()
    return oficina


@pytest.mark.parametrize("cabecalhos", [{}, {"X-API-Key": "chave-errada"}])
async def test_chave_ausente_ou_errada_responde_401(oficina, cabecalhos):
    resposta = await oficina.notificar(oficina.notificacao(), cabecalhos)

    assert resposta.status_code == 401
    assert resposta.json()["codigo"] == "NAO_AUTENTICADO"
    assert (await oficina.detalhe())["status"] == "AGUARDANDO_APROVACAO"


@pytest.mark.parametrize(
    "alteracao",
    [{"decisao": "TALVEZ"}, {"id_notificacao": ""}, {"id_notificacao": "x" * 101}],
)
async def test_corpo_fora_do_dto_responde_422_entrada_invalida(oficina, alteracao):
    resposta = await oficina.notificar(oficina.notificacao() | alteracao)

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "ENTRADA_INVALIDA"


@pytest.mark.parametrize("numero", ["111-AAAAAAAA", "numero-malformado"])
async def test_numero_inexistente_ou_malformado_responde_404(oficina, numero):
    resposta = await oficina.notificar(oficina.notificacao() | {"numero_os": numero})

    assert resposta.status_code == 404
    assert resposta.json()["codigo"] == "ENTIDADE_NAO_ENCONTRADA"


async def test_os_fora_de_aguardando_aprovacao_responde_422(oficina):
    await oficina.notificar(oficina.notificacao(id_notificacao="primeira"))

    resposta = await oficina.notificar(oficina.notificacao(id_notificacao="segunda"))

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "REGRA_DE_NEGOCIO_VIOLADA"


async def test_aprovado_leva_a_os_a_aguardando_execucao_com_origem_cliente(oficina):
    resposta = await oficina.notificar(oficina.notificacao("APROVADO"))

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert (corpo["numero_os"], corpo["status"], corpo["id_notificacao"]) == (
        oficina.os["numero"],
        "AGUARDANDO_EXECUCAO",
        "pagamento-9f2c",
    )
    assert corpo["processada_em"]
    registro = (await oficina.detalhe())["historico"][-1]
    assert (registro["status_novo"], registro["origem"], registro["usuario_id"]) == (
        "AGUARDANDO_EXECUCAO",
        "CLIENTE",
        None,
    )


async def test_recusado_cancela_a_os_e_devolve_as_reservas(oficina):
    assert await oficina.estoque() == (2, 3)

    resposta = await oficina.notificar(oficina.notificacao("RECUSADO"))

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CANCELADA"
    registro = (await oficina.detalhe())["historico"][-1]
    assert (registro["status_novo"], registro["origem"], registro["usuario_id"]) == (
        "CANCELADA",
        "CLIENTE",
        None,
    )
    assert await oficina.estoque() == (0, 5)


async def test_reenvio_identico_devolve_a_resposta_original_sem_efeito_novo(oficina, conexao):
    original = await oficina.notificar(oficina.notificacao("RECUSADO"))
    historico = (await oficina.detalhe())["historico"]

    reenvio = await oficina.notificar(oficina.notificacao("RECUSADO"))

    assert reenvio.status_code == 200
    assert reenvio.json() == original.json()
    assert (await oficina.detalhe())["historico"] == historico
    assert await oficina.estoque() == (0, 5)
    registradas = await conexao.scalar(text("SELECT count(*) FROM notificacoes_orcamento"))
    assert registradas == 1


async def test_mesmo_id_com_outra_decisao_responde_422_notificacao_divergente(oficina):
    await oficina.notificar(oficina.notificacao("APROVADO"))

    resposta = await oficina.notificar(oficina.notificacao("RECUSADO"))

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "NOTIFICACAO_DIVERGENTE"
    assert (await oficina.detalhe())["status"] == "AGUARDANDO_EXECUCAO"
