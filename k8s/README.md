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
└── overlays/
    ├── local/                Kubernetes do Docker Desktop (issue #202)
    │   ├── kustomization.yaml   imagem siaes:local, API em localhost:8080, metrics-server v0.7.2
    │   └── postgres.yaml        PostgreSQL 16 em StatefulSet, com os dados num PVC de 1 Gi
    └── aws/                  EKS, na issue #211
```

A base não roda sozinha: a imagem, o banco e o acesso externo à API vêm dos overlays. A base já aponta o `POSTGRES_HOST` para o Service `postgres` do overlay local; o overlay aws troca o endereço pelo do RDS.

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

## Cluster local (Docker Desktop)

### Pré-requisitos

- Docker Desktop com o Kubernetes ligado (Settings → Kubernetes → Enable Kubernetes) no modo **Kubeadm**. No modo kind, o cluster não enxerga as imagens construídas com `docker build`, e os pods da API ficam em `ErrImageNeverPull`.
- `kubectl` no contexto `docker-desktop` (`kubectl config use-context docker-desktop`).
- O `.env` preenchido, como no Docker Compose.
- A porta 8080 livre. A porta 80 do Windows costuma estar ocupada pelo próprio sistema, por isso a API fica em `localhost:8080`.

### Subir

Na raiz do projeto:

```bash
docker build -t siaes:local .
```

Crie o Secret com os comandos da seção [Secret](#secret) e depois aplique o overlay:

```bash
kubectl apply -k k8s/overlays/local
kubectl -n siaes wait --for=condition=complete job/migration --timeout=300s
kubectl -n siaes rollout status deployment/api --timeout=300s
```

Na primeira subida, o Postgres ainda está criando o banco quando o Job começa. O Job tenta de novo, até 6 vezes, e os pods da API reiniciam algumas vezes até as tabelas existirem; os dois se resolvem sozinhos em cerca de um minuto.

A API responde em http://localhost:8080 (`/health`, `/docs` e a interface web em `/oficina/`).

### Conferir as métricas e o HPA

```bash
kubectl top pods -n siaes
kubectl -n siaes get hpa api
```

Logo depois da subida, ou depois de os pods da API reiniciarem, o HPA pode mostrar `cpu: <unknown>` por alguns minutos, enquanto o metrics-server junta as primeiras medidas dos pods novos; a memória aparece antes.

### Testar a escala do HPA

O teste usa o cenário do Locust de `tests/desempenho/`, com mais usuários que a medição do RNF-10, para a CPU passar da meta de 60% (150m por pod). Com o cluster no ar e o HPA mostrando a CPU (e não `<unknown>`), acompanhe o HPA num terminal:

```bash
kubectl -n siaes get hpa api -w
```

Em outro terminal, na raiz do projeto, dispare a carga. `ADMIN_PASSWORD` é a senha do Gerente padrão, a mesma do Secret:

```bash
export ADMIN_PASSWORD="$(grep -E '^ADMIN_PASSWORD=' .env | cut -d= -f2-)"
uv run locust -f tests/desempenho/locustfile.py --headless --host http://localhost:8080 \
  --users 50 --spawn-rate 10 --run-time 5m \
  --html docs/evidencias/desempenho/relatorio-locust-hpa.html
```

O esperado:

- **Durante a carga:** as réplicas sobem de 2 até 6 em cerca de 1 minuto.
- **Depois da carga:** as réplicas só começam a cair cerca de 5 minutos depois, que é a janela de estabilização padrão do HPA. Voltam a 2 em cerca de 10 minutos.
- **Eventos:** `kubectl -n siaes describe hpa api` lista cada mudança, com o motivo.

O Locust sai com código 1, porque o p95 passa dos 500 ms do RNF-10: a carga satura a CPU de propósito, e esse teste não mede o RNF-10. O resultado registrado está em [docs/evidencias/escala-hpa.md](../docs/evidencias/escala-hpa.md).

### Atualizar depois de mudar o código

A tag `local` não muda, então os pods precisam ser recriados:

```bash
docker build -t siaes:local .
kubectl -n siaes delete job migration --ignore-not-found
kubectl apply -k k8s/overlays/local
kubectl -n siaes wait --for=condition=complete job/migration --timeout=300s
kubectl -n siaes rollout restart deployment/api
```

### Remover

```bash
kubectl delete -k k8s/overlays/local
```

O comando apaga o namespace `siaes`, com o Secret e o volume do banco, e o metrics-server do `kube-system`.

## Migration

O Job `migration` executa `alembic upgrade head` e termina. Como um Job não pode ser alterado depois de criado, cada entrega apaga o Job anterior e o aplica de novo, e só depois atualiza a API. O Job concluído é removido uma hora depois (`ttlSecondsAfterFinished`).

## Mailpit

O Mailpit recebe os e-mails enviados ao cliente sem entregá-los a ninguém. Ele não tem Service externo, porque as mensagens trazem dados do cliente. Para ver a interface:

```bash
kubectl -n siaes port-forward service/mailpit 8025:8025
```

Depois, abra http://localhost:8025.
