import pytest

from application.dtos.peca import PecaDTO
from application.use_cases.cadastrar_peca import CadastrarPeca
from domain.exceptions import CodigoDePecaJaCadastrado, PecaInvalida, QuantidadeInvalida
from domain.value_objects.valor import Valor


def _cadastrar(pecas, estoques, codigo="FLT-001", **extras):
    return CadastrarPeca(pecas, estoques).executar(
        codigo, "Filtro de óleo", Valor("35.90"), 3, **extras
    )


async def test_cadastra_a_peca_com_estoque_zerado(pecas, estoques):
    dto = await _cadastrar(pecas, estoques)

    salva = await pecas.buscar_por_id(dto.id)
    estoque = await estoques.buscar_por_peca(dto.id)
    assert PecaDTO.de_entidades(salva, estoque) == dto
    assert (dto.quantidade_fisica, dto.quantidade_reservada) == (0, 0)


async def test_cadastra_com_quantidade_inicial_sem_emitir_evento(pecas, estoques):
    dto = await _cadastrar(pecas, estoques, quantidade_fisica_inicial=12)

    estoque = await estoques.buscar_por_peca(dto.id)
    assert dto.saldo_disponivel == 12
    assert estoque.collect_domain_events() == []


async def test_recusa_codigo_ja_usado_por_outra_peca(pecas, estoques):
    await _cadastrar(pecas, estoques)

    with pytest.raises(CodigoDePecaJaCadastrado):
        await _cadastrar(pecas, estoques)

    assert len(pecas.dados) == len(estoques.dados) == 1


@pytest.mark.parametrize(
    ("dados", "erro"),
    [
        ({"quantidade_fisica_inicial": -1}, QuantidadeInvalida),
        ({"codigo": " "}, PecaInvalida),
    ],
)
async def test_dados_invalidos_nao_gravam_nada(pecas, estoques, dados, erro):
    with pytest.raises(erro):
        await _cadastrar(pecas, estoques, **dados)

    assert pecas.dados == estoques.dados == {}


async def test_codigo_em_minusculas_conflita_com_o_mesmo_em_maiusculas(pecas, estoques):
    await _cadastrar(pecas, estoques, "FLT-001")

    with pytest.raises(CodigoDePecaJaCadastrado):
        await _cadastrar(pecas, estoques, "flt-001")
