# Evidência da Escala Horizontal da API (RNF-17)

O HPA da API (`k8s/base/hpa-api.yaml`: CPU 60% e memória 80%, de 2 a 6 réplicas) deve aumentar o número de réplicas sob carga e reduzi-lo depois dela (issue #203). O teste roda no cluster local do Docker Desktop, antes da AWS, com o cenário do Locust de [tests/desempenho/locustfile.py](../../tests/desempenho/locustfile.py). O roteiro está no [k8s/README.md](../../k8s/README.md#testar-a-escala-do-hpa).

## Ambiente

| Item | Valor |
| :--- | :--- |
| Cluster | Docker Desktop 4.42.1, Kubernetes v1.32.2 no modo Kubeadm, um nó |
| Manifestos | `kubectl apply -k k8s/overlays/local`, commit `ec1cbdc` |
| Pods da API | Requests de 250m de CPU e 256Mi; limits de 500m e 512Mi; um Uvicorn por pod |
| Métricas | metrics-server v0.7.2 |
| Data | 02/12/2026 |

## Carga

O cenário é o mesmo da medição do RNF-10, com mais usuários, para passar dos 60% de CPU (150m por pod):

| Parâmetro | Valor |
| :--- | :--- |
| Usuários simultâneos | 50, entrando a 10 por segundo |
| Duração | 5 minutos |
| Alvo | `http://localhost:8080` (Service `LoadBalancer` do overlay local) |

## Resultado

Registro do HPA a cada 15 segundos (`cpu` e `mem` são o uso médio em relação ao request; `atuais` e `desejadas` são as réplicas do HPA; `pods` são os pods da API em `Running`):

| Hora | CPU | Memória | Atuais | Desejadas | Pods | Fase |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| 23:27:53 | 0% | 26% | 2 | 2 | 2 | antes da carga |
| 23:28:08 | 119% | 28% | 2 | 4 | 2 | carga começou |
| 23:28:24 | 119% | 28% | 2 | 4 | 4 | |
| 23:29:10 | 93% | 28% | 4 | 6 | 6 | |
| 23:30:12 | 67% | 28% | 6 | 6 | 6 | no máximo do HPA |
| 23:32:46 | 67% | 30% | 6 | 6 | 6 | carga terminou (23:32:54) |
| 23:34:17 | 0% | 30% | 6 | 6 | 6 | janela de estabilização |
| 23:37:21 | 0% | 30% | 6 | 3 | 3 | primeira redução |
| 23:42:12 | 0% | 35% | 3 | 2 | 2 | segunda redução |
| 23:43:14 | 0% | 32% | 2 | 2 | 2 | de volta ao mínimo |

Eventos do HPA (`kubectl -n siaes describe hpa api`):

```text
Normal  SuccessfulRescale  New size: 4; reason: cpu resource utilization (percentage of request) above target
Normal  SuccessfulRescale  New size: 6; reason: cpu resource utilization (percentage of request) above target
Normal  SuccessfulRescale  New size: 3; reason: All metrics below target
Normal  SuccessfulRescale  New size: 2; reason: All metrics below target
```

- **Subida:** de 2 para 4 réplicas em 15 segundos e para 6, o máximo, em pouco mais de 1 minuto. Com 6 réplicas, a CPU média ficou em 67%, ainda acima da meta: a carga pedia mais réplicas do que o máximo permite.
- **Descida:** começou cerca de 5 minutos depois do fim da carga, a janela de estabilização padrão do HPA, e voltou a 2 réplicas em cerca de 10 minutos. A redução parou em 3 réplicas no primeiro passo por causa da memória: 6 pods a 30% pedem `ceil(6 × 30 / 80) = 3` réplicas. Cinco minutos depois, 3 pods a 35% pedem 2.

Os critérios de aceite da issue #203 foram cumpridos: a subida de 2 para mais réplicas durante a carga e a descida depois dela.

### Tempos de resposta durante o teste

| Métrica | Valor |
| :--- | ---: |
| Requisições | 7.990 (26,8 por segundo) |
| Erros | 0 |
| Mediana | 510 ms |
| p95 | 2.500 ms |

O Locust saiu com código 1, porque o p95 passou dos 500 ms do RNF-10. Esse teste não mede o RNF-10: a carga foi escolhida para saturar a CPU e disparar o HPA, e com 6 réplicas a CPU continuou acima da meta. As rotas mais lentas foram a listagem de OS (p95 de 2.700 ms) e a listagem filtrada (2.800 ms). A listagem não tem paginação, e cada abertura de OS do cenário aumenta a lista que as próximas listagens devolvem. O login (p95 de 8.100 ms) concentra os 50 cálculos de bcrypt na entrada dos usuários. O relatório completo está em [desempenho/relatorio-locust-hpa.html](desempenho/relatorio-locust-hpa.html).

## Limitações

- O cluster tem um nó só, o próprio computador, então as réplicas novas dividem a mesma CPU física. O teste mostra que o HPA reage à métrica, e não que mais réplicas aumentam a capacidade; isso só se mede no EKS, com mais nós.
- O limite de 6 réplicas foi atingido. Com essa carga, a CPU média ficou acima da meta mesmo no máximo do HPA.
