# Disparada por "PedidoValidado" (avisa a logistica) e "PedidoRejeitado"
# (avisa o atendimento). Envia a notificacao pelo Amazon SNS.
import json
import os

import boto3

sns = boto3.client("sns")


def lambda_handler(event, context):
    pedido = event["detail"]
    pid = pedido["pedidoId"]
    if event["detail-type"] == "PedidoValidado":
        equipe = "LOGISTICA"
        assunto = f"[Logistica] Pedido {pid} pronto para envio"
        itens = "\n".join(
            f"- {i['quantidade']}x {i['produto']}" for i in pedido.get("itens", [])
        )
        mensagem = (
            f"Pedido {pid} validado e pronto para separacao.\n"
            f"Itens:\n{itens}\n"
            f"Valor: R$ {pedido['valorTotal']:.2f}\nCEP de entrega: {pedido['cep']}"
        )
    else:
        equipe = "ATENDIMENTO"
        assunto = f"[Atendimento] Pedido {pid} rejeitado"
        motivos = "\n".join(f"- {e}" for e in pedido.get("erros", []))
        mensagem = (
            f"O pedido {pid} do cliente {pedido.get('cliente')} foi rejeitado.\n"
            f"Motivos:\n{motivos}\nEntre em contato com o cliente."
        )

    sns.publish(
        TopicArn=os.environ["TOPIC_ARN"],
        Subject=assunto[:99],  # o SNS exige assunto ASCII com menos de 100 caracteres
        Message=mensagem,
        MessageAttributes={"equipe": {"DataType": "String", "StringValue": equipe}},
    )
    resultado = {"pedidoId": pid, "equipeNotificada": equipe}
    print(json.dumps(resultado))
    return resultado
