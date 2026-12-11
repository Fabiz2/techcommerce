# TechCommerce: automação de pedidos com AWS Lambda e EventBridge

Arquitetura **serverless e orientada a eventos** para um e-commerce: os pedidos são validados, atualizados, notificados e consolidados em relatórios sem nenhuma intervenção manual. Trabalho da disciplina Cloud Computing for Software Development (UniFECAF), implantado no AWS Academy Learner Lab.

![Arquitetura](docs/arquitetura.png)

## Como funciona

1. `simular-pedidos` faz o papel da loja e publica um evento **PedidoCriado** a cada 5 minutos.
2. `validar-pedido` confere itens, soma dos valores, CEP e pagamento, grava no DynamoDB e publica **PedidoValidado** ou **PedidoRejeitado**.
3. `atualizar-status` muda o pedido validado para **PRONTO_PARA_ENVIO**, guardando o histórico de status.
4. `notificar-equipes` avisa a logística (pedido pronto) ou o atendimento (pedido rejeitado) por e-mail via SNS.
5. `gerar-relatorio` roda em agendamento e salva no S3 um relatório de vendas (CSV e JSON) com faturamento, ticket médio e produtos mais vendidos.

## Tecnologias

![Python](https://img.shields.io/badge/Python_3.13-3776AB?style=flat&logo=python&logoColor=white)
![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?style=flat&logo=awslambda&logoColor=white)
![EventBridge](https://img.shields.io/badge/EventBridge-FF4F8B?style=flat&logo=amazoneventbridge&logoColor=white)
![DynamoDB](https://img.shields.io/badge/DynamoDB-4053D6?style=flat&logo=amazondynamodb&logoColor=white)
![S3](https://img.shields.io/badge/S3-569A31?style=flat&logo=amazons3&logoColor=white)
![CloudFormation](https://img.shields.io/badge/CloudFormation-FF4F8B?style=flat&logo=amazonwebservices&logoColor=white)

- **5 funções Lambda** em Python (boto3)
- **EventBridge**: 1 barramento próprio, 3 regras de evento e 2 regras de agendamento
- **DynamoDB** para os pedidos, **S3** para os relatórios e **SNS** para os e-mails
- **Infraestrutura como código**: tudo é criado por um único `template.yaml` no CloudFormation
- **Teste local** do fluxo completo com `moto`, simulando a AWS sem custo

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `src/` | Código das 5 funções Lambda |
| `template.yaml` | Template do CloudFormation que cria toda a infraestrutura |
| `gerar_template.py` | Gera o `template.yaml` a partir do código em `src/` |
| `eventos-teste/` | Pedidos de exemplo (válido e inválido) para testes manuais |
| `testes/teste_fluxo.py` | Teste de ponta a ponta com a AWS simulada |
| `docs/` | Diagrama da arquitetura |

## Como rodar

**Teste local (sem conta AWS):**

```bash
pip install "moto[dynamodb,s3,sns,events]" boto3
python testes/teste_fluxo.py
```

**Implantação na AWS:** o passo a passo completo, com os parâmetros do template e a coleta de evidências, está em [LEIA-ME.md](LEIA-ME.md).

## Autor

Fabricio Conceição Silva · [LinkedIn](https://www.linkedin.com/in/fabricio-concei%C3%A7%C3%A3o-silva-3831292b8) · [GitHub](https://github.com/Fabiz2)
