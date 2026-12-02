# Manifestos Kubernetes

Manifestos da API no Kubernetes, organizados com Kustomize (RNF-17, ADR 0012).

```text
k8s/
├── base/                     comum aos ambientes
│   ├── kustomization.yaml
│   ├── namespace.yaml        namespace siaes
│   ├── configmap.yaml        variáveis não sensíveis (siaes-config)
│   ├── secret.example.yaml   só as chaves do Secret siaes-segredos; não é aplicado
│   ├── deployment-api.yaml   2 réplicas, requests e limits, probes em /health, usuário não-root
│   ├── service-api.yaml      ClusterIP na porta 80
│   ├── hpa-api.yaml          CPU 60% e memória 80%, de 2 a 6 réplicas
│   ├── job-migration.yaml    alembic upgrade head, uma vez por deploy
│   └── mailpit.yaml          Deployment e Service do Mailpit
└── overlays/                 local (Docker Desktop) e aws (EKS), nas issues #202 e #211
```

A base não roda sozinha: a imagem `siaes`, o `POSTGRES_HOST`, a `URL_PUBLICA`, o banco e o acesso externo à API vêm dos overlays.

## Conferir a base

```bash
kubectl kustomize k8s/base
```

## Secret

O Secret `siaes-segredos` nunca vai para o git (RNF-06). No cluster local, ele é criado a partir do `.env`, só com as chaves listadas em `base/secret.example.yaml`:

```bash
grep -E '^(POSTGRES_USER|POSTGRES_PASSWORD|JWT_SECRET_KEY|ADMIN_PASSWORD|WEBHOOK_API_KEY|SMTP_USUARIO|SMTP_SENHA|DEMO_ATENDENTE_PASSWORD|DEMO_MECANICO_PASSWORD)=' .env > segredos.env
kubectl create namespace siaes --dry-run=client -o yaml | kubectl apply -f -
kubectl -n siaes create secret generic siaes-segredos --from-env-file=segredos.env
rm segredos.env
```

Os comandos funcionam no Git Bash, no WSL, no Linux e no macOS. O `segredos.env` é apagado logo em seguida, porque guarda as senhas em texto puro.

Na AWS, o CD cria o mesmo Secret a partir dos GitHub Secrets do environment `aws` (ADR 0011).

## Migration

O Job `migration` executa `alembic upgrade head` e termina. Como um Job não pode ser alterado depois de criado, cada entrega apaga o Job anterior e o aplica de novo, e só depois atualiza a API. O Job concluído é removido uma hora depois (`ttlSecondsAfterFinished`).

## Mailpit

O Mailpit recebe os e-mails enviados ao cliente sem entregá-los a ninguém. Ele não tem Service externo, porque as mensagens trazem dados do cliente. Para ver a interface:

```bash
kubectl -n siaes port-forward service/mailpit 8025:8025
```

Depois, abra http://localhost:8025.
