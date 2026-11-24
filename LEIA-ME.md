# TechCommerce: automação com AWS Lambda e Amazon EventBridge

Guia para implantar a solução no **AWS Academy Learner Lab**, ver as funções rodando sozinhas e tirar os prints do relatório. Leva cerca de 30 minutos, contando os 10 minutos de espera para as execuções automáticas acontecerem.

## O que tem nesta pasta

| Arquivo | Para que serve |
| --- | --- |
| `template.yaml` | O único arquivo que você precisa subir. Cria tudo de uma vez no CloudFormation |
| `src/` | O código das 5 funções Lambda (o mesmo que está dentro do template), para mostrar no relatório e no vídeo |
| `eventos-teste/` | Dois pedidos de exemplo (um válido e um inválido) para a demonstração manual |
| `testes/teste_fluxo.py` | Teste local que simula a AWS e roda o fluxo completo |
| `gerar_template.py` | Gera o `template.yaml` a partir da pasta `src/`. Só é preciso usar se você alterar o código |

## O que o template cria

- **1 barramento de eventos** no EventBridge: `techcommerce-pedidos`
- **5 funções Lambda** (Python 3.13, usando a LabRole):
  - `techcommerce-simular-pedidos`: faz o papel da loja e publica pedidos novos a cada 5 minutos
  - `techcommerce-validar-pedido`: valida cada pedido
  - `techcommerce-atualizar-status`: muda o status do pedido validado para pronto para envio
  - `techcommerce-notificar-equipes`: avisa a logística ou o atendimento por e-mail
  - `techcommerce-gerar-relatorio`: gera o relatório de vendas
- **5 regras** no EventBridge:
  - 2 regras de agendamento: o simulador e o relatório
  - 3 regras de evento: PedidoCriado, PedidoValidado e PedidoRejeitado
- **1 tabela** no DynamoDB (`techcommerce-pedidos`), **1 bucket** no S3 para os relatórios e **1 tópico** no SNS para os e-mails

## Passo 1: iniciar o laboratório

1. Entre no AWS Academy, abra o curso, vá em **Modules** e clique em **Learner Lab**.
2. Clique em **Start Lab** e espere a bolinha ao lado de "AWS" ficar **verde**.
3. Clique em **AWS** para abrir o console.
4. No canto superior direito, confira se a região é **N. Virginia (us-east-1)**. O Learner Lab só funciona em us-east-1 e us-west-2.

Mantenha a sessão do laboratório aberta durante toda a demonstração.

## Passo 2: criar a stack no CloudFormation

1. No console, procure **CloudFormation** e clique em **Criar pilha** (Create stack) e depois em **Com novos recursos (padrão)**.
2. Escolha **Fazer upload de um arquivo de modelo**, selecione o `template.yaml` e clique em **Próximo**.
3. Em **Nome da pilha**, coloque `techcommerce`.
4. Preencha os parâmetros:
   - **EmailNotificacao**: seu e-mail (é por ele que você vai receber as notificações)
   - **AgendaSimulador**: deixe `rate(5 minutes)`
   - **EstadoSimulador**: deixe `ENABLED`
   - **AgendaRelatorio**: para a demonstração, troque para `rate(10 minutes)`, assim o relatório aparece logo. O valor normal, de produção, é `cron(0 23 * * ? *)`, que roda todo dia às 20h de Brasília.
5. Clique em **Próximo** duas vezes e depois em **Enviar** (Submit).
6. Espere o status mudar para **CREATE_COMPLETE**, o que leva de 1 a 3 minutos.

> **Print 1:** aba **Recursos** da pilha, mostrando os recursos criados com status CREATE_COMPLETE.

## Passo 3: confirmar o e-mail

Você vai receber o e-mail **"AWS Notification - Subscription Confirmation"**. Clique em **Confirm subscription**. Sem isso, as notificações não chegam. Se não achar o e-mail, olhe na pasta de spam.

## Passo 4: mostrar a arquitetura configurada

1. **EventBridge, em Regras:**
   - Com o barramento **default** selecionado, aparecem as 2 regras de agendamento.
   - Troque o barramento para **techcommerce-pedidos** para ver as 3 regras de evento.

> **Print 2:** lista das regras de agendamento (barramento default).
> **Print 3:** lista das regras do barramento `techcommerce-pedidos`.
> **Print 4:** detalhe de uma regra de evento (por exemplo, a de PedidoValidado), mostrando o **padrão de evento** e os **2 destinos** (atualizar status e notificar equipes).

2. **Lambda, em Funções:** aparecem as 5 funções `techcommerce-*`. Abra a `techcommerce-validar-pedido`: o diagrama no topo mostra o **EventBridge** como gatilho.

> **Print 5:** lista das 5 funções.
> **Print 6:** visão geral da função `techcommerce-validar-pedido`, com o gatilho do EventBridge no diagrama.

## Passo 5: esperar as execuções automáticas

Não faça nada por **10 a 15 minutos**. Nesse tempo, o simulador roda sozinho a cada 5 minutos e dispara toda a cadeia de funções. É essa a evidência de que nada depende de intervenção manual.

## Passo 6: coletar as evidências

1. **CloudWatch, em Grupos de logs:** abra `/aws/lambda/techcommerce-simular-pedidos` e depois o fluxo de log mais recente. Os registros aparecem a cada 5 minutos, com a lista de pedidos gerados.

> **Print 7:** logs do simulador, mostrando os horários das execuções automáticas.
> **Print 8:** logs do `techcommerce-validar-pedido`, mostrando pedidos VALIDADO e REJEITADO com os motivos.

2. **Lambda:** abra uma função e vá na aba **Monitor**. O gráfico **Invocations** mostra as execuções.

> **Print 9:** gráfico de invocações de uma das funções.

3. **DynamoDB, em Tabelas:** abra `techcommerce-pedidos` e clique em **Explorar itens**. Os pedidos aparecem com status **PRONTO_PARA_ENVIO** ou **REJEITADO**. Abra um item para ver o **historico** de status.

> **Print 10:** lista de pedidos com os status.
> **Print 11:** um item aberto, mostrando o histórico (VALIDADO e depois PRONTO_PARA_ENVIO).

4. **E-mail:** você vai receber mensagens de três tipos:
   - **[Logistica]**: pedido pronto para envio
   - **[Atendimento]**: pedido rejeitado
   - **[Gestao]**: relatório de vendas

> **Print 12:** e-mails recebidos (a caixa de entrada mostrando os três tipos).

5. **S3:** abra o bucket que começa com `techcommerce-bucketrelatorios`. Na pasta `relatorios/<data>/` ficam o `.csv` e o `.json` de cada relatório. Abra o `.json` para ver o resumo: total de pedidos, faturamento, ticket médio e mais vendidos.

> **Print 13:** arquivos do relatório no S3.
> **Print 14:** conteúdo do relatório JSON.

## Passo 7 (ótimo para o vídeo): enviar um pedido na hora

Para mostrar um evento disparando tudo em tempo real:

1. No EventBridge, vá em **Barramentos de eventos**, abra **techcommerce-pedidos** e clique em **Enviar eventos** (Send events).
2. Preencha:
   - **Origem do evento:** `techcommerce.loja`
   - **Tipo de detalhe:** `PedidoCriado`
   - **Detalhe do evento:** cole o conteúdo de `eventos-teste/pedido-valido.json`
3. Clique em **Enviar**. Em poucos segundos:
   - o pedido **PED-DEMO0001** aparece no DynamoDB como **PRONTO_PARA_ENVIO**;
   - chega o e-mail da **logística**.
4. Repita com `eventos-teste/pedido-invalido.json`. O pedido **PED-DEMO0002** aparece como **REJEITADO**, com 3 motivos, e chega o e-mail do **atendimento**.

> **Print 15:** tela de envio do evento.
> **Print 16:** o pedido de demonstração no DynamoDB.

## Passo 8: depois da demonstração

Para não gastar os créditos do laboratório à toa:

1. No CloudFormation, selecione a pilha, clique em **Atualizar** e escolha **Usar modelo atual**.
2. Troque **EstadoSimulador** para `DISABLED` e **AgendaRelatorio** de volta para `cron(0 23 * * ? *)`.

Para apagar tudo de vez:

1. **Esvazie o bucket do S3**. O CloudFormation não apaga um bucket que tem arquivos dentro.
2. Depois, **exclua a pilha**.

## Se algo der errado

| Problema | O que fazer |
| --- | --- |
| A pilha ficou em **ROLLBACK** | Abra a aba **Eventos** da pilha e veja a primeira linha em vermelho. Na maioria das vezes, é região errada ou uma pilha anterior com o mesmo nome. Exclua a pilha com falha e crie de novo |
| Erro "already exists" | Já existe um recurso `techcommerce-pedidos` de uma tentativa anterior. Exclua a pilha antiga (esvaziando o bucket antes) e crie de novo |
| Não chega e-mail | Confirme a inscrição (Passo 3) e olhe o spam |
| Nenhum log aparece | Confira se a regra do simulador está **Enabled** no EventBridge e espere mais 5 minutos |
| `AccessDenied` nos logs | A função precisa da **LabRole**, que o template já configura. Reinicie o laboratório (End Lab e depois Start Lab) e tente de novo |

## Rodar o teste local (opcional)

```bash
pip install "moto[dynamodb,s3,sns,events]" boto3
python testes/teste_fluxo.py
```

Esse teste simula a AWS no próprio computador e roda o fluxo completo: 4 execuções do simulador, validação, atualização de status, notificações e relatório. No final, ele confere os resultados.
