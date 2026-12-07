# Sistema de Reservas com Monitoramento e Observabilidade

Aplicação web simples de **Sistema de Reservas** desenvolvida em **Python/Django**, containerizada com **Docker** e **Docker Compose**, com monitoramento de aplicação e infraestrutura via **Prometheus**, **Node Exporter** e **Grafana**.

---

## 1. Arquitetura e Serviços

| Serviço | Container | Porta | Função |
| --- | --- | --- | --- |
| **Django App** | `reservas-app` | `8000` | Sistema de reservas, logs e endpoint `/metrics` |
| **PostgreSQL** | `reservas-db` | `5432` (interna) | Banco de dados relacional com volume persistente (`postgres_data`) |
| **Prometheus** | `reservas-prometheus` | `9090` | Coleta de métricas (Django, Node Exporter e Prometheus) e avaliação de alertas |
| **Node Exporter** | `reservas-node-exporter` | `9100` | Métricas de infraestrutura da VM Linux (CPU, memória, disco, uptime) |
| **Grafana** | `reservas-grafana` | `3000` | Visualização de dashboards pré-provisionados |

---

## 2. Como Executar

### Pré-requisitos
- Docker e Docker Compose instalados (localmente ou na VM Linux no Azure).
- Portas liberadas (no NSG do Azure, caso rode em VM): `8000`, `9090`, `3000` (e `9100` opcionalmente).

### Subir todo o ambiente
Na raiz do projeto, execute:

```bash
docker compose up -d --build
```

Verifique se todos os containers estão rodando:

```bash
docker compose ps
```

### Acessos
- **Aplicação (Sistema de Reservas):** `http://localhost:8000` (ou `http://<IP_DA_VM>:8000`)
- **Métricas Prometheus da Aplicação:** `http://localhost:8000/metrics`
- **Healthcheck:** `http://localhost:8000/health/`
- **Prometheus:** `http://localhost:9090` (Targets em `/targets`, Alertas em `/alerts`)
- **Grafana:** `http://localhost:3000` (usuário `admin` / senha `admin`)
  - O datasource **Prometheus** e o dashboard **Sistema de Reservas - Observabilidade** são provisionados automaticamente.

---

## 3. Funcionalidades do Sistema

- Cadastro de recursos reserváveis (salas, laboratórios, equipamentos). Ao iniciar, 3 recursos padrão são criados automaticamente (`Sala 01`, `Laboratório de Redes`, `Projetor Multimídia 01`).
- Criação de reservas com recurso, responsável, data, hora de início e hora de término.
- Validação de horário e **bloqueio de reservas conflitantes** no mesmo recurso, data e faixa de horário.
- Consulta de reservas com filtro por recurso e status (`Ativa`, `Cancelada`, `Finalizada`).
- Cancelamento e finalização de reservas ativas.
- Rotas de observabilidade para simulação:
  - `/simular-erro/` — provoca um erro HTTP 500 intencional.
  - `/simular-lentidao/` — aguarda ~3 segundos antes de responder.

---

## 4. Métricas, Logs e Alertas

### Métricas Customizadas de Negócio
- `reservas_criadas_total` — total de reservas criadas com sucesso.
- `reservas_canceladas_total` — total de reservas canceladas.
- `reservas_concluidas_total` — total de reservas finalizadas.
- `reservas_conflitantes_total` — total de tentativas bloqueadas por conflito de horário.
- `aplicacao_erros_total` — total de erros registrados na aplicação.
- `reservas_ativas_atual` — quantidade atual de reservas ativas.

Além dessas, o `django-prometheus` expõe métricas HTTP técnicas (quantidade de requisições, respostas por status `2xx`/`5xx`, histograma de latência e disponibilidade via `up{job="django-app"}`).

### Logs
Os logs são emitidos no `stdout` do container `reservas-app` (visualizáveis com `docker compose logs -f django-app`) registrando:
- Criação, cancelamento e finalização de reservas (`INFO`);
- Tentativas de reserva conflitante (`WARNING`);
- Início e fim da simulação de lentidão (`WARNING`/`INFO`);
- Erros da aplicação com stack trace (`ERROR`), sem expor senhas, tokens ou credenciais.

### Regras de Alerta (`prometheus/alert.rules.yml`)
Foram configuradas 4 regras de alerta no Prometheus:
1. **`TaxaDeErrosElevada`** (`increase(aplicacao_erros_total[2m]) > 0` por `15s`): escolhido como alerta principal de demonstração porque qualquer erro inesperado na aplicação indica falha funcional imediata que impacta o usuário final e exige investigação nos logs.
2. **`AplicacaoIndisponivel`** (`up{job="django-app"} == 0` por `30s`): detecta queda total do serviço.
3. **`LatenciaElevada`** (latência média > `1.0s` por `15s`): detecta degradação de tempo de resposta.
4. **`UsoDeCPUElevado`** (CPU da VM > `90%` por `2m`): detecta saturação de infraestrutura.

---

## 5. Roteiro dos Testes Obrigatórios (Vídeo de Apresentação)

1. **Funcionamento:** Acesse `http://<IP>:8000`, crie uma reserva válida (ex: `Sala 01`, `João Silva`, `25/11/2026`, `14:00` às `15:00`) e confira na tabela abaixo.
2. **Métrica de negócio:** Acesse `http://<IP>:8000/metrics` ou o Grafana e mostre `reservas_criadas_total` incrementado.
3. **Conflito:** Tente criar outra reserva para a mesma `Sala 01`, mesma data e horário sobreposto (ex: `14:30` às `15:30`). Mostre a mensagem de erro na tela e o incremento de `reservas_conflitantes_total`.
4. **Logs:** Execute `docker compose logs --tail=30 django-app` no terminal para exibir os logs de criação e tentativa conflitante.
5. **Erro:** Clique no botão **Simular Erro (500)** (ou acesse `/simular-erro/`). Mostre:
   - A página de erro HTTP 500 na aplicação;
   - O registro `ERROR` no `docker compose logs django-app`;
   - O incremento de `aplicacao_erros_total` no painel **Erros da Aplicação (Total)** no Grafana.
6. **Latência:** Clique em **Simular Lentidão (3s)** (ou acesse `/simular-lentidao/`). Mostre o tempo de carregamento (~3s) e o pico no painel **Tempo de Resposta da Aplicação (Latência)** no Grafana.
7. **Infraestrutura:** No Grafana, mostre o painel **Infraestrutura da VM: CPU e Memória (%)** alimentado pelo Node Exporter.
8. **Alerta:** Após provocar o erro no passo 5, acesse `http://<IP>:9090/alerts` no Prometheus e demonstre a regra **`TaxaDeErrosElevada`** passando para o estado **PENDING / FIRING**.
