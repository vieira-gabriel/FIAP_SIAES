FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.8.22 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.12-slim

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PYTHONUNBUFFERED=1

# A aplicação roda pelo .venv, que não tem pip; o pip da imagem base só acrescentaria
# vulnerabilidades à imagem final (RNF-07).
RUN python -m pip uninstall --yes --root-user-action=ignore pip \
    && useradd --system --uid 10001 --no-create-home siaes

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations

USER siaes

EXPOSE 8000

# A migration roda à parte (serviço `migration` do compose e Job do Kubernetes), para várias
# réplicas da API não a executarem ao mesmo tempo (ADR 0012).
CMD ["uvicorn", "presentation.main:app", "--host", "0.0.0.0", "--port", "8000"]
