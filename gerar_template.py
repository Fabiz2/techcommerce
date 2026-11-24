# Gera template.yaml embutindo o codigo de src/ em cada funcao Lambda.
import pathlib
import textwrap

BASE = pathlib.Path(__file__).parent


def codigo(nome):
    texto = (BASE / "src" / f"{nome}.py").read_text(encoding="utf-8")
    assert len(texto) < 4096, f"{nome} passou do limite de 4096 caracteres do ZipFile"
    return textwrap.indent(texto, " " * 10)


FUNCOES = [
    # recurso, nome da funcao, arquivo, timeout, descricao, variaveis
    ("FuncaoSimularPedidos", "techcommerce-simular-pedidos", "simular_pedidos", 30,
     "Simula a loja: publica eventos PedidoCriado", ["BUS_NAME"]),
    ("FuncaoValidarPedido", "techcommerce-validar-pedido", "validar_pedido", 30,
     "Valida pedidos e publica PedidoValidado ou PedidoRejeitado", ["BUS_NAME", "TABLE_NAME"]),
    ("FuncaoAtualizarStatus", "techcommerce-atualizar-status", "atualizar_status", 30,
     "Atualiza o status da transacao para PRONTO_PARA_ENVIO", ["TABLE_NAME"]),
    ("FuncaoNotificarEquipes", "techcommerce-notificar-equipes", "notificar_equipes", 30,
     "Notifica logistica e atendimento via SNS", ["TOPIC_ARN"]),
    ("FuncaoGerarRelatorio", "techcommerce-gerar-relatorio", "gerar_relatorio", 120,
     "Gera o relatorio de vendas no S3 e envia resumo", ["TABLE_NAME", "BUCKET_NAME", "TOPIC_ARN"]),
]
VALORES = {
    "BUS_NAME": "!Ref BarramentoPedidos",
    "TABLE_NAME": "!Ref TabelaPedidos",
    "BUCKET_NAME": "!Ref BucketRelatorios",
    "TOPIC_ARN": "!Ref TopicoNotificacoes",
}

# regra, descricao, barramento (None = default), agenda ou padrao, estado, alvos
REGRAS = [
    ("RegraSimuladorAgendado", "Agendamento: simula novos pedidos da loja", None,
     ("schedule", "!Ref AgendaSimulador"), "!Ref EstadoSimulador", ["FuncaoSimularPedidos"]),
    ("RegraRelatorioAgendado", "Agendamento: relatorio de vendas", None,
     ("schedule", "!Ref AgendaRelatorio"), "ENABLED", ["FuncaoGerarRelatorio"]),
    ("RegraPedidoCriado", "Evento PedidoCriado dispara a validacao", "BarramentoPedidos",
     ("pattern", "techcommerce.loja", "PedidoCriado"), "ENABLED", ["FuncaoValidarPedido"]),
    ("RegraPedidoValidado", "Evento PedidoValidado dispara status e logistica", "BarramentoPedidos",
     ("pattern", "techcommerce.validacao", "PedidoValidado"), "ENABLED",
     ["FuncaoAtualizarStatus", "FuncaoNotificarEquipes"]),
    ("RegraPedidoRejeitado", "Evento PedidoRejeitado dispara aviso ao atendimento", "BarramentoPedidos",
     ("pattern", "techcommerce.validacao", "PedidoRejeitado"), "ENABLED", ["FuncaoNotificarEquipes"]),
]

partes = ["""AWSTemplateFormatVersion: "2010-09-09"
Description: >-
  TechCommerce - Automacao de processos com AWS Lambda e Amazon EventBridge.
  Feito para o AWS Academy Learner Lab (usa a LabRole existente; regiao us-east-1).

Parameters:
  EmailNotificacao:
    Type: String
    Default: ""
    Description: E-mail que recebera as notificacoes (opcional; confirme a inscricao no e-mail recebido).
  AgendaSimulador:
    Type: String
    Default: rate(5 minutes)
    Description: Frequencia com que o simulador gera novos pedidos.
  EstadoSimulador:
    Type: String
    Default: ENABLED
    AllowedValues: [ENABLED, DISABLED]
    Description: Desative depois da demonstracao para economizar creditos.
  AgendaRelatorio:
    Type: String
    Default: cron(0 23 * * ? *)
    Description: Horario do relatorio em UTC (23h UTC = 20h em Brasilia). Para a demonstracao use rate(10 minutes).

Conditions:
  TemEmail: !Not [!Equals [!Ref EmailNotificacao, ""]]

Resources:
  BarramentoPedidos:
    Type: AWS::Events::EventBus
    Properties:
      Name: techcommerce-pedidos

  TabelaPedidos:
    Type: AWS::DynamoDB::Table
    Properties:
      TableName: techcommerce-pedidos
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - AttributeName: pedidoId
          AttributeType: S
      KeySchema:
        - AttributeName: pedidoId
          KeyType: HASH

  BucketRelatorios:
    Type: AWS::S3::Bucket
    Properties:
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
        IgnorePublicAcls: true
        RestrictPublicBuckets: true

  TopicoNotificacoes:
    Type: AWS::SNS::Topic
    Properties:
      TopicName: techcommerce-notificacoes
      DisplayName: TechCommerce

  InscricaoEmail:
    Type: AWS::SNS::Subscription
    Condition: TemEmail
    Properties:
      TopicArn: !Ref TopicoNotificacoes
      Protocol: email
      Endpoint: !Ref EmailNotificacao
"""]

for recurso, nome, arquivo, timeout, desc, variaveis in FUNCOES:
    env = "\n".join(f"          {v}: {VALORES[v]}" for v in variaveis)
    partes.append(f"""
  {recurso}:
    Type: AWS::Lambda::Function
    Properties:
      FunctionName: {nome}
      Description: "{desc}"
      Runtime: python3.13
      Handler: index.lambda_handler
      Role: !Sub arn:${{AWS::Partition}}:iam::${{AWS::AccountId}}:role/LabRole
      Timeout: {timeout}
      MemorySize: 128
      Environment:
        Variables:
{env}
      Code:
        ZipFile: |
{codigo(arquivo)}""")

for regra, desc, barramento, gatilho, estado, alvos in REGRAS:
    linhas = [f"\n  {regra}:", "    Type: AWS::Events::Rule", "    Properties:",
              f"      Description: \"{desc}\"", f"      State: {estado}"]
    if barramento:
        linhas.append(f"      EventBusName: !Ref {barramento}")
    if gatilho[0] == "schedule":
        linhas.append(f"      ScheduleExpression: {gatilho[1]}")
    else:
        linhas += ["      EventPattern:", f"        source: [{gatilho[1]}]",
                   f"        detail-type: [{gatilho[2]}]"]
    linhas.append("      Targets:")
    for alvo in alvos:
        linhas += [f"        - Id: {alvo}", f"          Arn: !GetAtt {alvo}.Arn",
                   "          RetryPolicy:", "            MaximumRetryAttempts: 3",
                   "            MaximumEventAgeInSeconds: 3600"]
    for alvo in alvos:
        linhas += [f"\n  Permissao{regra}{alvo}:", "    Type: AWS::Lambda::Permission", "    Properties:",
                   "      Action: lambda:InvokeFunction", f"      FunctionName: !Ref {alvo}",
                   "      Principal: events.amazonaws.com", f"      SourceArn: !GetAtt {regra}.Arn"]
    partes.append("\n".join(linhas) + "\n")

partes.append("""
Outputs:
  Barramento:
    Description: Barramento de eventos da aplicacao
    Value: !Ref BarramentoPedidos
  Tabela:
    Description: Tabela DynamoDB com os pedidos
    Value: !Ref TabelaPedidos
  BucketDeRelatorios:
    Description: Bucket S3 onde ficam os relatorios
    Value: !Ref BucketRelatorios
  TopicoSNS:
    Description: Topico SNS das notificacoes
    Value: !Ref TopicoNotificacoes
""")

(BASE / "template.yaml").write_text("".join(partes), encoding="utf-8")
print("template.yaml gerado")
