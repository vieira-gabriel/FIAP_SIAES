"""E-mail ao cliente depois da confirmação da transição, pelas rotas HTTP e com PostgreSQL real
(RF-29, ADR 0008)."""

import email
import socketserver
import threading
from collections.abc import Iterator
from email.policy import default
from uuid import uuid4

import pytest
from sqlalchemy import text

from domain.entities.usuario import Usuario
from domain.value_objects.perfil_usuario import PerfilUsuario
from infrastructure.database.unidade_de_trabalho import UnidadeDeTrabalhoSqlAlchemy
from infrastructure.notificacoes.smtp_notificador_de_status import SmtpNotificadorDeStatus
from presentation.main import app

DOCUMENTO = "529.982.247-25"
EMAIL_DO_CLIENTE = "maria@exemplo.com"
ABERTURA = {
    "documento": DOCUMENTO,
    "placa": "ABC1D23",
    "cliente": {"nome": "Maria Silva", "email": EMAIL_DO_CLIENTE, "telefone": "11987654321"},
    "veiculo": {"marca": "Fiat", "modelo": "Uno", "ano": 2015},
}
MOTIVO = {"motivo": "Cliente desistiu do serviço"}


async def _inserir_usuario(conexao, perfil: PerfilUsuario) -> dict[str, str]:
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
    return {"Authorization": f"Bearer {app.state.token_service.emitir(usuario)}"}


@pytest.fixture
async def equipe(cliente_http, conexao) -> dict[PerfilUsuario, dict[str, str]]:
    return {perfil: await _inserir_usuario(conexao, perfil) for perfil in PerfilUsuario}


async def _abrir_os(cliente_http, equipe) -> dict:
    resposta = await cliente_http.post(
        "/ordens-servico", json=ABERTURA, headers=equipe[PerfilUsuario.ATENDENTE]
    )
    assert resposta.status_code == 201
    return resposta.json()


async def _cancelar(cliente_http, equipe, os: dict):
    return await cliente_http.post(
        f"/ordens-servico/{os['id']}/cancelamento",
        json=MOTIVO,
        headers=equipe[PerfilUsuario.GERENTE],
    )


async def _concluir_orcamento(cliente_http, equipe, os: dict) -> None:
    base = f"/ordens-servico/{os['id']}"
    mecanico = equipe[PerfilUsuario.MECANICO]
    assert (await cliente_http.post(f"{base}/mecanico", headers=mecanico)).status_code == 200
    assert (await cliente_http.post(f"{base}/orcamento", headers=mecanico)).status_code == 200


async def test_cancelamento_envia_o_email_depois_da_confirmacao(
    cliente_http, equipe, emails_enviados
):
    os = await _abrir_os(cliente_http, equipe)

    resposta = await _cancelar(cliente_http, equipe, os)

    assert resposta.status_code == 200
    [enviado] = emails_enviados
    assert enviado["destinatario"] == EMAIL_DO_CLIENTE
    assert enviado["assunto"] == f"SIAES - OS {os['numero']}: Ordem de serviço cancelada"
    assert f"/cliente/#numero={os['numero']}" in enviado["corpo"]
    assert "Motivo: Cliente desistiu do serviço" in enviado["corpo"]


async def test_orcamento_e_rejeicao_publica_enviam_um_email_cada(
    cliente_http, equipe, emails_enviados
):
    os = await _abrir_os(cliente_http, equipe)
    await _concluir_orcamento(cliente_http, equipe, os)

    resposta = await cliente_http.post(
        "/acompanhamento/rejeicao", json={"numero": os["numero"], "documento": DOCUMENTO}
    )

    assert resposta.status_code == 200
    assert [enviado["assunto"] for enviado in emails_enviados] == [
        f"SIAES - OS {os['numero']}: Orçamento aguardando aprovação",
        f"SIAES - OS {os['numero']}: Ordem de serviço cancelada",
    ]
    assert "O orçamento foi recusado." in emails_enviados[1]["corpo"]


async def test_transicao_recusada_nao_envia_email(cliente_http, equipe, emails_enviados):
    os = await _abrir_os(cliente_http, equipe)
    await _cancelar(cliente_http, equipe, os)

    resposta = await _cancelar(cliente_http, equipe, os)

    assert resposta.status_code == 422
    assert len(emails_enviados) == 1


async def test_transicao_desfeita_na_confirmacao_nao_envia_email(
    cliente_http, equipe, emails_enviados, conexao, monkeypatch
):
    os = await _abrir_os(cliente_http, equipe)

    async def falhar(_unidade):
        raise RuntimeError("falha simulada na confirmação")

    monkeypatch.setattr(UnidadeDeTrabalhoSqlAlchemy, "confirmar", falhar)
    # O transporte de teste repassa a exceção depois da resposta 500 do tratador global.
    with pytest.raises(RuntimeError, match="falha simulada na confirmação"):
        await _cancelar(cliente_http, equipe, os)

    assert emails_enviados == []
    status = await conexao.scalar(
        text("SELECT status FROM ordens_servico WHERE id = :id"), {"id": os["id"]}
    )
    assert status == "RECEBIDA"


async def test_falha_do_smtp_nao_altera_a_resposta_e_vai_ao_log(
    cliente_http, equipe, monkeypatch, caplog
):
    os = await _abrir_os(cliente_http, equipe)
    # Nenhum servidor escuta nesta porta: a conexão é recusada.
    monkeypatch.setattr(
        app.state,
        "notificador_de_status",
        SmtpNotificadorDeStatus(host="127.0.0.1", porta=_porta_livre(), remetente="s@siaes.local"),
    )

    resposta = await _cancelar(cliente_http, equipe, os)

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "CANCELADA"
    assert f"Falha ao enviar o e-mail da OS {os['numero']} com o status CANCELADA" in caplog.text
    assert EMAIL_DO_CLIENTE not in caplog.text


class _SessaoSmtp(socketserver.StreamRequestHandler):
    """O mínimo do protocolo SMTP que o `smtplib` usa para enviar uma mensagem."""

    def handle(self):
        self._responder("220 servidor de teste")
        while linha := self.rfile.readline():
            comando = linha.strip().upper()
            if comando == b"DATA":
                self._responder("354 termine com uma linha com um ponto")
                self.server.mensagens.append(self._ler_mensagem())
                self._responder("250 recebida")
            elif comando == b"QUIT":
                self._responder("221 tchau")
                return
            else:
                self._responder("250 ok")

    def _ler_mensagem(self) -> bytes:
        linhas = []
        while (linha := self.rfile.readline()) not in (b".\r\n", b""):
            linhas.append(linha)
        return b"".join(linhas)

    def _responder(self, texto: str) -> None:
        self.wfile.write(texto.encode() + b"\r\n")


@pytest.fixture
def servidor_smtp() -> Iterator[socketserver.ThreadingTCPServer]:
    servidor = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _SessaoSmtp)
    servidor.daemon_threads = True
    servidor.mensagens = []
    thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    yield servidor
    servidor.shutdown()
    servidor.server_close()


def _porta_livre() -> int:
    with socketserver.TCPServer(("127.0.0.1", 0), socketserver.BaseRequestHandler) as servidor:
        return servidor.server_address[1]


async def test_envio_pelo_smtp_em_texto_puro(cliente_http, equipe, servidor_smtp, monkeypatch):
    os = await _abrir_os(cliente_http, equipe)
    monkeypatch.setattr(
        app.state,
        "notificador_de_status",
        SmtpNotificadorDeStatus(
            host="127.0.0.1", porta=servidor_smtp.server_address[1], remetente="s@siaes.local"
        ),
    )

    await _cancelar(cliente_http, equipe, os)

    [bruta] = servidor_smtp.mensagens
    mensagem = email.message_from_bytes(bruta, policy=default)
    assert mensagem["To"] == EMAIL_DO_CLIENTE
    assert mensagem["From"] == "s@siaes.local"
    assert mensagem["Subject"] == f"SIAES - OS {os['numero']}: Ordem de serviço cancelada"
    assert mensagem.get_content_type() == "text/plain"
    corpo = mensagem.get_content()
    assert f"/cliente/#numero={os['numero']}" in corpo
    assert DOCUMENTO not in corpo
    assert "52998224725" not in corpo
