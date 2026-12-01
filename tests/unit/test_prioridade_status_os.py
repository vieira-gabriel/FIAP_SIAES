from domain.value_objects.prioridade_status_os import STATUS_ENCERRADOS, PrioridadeStatusOS
from domain.value_objects.status_os import StatusOS


def test_ordem_de_prioridade_dos_status_ativos():
    assert PrioridadeStatusOS.ORDEM == (
        StatusOS.EM_EXECUCAO,
        StatusOS.AGUARDANDO_EXECUCAO,
        StatusOS.AGUARDANDO_PECA,
        StatusOS.AGUARDANDO_APROVACAO,
        StatusOS.EM_DIAGNOSTICO,
        StatusOS.RECEBIDA,
    )
    pesos = [PrioridadeStatusOS.peso(s) for s in PrioridadeStatusOS.ORDEM]
    assert pesos == [0, 1, 2, 3, 4, 5]


def test_status_encerrados_tem_peso_posterior_aos_ativos():
    assert STATUS_ENCERRADOS == frozenset(
        {StatusOS.FINALIZADA, StatusOS.ENTREGUE, StatusOS.CANCELADA}
    )
    for encerrado in STATUS_ENCERRADOS:
        assert PrioridadeStatusOS.peso(encerrado) == len(PrioridadeStatusOS.ORDEM)
