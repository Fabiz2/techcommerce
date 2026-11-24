# Teste local do fluxo completo com AWS simulada (moto).
# Encadeia os eventos como as regras do EventBridge fariam na nuvem.
import importlib
import json
import os
import random
import sys

import boto3
from moto import mock_aws

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.update({
    "AWS_DEFAULT_REGION": "us-east-1", "AWS_ACCESS_KEY_ID": "teste", "AWS_SECRET_ACCESS_KEY": "teste",
    "BUS_NAME": "techcommerce-pedidos", "TABLE_NAME": "techcommerce-pedidos", "BUCKET_NAME": "techcommerce-relatorios-teste",
})


@mock_aws
def main():
    random.seed(7)
    boto3.client("events").create_event_bus(Name=os.environ["BUS_NAME"])
    boto3.client("dynamodb").create_table(
        TableName=os.environ["TABLE_NAME"], BillingMode="PAY_PER_REQUEST",
        KeySchema=[{"AttributeName": "pedidoId", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "pedidoId", "AttributeType": "S"}])
    boto3.client("s3").create_bucket(Bucket=os.environ["BUCKET_NAME"])
    os.environ["TOPIC_ARN"] = boto3.client("sns").create_topic(Name="techcommerce-notificacoes")["TopicArn"]

    mods = {m: importlib.import_module(m) for m in
            ["simular_pedidos", "validar_pedido", "atualizar_status", "notificar_equipes", "gerar_relatorio"]}

    # Captura os eventos publicados e os entrega as funcoes, como as regras fariam
    fila, publicados, sns_msgs = [], [], []
    for m in mods.values():
        if hasattr(m, "eventbridge"):
            real = m.eventbridge.put_events
            def capturar(Entries, _real=real):
                for e in Entries:
                    fila.append({"detail-type": e["DetailType"], "source": e["Source"], "detail": json.loads(e["Detail"])})
                    publicados.append(e["DetailType"])
                return _real(Entries=Entries)
            m.eventbridge.put_events = capturar
        if hasattr(m, "sns"):
            real_pub = m.sns.publish
            def pub(_real=real_pub, **kw):
                sns_msgs.append(kw); return _real(**kw)
            m.sns.publish = pub

    regras = {
        "PedidoCriado": [mods["validar_pedido"]],
        "PedidoValidado": [mods["atualizar_status"], mods["notificar_equipes"]],
        "PedidoRejeitado": [mods["notificar_equipes"]],
    }
    # 4 execucoes agendadas do simulador (equivale a 20 minutos com rate(5 minutes))
    for _ in range(4):
        mods["simular_pedidos"].lambda_handler({"source": "aws.events", "detail-type": "Scheduled Event"}, None)
        while fila:
            ev = fila.pop(0)
            for f in regras.get(ev["detail-type"], []):
                f.lambda_handler(ev, None)

    # Pedido invalido fixo, para garantir o caminho de rejeicao
    ruim = {"pedidoId": "PED-TESTE01", "cliente": "x@exemplo.com", "itens": [{"produto": "Mouse Gamer", "quantidade": 2, "precoUnitario": 159.9}],
            "valorTotal": 100.0, "cep": "123", "pagamento": "RECUSADO", "criadoEm": "2099-01-01T00:00:00+00:00"}
    mods["validar_pedido"].lambda_handler({"detail-type": "PedidoCriado", "detail": ruim}, None)
    while fila:
        ev = fila.pop(0)
        for f in regras.get(ev["detail-type"], []):
            f.lambda_handler(ev, None)

    resumo = mods["gerar_relatorio"].lambda_handler({"source": "aws.events", "detail-type": "Scheduled Event"}, None)

    itens = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"]).scan()["Items"]
    status = {}
    for i in itens:
        status[i["status"]] = status.get(i["status"], 0) + 1
    arquivos = [o["Key"] for o in boto3.client("s3").list_objects_v2(Bucket=os.environ["BUCKET_NAME"]).get("Contents", [])]
    rej = [i for i in itens if i["pedidoId"] == "PED-TESTE01"][0]

    print("\n=== RESULTADO ===")
    print("Pedidos no DynamoDB:", len(itens), status)
    print("Eventos publicados:", {k: publicados.count(k) for k in set(publicados)})
    print("Notificacoes SNS:", [m["MessageAttributes"]["equipe"]["StringValue"] for m in sns_msgs])
    print("Arquivos no S3:", arquivos)
    print("Erros do pedido invalido:", rej["erros"])
    assert "VALIDADO" not in status, "todo pedido validado deveria virar PRONTO_PARA_ENVIO"
    assert rej["status"] == "REJEITADO" and len(rej["erros"]) == 3
    assert resumo["totalPedidos"] == len(itens) and len(arquivos) == 2
    assert all(m["Subject"].isascii() and len(m["Subject"]) < 100 for m in sns_msgs)
    print("TODOS OS TESTES PASSARAM")


main()
