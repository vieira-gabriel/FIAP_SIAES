from datetime import datetime

from application.dtos.acompanhamento_publico import AcompanhamentoDaOSDTO
from application.use_cases.localizar_os_do_titular import LocalizarOSDoTitular


class ConsultarOSPublica:
    """O cliente consulta a própria OS pelo número e pelo CPF/CNPJ do titular, sem login (RF-25)."""

    def __init__(self, localizar: LocalizarOSDoTitular):
        self._localizar = localizar

    async def executar(
        self, numero: str, documento: str, momento_consulta: datetime
    ) -> AcompanhamentoDaOSDTO:
        os = await self._localizar.executar(numero, documento)
        return AcompanhamentoDaOSDTO.de_entidade(os, os.estimar_entrega(momento_consulta))
