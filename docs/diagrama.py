# Gera o diagrama da arquitetura (SVG e PNG).
import cairosvg

W, H = 1600, 1000
LAMBDA, BUS, AGENDA, DDB, SNS, S3, CINZA = "#D45B07", "#C7136B", "#6B3FA0", "#2E5FA8", "#B0175E", "#3B7D23", "#5F6B7A"
TXT, SUB = "#16202E", "#4A5568"
out = []


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;")


def box(x, y, w, h, servico, titulo, sub, cor, fill_op=0.08):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{cor}" fill-opacity="{fill_op}" stroke="{cor}" stroke-width="2"/>')
    cx = x + w / 2
    out.append(f'<text x="{cx}" y="{y+22}" text-anchor="middle" font-size="12" font-weight="700" fill="{cor}" letter-spacing="1">{esc(servico)}</text>')
    out.append(f'<text x="{cx}" y="{y+45}" text-anchor="middle" font-size="16" font-weight="700" fill="{TXT}">{esc(titulo)}</text>')
    if sub:
        out.append(f'<text x="{cx}" y="{y+66}" text-anchor="middle" font-size="13" fill="{SUB}">{esc(sub)}</text>')


def seta(pts, label=None, lx=None, ly=None, anchor="middle", dash=False, cor="#5F6B7A"):
    d = "M" + " L".join(f"{a},{b}" for a, b in pts)
    extra = ' stroke-dasharray="7 5"' if dash else ""
    out.append(f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="2"{extra} marker-end="url(#seta)"/>')
    if label:
        out.append(f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="13" font-style="italic" fill="{SUB}">{esc(label)}</text>')


out.append(f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>')
out.append(f'<text x="40" y="52" font-size="26" font-weight="700" fill="{TXT}">Arquitetura Serverless da TechCommerce</text>')
out.append(f'<text x="40" y="82" font-size="15" fill="{SUB}">Eventos da aplicação e agendamentos disparam funções AWS Lambda pelo Amazon EventBridge, sem servidores dedicados</text>')

# Coluna A: origens
box(40, 170, 230, 80, "EVENTBRIDGE: AGENDAMENTO", "A cada 5 minutos", "rate(5 minutes)", AGENDA)
box(40, 330, 230, 80, "APLICAÇÃO", "Pedido da loja", "ou envio manual na demo", CINZA)
box(40, 800, 230, 80, "EVENTBRIDGE: AGENDAMENTO", "Todo dia às 20h", "cron(0 23 * * ? *)", AGENDA)

# Coluna B
box(340, 170, 250, 80, "AWS LAMBDA", "simular-pedidos", "faz o papel da loja", LAMBDA)
box(340, 800, 250, 80, "AWS LAMBDA", "gerar-relatorio", "vendas das últimas 24h", LAMBDA)

# Coluna C: barramento e regras
out.append(f'<rect x="660" y="140" width="280" height="480" rx="12" fill="{BUS}" fill-opacity="0.06" stroke="{BUS}" stroke-width="2.5"/>')
out.append(f'<text x="800" y="168" text-anchor="middle" font-size="12" font-weight="700" fill="{BUS}" letter-spacing="1">AMAZON EVENTBRIDGE</text>')
out.append(f'<text x="800" y="192" text-anchor="middle" font-size="16" font-weight="700" fill="{TXT}">Barramento</text>')
out.append(f'<text x="800" y="212" text-anchor="middle" font-size="13" fill="{SUB}">techcommerce-pedidos</text>')
for y, nome in [(230, "PedidoCriado"), (370, "PedidoValidado"), (510, "PedidoRejeitado")]:
    out.append(f'<rect x="680" y="{y}" width="240" height="70" rx="8" fill="#FFFFFF" stroke="{BUS}" stroke-width="1.5"/>')
    out.append(f'<text x="800" y="{y+28}" text-anchor="middle" font-size="12" fill="{BUS}" font-weight="700">REGRA</text>')
    out.append(f'<text x="800" y="{y+50}" text-anchor="middle" font-size="15" font-weight="700" fill="{TXT}">{nome}</text>')

# Coluna D: consumidores
box(1010, 225, 260, 80, "AWS LAMBDA", "validar-pedido", "itens, valor, CEP, pagamento", LAMBDA)
box(1010, 365, 260, 80, "AWS LAMBDA", "atualizar-status", "PRONTO_PARA_ENVIO", LAMBDA)
box(1010, 505, 260, 80, "AWS LAMBDA", "notificar-equipes", "logística ou atendimento", LAMBDA)
box(1010, 775, 260, 80, "AMAZON S3", "Relatórios", "arquivos CSV e JSON", S3)

# Coluna E: dados e notificações
box(1340, 300, 230, 80, "AMAZON DYNAMODB", "Tabela de pedidos", "status e histórico", DDB)
box(1340, 505, 230, 80, "AMAZON SNS", "Notificações", "atributo equipe", SNS)
box(1340, 655, 230, 80, "E-MAIL", "Equipes", "logística, atendimento, gestão", CINZA)

# Setas do fluxo de pedidos
seta([(270, 210), (336, 210)])
seta([(590, 210), (630, 210), (630, 255), (676, 255)])
seta([(270, 370), (640, 370), (640, 275), (676, 275)], "PedidoCriado", 450, 360)
seta([(920, 265), (1006, 265)])
seta([(1140, 305), (1140, 330), (944, 330)], "publica PedidoValidado", 1150, 336, "start")
out.append(f'<text x="1150" y="352" font-size="13" font-style="italic" fill="{SUB}">ou PedidoRejeitado</text>')
seta([(920, 405), (1006, 405)])
seta([(920, 418), (965, 418), (965, 530), (1006, 530)])
seta([(920, 560), (1006, 560)])
seta([(1270, 250), (1455, 250), (1455, 296)], "grava o pedido", 1362, 240)
seta([(1270, 405), (1455, 405), (1455, 384)], "atualiza o status", 1362, 425)
seta([(1270, 545), (1336, 545)])
seta([(1455, 585), (1455, 651)], "envia", 1465, 625, "start")

# Setas do relatório agendado
seta([(270, 840), (336, 840)])
seta([(590, 820), (1006, 820)], "salva CSV e JSON", 800, 810)
seta([(590, 862), (1300, 862), (1300, 575), (1336, 575)], "envia o resumo", 800, 882)
seta([(465, 880), (465, 920), (1588, 920), (1588, 340), (1574, 340)], "lê os pedidos", 1000, 940, dash=True)

out.append(f'<text x="40" y="980" font-size="14" fill="{SUB}">Todas as funções registram logs e métricas no Amazon CloudWatch. Regras com até 3 retentativas por evento.</text>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Inter, DejaVu Sans, sans-serif">'
       '<defs><marker id="seta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
       '<path d="M0 0L10 5L0 10z" fill="#5F6B7A"/></marker></defs>' + "".join(out) + "</svg>")
open("/home/claude/techcommerce/docs/arquitetura.svg", "w").write(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to="/home/claude/techcommerce/docs/arquitetura.png", output_width=2400)
print("ok")
