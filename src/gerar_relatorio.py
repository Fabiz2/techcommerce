# Disparada por agendamento do EventBridge. Gera o relatorio de vendas das
# ultimas 24 horas, salva CSV e JSON no S3 e envia um resumo pelo SNS.
import csv
import io
import json
import os
from collections import Counter
from datetime import datetime, timedelta, timezone

import boto3

tabela = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
s3 = boto3.client("s3")
sns = boto3.client("sns")
BRASILIA = timezone(timedelta(hours=-3))
APROVADOS = {"VALIDADO", "PRONTO_PARA_ENVIO"}


def ler_pedidos(desde):
    pedidos, args = [], {}
    while True:
        pagina = tabela.scan(**args)
        pedidos += [p for p in pagina["Items"] if p.get("criadoEm", "") >= desde]
        if "LastEvaluatedKey" not in pagina:
            return pedidos
        args["ExclusiveStartKey"] = pagina["LastEvaluatedKey"]


def lambda_handler(event, context):
    agora = datetime.now(timezone.utc)
    pedidos = ler_pedidos((agora - timedelta(hours=24)).isoformat())
    aprovados = [p for p in pedidos if p.get("status") in APROVADOS]
    faturamento = round(sum(float(p["valorTotal"]) for p in aprovados), 2)
    produtos = Counter()
    for p in aprovados:
        for i in p.get("itens", []):
            produtos[i["produto"]] += int(i["quantidade"])
    motivos = Counter(e for p in pedidos for e in p.get("erros", []))
    resumo = {
        "geradoEm": agora.astimezone(BRASILIA).strftime("%d/%m/%Y %H:%M"),
        "totalPedidos": len(pedidos),
        "aprovados": len(aprovados),
        "rejeitados": len(pedidos) - len(aprovados),
        "faturamento": faturamento,
        "ticketMedio": round(faturamento / len(aprovados), 2) if aprovados else 0,
        "maisVendidos": produtos.most_common(3),
        "motivosRejeicao": dict(motivos),
    }

    arquivo = io.StringIO()
    escritor = csv.writer(arquivo, delimiter=";")
    escritor.writerow(["pedidoId", "criadoEm", "status", "valorTotal", "cep"])
    for p in sorted(pedidos, key=lambda x: x["criadoEm"]):
        escritor.writerow([p["pedidoId"], p["criadoEm"], p.get("status"),
                           str(p["valorTotal"]).replace(".", ","), p.get("cep")])
    prefixo = "relatorios/" + agora.astimezone(BRASILIA).strftime("%Y-%m-%d/vendas-%H%M")
    bucket = os.environ["BUCKET_NAME"]
    s3.put_object(Bucket=bucket, Key=prefixo + ".csv", Body=arquivo.getvalue().encode("utf-8"))
    s3.put_object(Bucket=bucket, Key=prefixo + ".json",
                  Body=json.dumps(resumo, ensure_ascii=False, indent=2).encode("utf-8"))

    sns.publish(
        TopicArn=os.environ["TOPIC_ARN"],
        Subject="[Gestao] Relatorio de vendas das ultimas 24h",
        Message=(
            f"Relatorio gerado em {resumo['geradoEm']}\n"
            f"Pedidos: {resumo['totalPedidos']} (aprovados: {resumo['aprovados']}, "
            f"rejeitados: {resumo['rejeitados']})\n"
            f"Faturamento: R$ {faturamento:.2f}\nTicket medio: R$ {resumo['ticketMedio']:.2f}\n"
            f"Arquivos: s3://{bucket}/{prefixo}.csv e .json"
        ),
        MessageAttributes={"equipe": {"DataType": "String", "StringValue": "GESTAO"}},
    )
    print(json.dumps(resumo, ensure_ascii=False))
    return resumo
