# Disparada pelo evento "PedidoCriado". Valida o pedido, grava no DynamoDB
# e publica "PedidoValidado" ou "PedidoRejeitado" no barramento.
import json
import os
import re
from datetime import datetime, timezone
from decimal import Decimal

import boto3

eventbridge = boto3.client("events")
tabela = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def validar(pedido):
    erros = []
    itens = pedido.get("itens") or []
    if not itens:
        erros.append("Pedido sem itens")
    soma = round(sum(i["quantidade"] * i["precoUnitario"] for i in itens), 2)
    total = pedido.get("valorTotal", 0)
    if total <= 0:
        erros.append("Valor total invalido")
    elif abs(soma - total) > 0.01:
        erros.append("Valor total diferente da soma dos itens")
    if not re.fullmatch(r"\d{5}-?\d{3}", pedido.get("cep", "")):
        erros.append("CEP invalido")
    if pedido.get("pagamento") != "APROVADO":
        erros.append("Pagamento nao aprovado")
    return erros


def lambda_handler(event, context):
    pedido = event["detail"]
    agora = datetime.now(timezone.utc).isoformat()
    pedido.setdefault("criadoEm", agora)  # pedidos enviados manualmente podem vir sem data
    erros = validar(pedido)
    status = "VALIDADO" if not erros else "REJEITADO"

    item = json.loads(json.dumps(pedido), parse_float=Decimal)
    item.update({
        "status": status,
        "erros": erros,
        "historico": [{"status": status, "em": agora}],
    })
    tabela.put_item(Item=item)

    eventbridge.put_events(Entries=[{
        "Source": "techcommerce.validacao",
        "DetailType": "PedidoValidado" if status == "VALIDADO" else "PedidoRejeitado",
        "Detail": json.dumps({**pedido, "status": status, "erros": erros}),
        "EventBusName": os.environ["BUS_NAME"],
    }])

    resultado = {"pedidoId": pedido["pedidoId"], "status": status, "erros": erros}
    print(json.dumps(resultado))
    return resultado
