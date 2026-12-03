# 04 — Vendas, notificações, iniciativas e deploy

Commits `87e115c` a `5bd5da9`. Esta etapa parte de
[03 — Testes, empréstimos e zeladoria](03_testes_emprestimo_zeladoria.md).
Nela, a aplicação foi publicada e ganhou vendas na zeladoria, agendamento de
empréstimos, alertas de atraso por e-mail, empréstimos para iniciativas,
dashboard e QR Code por item.

> Situação dos próximos passos da etapa 03:
> - **Feitos:** 1 (telefone e nome/apelido), 2 (iniciativas), 4 (vendas),
>   6 (notificações) e 8 (identidade visual e QR Code).
> - **Feito com mudanças:** 3 (agendamento), sem o status `AGENDADO`.
> - **Feito em parte:** 5. Há o histórico da zeladoria e o dashboard, mas
>   ainda não o histórico de empréstimos.
> - **Não feito:** 7 (models do estoque no `/admin/`).
>
> As decisões vêm da [reunião 02](../minutes/02.md).

## Arquitetura ao fim da etapa

| App | Mudança |
|---|---|
| `estoque/` | Model `Venda`, página pública do item e QR Code (`qr.py`, com a biblioteca `segno`). `Emprestimo` ganhou data de retirada e os campos da iniciativa, e `Morador` ganhou telefone. |
| `notificacao/` | `LogNotificacao`, `NotificacaoService` e o comando `notificar_atrasos`, que envia os alertas por e-mail. |
| `dashboard/` | App novo. Rankings calculados em `services.py` e exibidos em gráficos (Chart.js servido pelo próprio site). |
| `core/` | `proximo_dia_util` e `somar_dias_uteis`. Feriados não são considerados. |
| `tests_llm/` | Teste cego por LLM, fora da suíte normal. |
| `.github/workflows/` | CI a cada push e cron diário das notificações. |

## Linha do tempo

### 1. Testes (`87e115c` → `feeeb8b`, `1c449f3`, `39f6e24`)

- Os testes do estoque foram divididos em módulos (`tests_estoque.py`,
  `tests_emprestimo.py`, `tests_zeladoria.py`...). Os helpers compartilhados
  ficam em `estoque/helpers_tests.py`.
- **Testes de integração** (`tests_integracao.py` em `estoque` e
  `autenticacao`): cada classe é um cenário feito pelo site.
- **Testes de sistema** (`core/tests_sistema.py`): os cenários atravessam
  autenticação, estoque e notificação.
- Os testes com vários asserts foram divididos. Vale a convenção de **um
  assert por teste**.

### 2. Teste cego por LLM (`4f4a588` → `0ebcf44`)

- Um modelo de linguagem usa o site pelo navegador (Playwright) como um
  cliente, sem conhecer o código, e relata o que encontra.
- Os achados vão para um relatório e não reprovam o teste, porque a saída do
  modelo não é determinística. Um bug confirmado vira um teste determinístico
  com `@expectedFailure`.
- Só roda com `RUN_LLM_TEST=1` e usa apenas dados fictícios, porque o
  provedor pode registrar os prompts. A configuração está no README.

### 3. Zeladoria: histórico e vendas (`f514de5` → `057292a`)

- Cada item ganhou uma página de histórico, que é a view para
  `ZeladoriaService.historico`.
- **Vendas:**
  - Ficam registradas em `Venda`: comprador, AP/vaga, quantidade e notas.
  - A venda guarda o preço do momento, porque o preço do item pode mudar
    depois.
  - A venda reduz a `quant_total` do item e registra o evento `VENDA` no
    histórico.
- Só itens com preço podem ser vendidos. A página de venda de um item sem
  preço retorna 404.
- O histórico de vendas lista todas as vendas, inclusive as de itens
  removidos.

### 4. Dados do morador (`00104f5` → `ed07902`)

- `Morador.ap` passou a se chamar `ap_vaga`. O rótulo "Nome" passou a ser
  "Nome/Apelido" (ex.: Matheus/General).
- **Telefone com DDD:** o formulário aceita a máscara e descarta o zero antes
  do DDD, e o model guarda só os dígitos. O telefone aparece na lista de
  empréstimos.

### 5. Prazos e agendamento (`bbe5162` → `55cba9b`)

- O prazo de devolução vai até **5 dias úteis a partir da retirada**.
- **Agendamento:**
  - `start_date` permite agendar a retirada para até 5 dias úteis à frente,
    o que contorna a falta de expediente no fim de semana (reunião 01).
  - **Não há status novo.** "Agendado" é calculado: um empréstimo `ATIVO`
    cuja retirada ainda não chegou.
  - O empréstimo agendado já reserva a quantidade.
- A devolução só pode ser sinalizada depois da data de retirada.

### 6. Notificações por e-mail (`70893ae` → `823862a`, `0644cc6` → `d6323dc`, `7613234`)

- **Registro dos alertas:** os alertas enviados ficam em `LogNotificacao`, no
  app `notificacao`, e não como evento do `LogEmprestimo`. Cada app guarda os
  registros da própria feature.
- **Regras de envio:**
  - Cada empréstimo atrasado recebe **no máximo um alerta por dia**.
  - Empréstimos de iniciativas não recebem alerta.
- **Infraestrutura:**
  - O envio é por SMTP, com a senha de app da conta do domínio do CASD.
  - O comando roda num cron diário do GitHub Actions. O plano gratuito do
    Render bloqueia SMTP, e o cron dele é pago.
- **Saída do comando:**
  - Identifica os empréstimos pelo id, sem e-mail, porque os logs do
    repositório público são públicos.
  - O comando termina com erro se algum envio falhar, para o workflow
    aparecer como falho.

### 7. Iniciativas (`f5f9c25` → `96965ca`, `295ba17`, `1b55b69`)

- **Modelagem:** a iniciativa e o representante são campos do `Emprestimo`,
  com `id_morador` opcional, em vez de um model `Iniciativa`.
- **Formulário:**
  - O "atalho" é um modo do formulário de empréstimo, ativado por um campo
    oculto, com botões para as iniciativas conhecidas.
  - No modo iniciativa, os dados de morador são descartados. No modo
    morador, os da iniciativa são descartados.
- **Devolução:** a iniciativa não tem e-mail e por isso não sinaliza a
  devolução. Quem devolve é o admin, confirmando direto.

### 8. Página do item e QR Code (`c1a415e` → `1e5d431`)

- Cada item do CASD tem uma página pública com os botões Emprestar e
  Devolver.
- O QR Code de cada item aponta para essa página. Ele usa correção de erros
  de nível Q, para tolerar um adesivo sujo ou riscado.
- A página do QR Code e a imagem PNG exigem login. O admin baixa o PNG para
  imprimir.

### 9. Dashboard (`2ec042e`, `1f7153f`, `0fb461e`; correções `e08b676` → `ec0ec7c`)

- O dashboard mostra três rankings (top 10): os itens da zeladoria mais
  vendidos, os itens do CASD que mais atrasam e as iniciativas que mais
  atrasam.
- **Regra de atraso do dashboard:**
  - Conta o empréstimo `ATIVO` vencido e a devolução sinalizada ou confirmada
    depois do prazo. A comparação usa a data local.
  - Uma devolução sinalizada no prazo não vira atraso, mesmo que o admin
    confirme depois.

### 10. Identidade visual (`973558c` → `6a56fcb`)

- **Visual:** o site segue a identidade do CASD em todas as páginas.
- **Lista de itens:** é paginada.
- **Celular:** o layout se adapta à tela, porque o acesso pelo celular foi um
  pedido da reunião 01.

### 11. Deploy e CI (`293da5c` → `c8a4f3b`)

- **Hospedagem, a custo zero:**
  - O site roda no Render, com gunicorn e arquivos estáticos pelo WhiteNoise.
  - O banco é o PostgreSQL do Supabase, acessado pelo *session pooler*,
    porque o Render não tem IPv6.
- **Configuração:** `DEBUG`, os hosts e as credenciais vêm do ambiente, e o
  HTTPS é tratado atrás do proxy do Render.
- **CI:**
  - Roda a cada push. A `main` só aceita commits com a CI aprovada
    (ruleset).
  - Um push na `main` dispara o deploy pelo deploy hook.
- **Monitoramento:** o UptimeRobot acessa o site a cada 5 minutos, o que
  mantém o site e o banco ativos.
- Os detalhes de configuração estão no [README](../../README.md).

### 12. Cobertura final (`4f8d7f8` → `5bd5da9`)

- As correções do dashboard (item 9) entraram junto com os testes dele.
- Os empréstimos para iniciativas ganharam testes de formulário, service,
  views e integração.

## Regras de negócio ao fim da etapa

As regras das etapas anteriores continuam valendo, exceto onde houve mudança
abaixo.

### Acesso às páginas
- Views públicas:
  - `item_list`;
  - `item_detail`;
  - `emprestimo_create`;
  - `devolucao_sinalizar`;
  - `fazer_login`;
  - `logout`.
- Todo o resto exige login, inclusive as páginas do QR Code e o dashboard.

### Empréstimos
- **Solicitante:** o morador é identificado pelo e-mail; a iniciativa, pelo
  nome e pelo representante.
- **Retirada:** de hoje até 5 dias úteis à frente.
- **Devolução:** até 5 dias úteis depois da retirada. Nenhuma das duas datas
  pode cair no fim de semana.
- **Sinalização:** vale só para empréstimos de morador cuja retirada já
  chegou.
- **Atraso:** um empréstimo `ATIVO` com o prazo vencido. O dashboard também
  conta as devoluções feitas depois do prazo (item 9).

### Zeladoria
- Só itens com preço podem ser vendidos.
- A venda guarda o preço do momento e baixa o estoque.

### Notificações
- Por volta das 8h, cada empréstimo atrasado de morador recebe um e-mail.
- Nenhum empréstimo recebe mais de um alerta por dia.

## Próximos passos (a partir desta etapa)

1. **Backup do banco:** o plano gratuito do Supabase não faz backup
   automático. É preciso decidir com o CASD onde guardar o dump e com que
   frequência. O repositório não serve, porque é público.
2. **Histórico de empréstimos** (reunião 02): os empréstimos `DEVOLVIDO` não
   aparecem em nenhuma tela.
3. **Devolução por iniciativa:** permitir que a iniciativa sinalize a
   devolução pelo nome.
4. **Sinalização de devolução mais clara:** a partir do e-mail do morador ou
   do nome da iniciativa, listar os empréstimos ativos, com um botão de
   sinalizar para cada item.
5. **Nomes de iniciativa no banco:** restringir os nomes das iniciativas no banco de dados, não só pelo *front*, 
permitindo que admins possam adicionar ou remover iniciativas pelo painel.
5. **Correção de dados pelo painel:** registrar os models do estoque no
   `/admin/`, com os logs só para leitura.
6. **Revisão dos testes**:
   - inconsistências de convenções e helpers duplicados;
   - testes das views do CRUD de itens do CASD;
   - integração da venda na zeladoria;
   - sistema: alerta por e-mail de ponta a ponta e dashboard alimentado pelo
     site.
7. **Limpeza:** remover código morto, um arquivo vazio e um import sem uso.

**Trabalho futuro:**
- registro de erros (logging) em produção;
- aviso e retenção de dados pessoais (LGPD);
- a métrica "iniciativa que mais utiliza" no dashboard;
- maior escopo dos testes por LLM.
