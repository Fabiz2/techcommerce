# Simula a loja da TechCommerce: a cada execucao agendada, gera de 1 a 3
# pedidos e publica o evento "PedidoCriado" no barramento do EventBridge.
import json
import os
import random
import uuid
from datetime import datetime, timezone

import boto3

eventbridge = boto3.client("events")

PRODUTOS = [
    ("Fone Bluetooth", 199.90),
    ("Teclado Mecanico", 349.00),
    ("Mouse Gamer", 159.90),
    ("Monitor 24 pol", 899.00),
    ("Webcam HD", 229.90),
    ("Cadeira Gamer", 1199.00),
]
CEPS = ["01310-100", "04571-010", "05724-005", "20040-020", "1234"]  # o ultimo e invalido


def novo_pedido():
    escolhidos = random.sample(PRODUTOS, random.randint(1, 3))
    itens = [
        {"produto": nome, "quantidade": random.randint(1, 3), "precoUnitario": preco}
        for nome, preco in escolhidos
    ]
    total = round(sum(i["quantidade"] * i["precoUnitario"] for i in itens), 2)
    return {
        "pedidoId": "PED-" + uuid.uuid4().hex[:8].upper(),
        "cliente": f"cliente{random.randint(1, 500)}@exemplo.com",
        "itens": itens,
        "valorTotal": total,
        "cep": random.choice(CEPS),
        "pagamento": random.choices(["APROVADO", "RECUSADO"], weights=[9, 1])[0],
        "criadoEm": datetime.now(timezone.utc).isoformat(),
    }


def lambda_handler(event, context):
    pedidos = [novo_pedido() for _ in range(random.randint(1, 3))]
    resposta = eventbridge.put_events(Entries=[
        {
            "Source": "techcommerce.loja",
            "DetailType": "PedidoCriado",
            "Detail": json.dumps(p),
            "EventBusName": os.environ["BUS_NAME"],
        }
        for p in pedidos
    ])
    resumo = {
        "pedidosGerados": [p["pedidoId"] for p in pedidos],
        "falhas": resposta["FailedEntryCount"],
    }
    print(json.dumps(resumo))
    return resumo
