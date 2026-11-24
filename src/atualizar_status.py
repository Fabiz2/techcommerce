# Disparada pelo evento "PedidoValidado". Atualiza o status da transacao
# para PRONTO_PARA_ENVIO e registra a mudanca no historico do pedido.
import json
import os
from datetime import datetime, timezone

import boto3

tabela = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
NOVO_STATUS = "PRONTO_PARA_ENVIO"


def lambda_handler(event, context):
    pedido_id = event["detail"]["pedidoId"]
    agora = datetime.now(timezone.utc).isoformat()
    tabela.update_item(
        Key={"pedidoId": pedido_id},
        UpdateExpression=(
            "SET #s = :s, atualizadoEm = :a, "
            "historico = list_append(if_not_exists(historico, :vazio), :h)"
        ),
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={
            ":s": NOVO_STATUS,
            ":a": agora,
            ":h": [{"status": NOVO_STATUS, "em": agora}],
            ":vazio": [],
        },
    )
    resultado = {"pedidoId": pedido_id, "novoStatus": NOVO_STATUS}
    print(json.dumps(resultado))
    return resultado
