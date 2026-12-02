from application.dtos.cliente import ClienteDTO
from presentation.schemas.cliente import ClienteResponse


def apresentar_cliente(cliente: ClienteDTO) -> ClienteResponse:
    return ClienteResponse(
        id=cliente.id,
        nome=cliente.nome,
        documento=cliente.documento,
        tipo_documento=cliente.tipo_documento,
        email=cliente.email,
        telefone=cliente.telefone,
    )


def apresentar_clientes(clientes: list[ClienteDTO]) -> list[ClienteResponse]:
    return [apresentar_cliente(cliente) for cliente in clientes]
