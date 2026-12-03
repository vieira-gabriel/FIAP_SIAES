import pytest

from application.use_cases.cadastrar_peca import CadastrarPeca
from application.use_cases.detalhar_peca import DetalharPeca
from domain.exceptions import EntidadeNaoEncontrada
from domain.value_objects.valor import Valor


async def test_detalha_a_peca_com_o_estoque(pecas, estoques):
    cadastrada = await CadastrarPeca(pecas, estoques).executar(
        "FLT-001", "Filtro de óleo", Valor("35.90"), 3, quantidade_fisica_inicial=4
    )

    assert await DetalharPeca(pecas, estoques).executar(cadastrada.id) == cadastrada


async def test_peca_excluida_nao_e_encontrada(pecas, estoques):
    peca = await CadastrarPeca(pecas, estoques).executar(
        "FLT-001", "Filtro de óleo", Valor("35.90"), 3
    )
    (await pecas.buscar_por_id(peca.id)).excluir([])

    with pytest.raises(EntidadeNaoEncontrada):
        await DetalharPeca(pecas, estoques).executar(peca.id)
