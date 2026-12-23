#!/usr/bin/env python3
"""A3 PNCP — servidor MCP minimo (stdio, JSON-RPC 2.0, uma mensagem por linha).

Ferramentas: buscar_editais, extrair_requisitos, comparar_fornecedores, verificar_evidencias.
Fonte dos dados: snapshot local de respostas reais da API publica do PNCP,
coletado em 23/12/2026. O teste roda sem rede.
"""
import json, sys, hashlib, unicodedata, os

BASE = os.path.dirname(os.path.abspath(__file__))
EDITAIS = json.load(open(os.path.join(BASE, "data/pncp_editais.json"), encoding="utf-8"))
ITENS = json.load(open(os.path.join(BASE, "data/pncp_itens.json"), encoding="utf-8"))
AS_OF = "2026-12-23T16:00:00"
SNAPSHOT_SHA = hashlib.sha256(open(os.path.join(BASE, "data/pncp_editais.json"), "rb").read()).hexdigest()


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def acha(numero):
    for r in EDITAIS["data"]:
        if r["numeroControlePNCP"] == numero:
            return r
    return None


def link_edital(r):
    o = r["orgaoEntidade"]["cnpj"]
    return "https://pncp.gov.br/app/editais/%s/%s/%s" % (o, r["anoCompra"], r["sequencialCompra"])


def buscar_editais(a):
    termo = norm(a.get("termo", ""))
    uf = (a.get("uf") or "").upper()
    limite = int(a.get("limite", 5))
    abertas = bool(a.get("somente_com_proposta_aberta", True))
    out = []
    for r in EDITAIS["data"]:
        if termo and termo not in norm(r.get("objetoCompra", "")):
            continue
        if uf and r["unidadeOrgao"]["ufSigla"] != uf:
            continue
        if abertas and r["dataEncerramentoProposta"] <= AS_OF:
            continue
        out.append({
            "numeroControlePNCP": r["numeroControlePNCP"],
            "orgao": r["orgaoEntidade"]["razaoSocial"],
            "uf": r["unidadeOrgao"]["ufSigla"],
            "municipio": r["unidadeOrgao"]["municipioNome"],
            "modalidade": r["modalidadeNome"],
            "situacao": r["situacaoCompraNome"],
            "objeto": r["objetoCompra"][:240],
            "valorTotalEstimado": r.get("valorTotalEstimado"),
            "dataEncerramentoProposta": r["dataEncerramentoProposta"],
            "link": link_edital(r),
        })
    return {
        "consulta": {"termo": a.get("termo", ""), "uf": uf or None,
                     "somente_com_proposta_aberta": abertas, "as_of": AS_OF},
        "registros_no_snapshot": len(EDITAIS["data"]),
        "total_encontrado": len(out),
        "resultados": out[:limite],
    }


def extrair_requisitos(a):
    r = acha(a.get("numeroControlePNCP", ""))
    if not r:
        return {"erro": "numeroControlePNCP fora do snapshot", "disponiveis": [x["numeroControlePNCP"] for x in EDITAIS["data"]]}
    return {
        "numeroControlePNCP": r["numeroControlePNCP"],
        "objeto": r["objetoCompra"],
        "orgao": r["orgaoEntidade"]["razaoSocial"],
        "unidade": r["unidadeOrgao"]["nomeUnidade"],
        "municipio_uf": "%s/%s" % (r["unidadeOrgao"]["municipioNome"], r["unidadeOrgao"]["ufSigla"]),
        "modalidade": r["modalidadeNome"],
        "instrumento": r["tipoInstrumentoConvocatorioNome"],
        "situacao": r["situacaoCompraNome"],
        "valorTotalEstimado": r.get("valorTotalEstimado"),
        "valorTotalHomologado": r.get("valorTotalHomologado"),
        "srp": r["srp"],
        "abertura_proposta": r["dataAberturaProposta"],
        "encerramento_proposta": r["dataEncerramentoProposta"],
        "publicado_no_pncp": r["dataPublicacaoPncp"],
        "atualizado_no_pncp": r["dataAtualizacao"],
        "link_processo": r.get("linkProcessoEletronico") or r.get("linkSistemaOrigem"),
        "link_pncp": link_edital(r),
        "nao_disponivel_na_api": ["edital em PDF", "anexos", "exigencias de habilitacao",
                                  "termo de referencia", "criterios de desempate"],
        "como_obter_o_que_falta": "documentos do processo em link_processo / link_pncp; a API do PNCP entrega metadados e itens, nao o texto do edital",
    }


def comparar_fornecedores(a):
    numero = a.get("numeroControlePNCP", "")
    if acha(numero) and numero.endswith("000291/2025"):
        itens = ITENS
        base = numero
    else:
        return {"erro": "sem itens no snapshot para este processo",
                "processos_com_itens": ["26461699000180-1-000291/2025"]}
    linhas = []
    for it in itens:
        linhas.append({
            "item": it["numeroItem"],
            "descricao": it["descricao"],
            "quantidade": it["quantidade"],
            "unidade": it.get("unidadeMedida"),
            "valorUnitarioEstimado": it.get("valorUnitarioEstimado"),
            "valorTotal": it.get("valorTotal"),
            "criterio_julgamento": it.get("criterioJulgamentoNome"),
            "situacao_item": it.get("situacaoCompraItemNome"),
        })
    vals = [l["valorUnitarioEstimado"] for l in linhas if l["valorUnitarioEstimado"]]
    return {
        "numeroControlePNCP": base,
        "itens": linhas,
        "resumo": {"n_itens": len(linhas),
                   "soma_valor_total": round(sum(l["valorTotal"] or 0 for l in linhas), 2),
                   "min_unitario": min(vals) if vals else None,
                   "max_unitario": max(vals) if vals else None},
        "o_que_nao_esta_aqui": "precos praticados e fornecedores vencedores exigem o endpoint de resultados/itens com resultado; este snapshot traz apenas o valor estimado do item",
    }


def verificar_evidencias(a):
    r = acha(a.get("numeroControlePNCP", ""))
    if not r:
        return {"erro": "numeroControlePNCP fora do snapshot"}
    canon = json.dumps(r, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "numeroControlePNCP": r["numeroControlePNCP"],
        "hash_registro_sha256": hashlib.sha256(canon).hexdigest(),
        "hash_snapshot_sha256": SNAPSHOT_SHA,
        "coletado_em": AS_OF,
        "publicado_no_pncp": r["dataPublicacaoPncp"],
        "atualizado_no_pncp": r["dataAtualizacao"],
        "fonte": "https://pncp.gov.br/api/consulta/v1/contratacoes/proposta",
        "link_publico": link_edital(r),
        "campos_presentes": sorted([k for k, v in r.items() if v not in (None, "", [], {})]),
        "campos_vazios": sorted([k for k, v in r.items() if v in (None, "", [], {})]),
        "aviso": "hash calculado sobre o JSON do snapshot; confirma integridade local, nao autenticidade da fonte",
    }


TOOLS = [
    {"name": "buscar_editais",
     "description": "Busca editais e contratacoes no snapshot do PNCP por termo do objeto, UF e prazo de proposta.",
     "inputSchema": {"type": "object", "properties": {
         "termo": {"type": "string", "description": "palavra ou expressao do objeto (sem acento e sem caixa)"},
         "uf": {"type": "string", "description": "sigla da UF, opcional"},
         "somente_com_proposta_aberta": {"type": "boolean", "default": True},
         "limite": {"type": "integer", "default": 5}}, "required": ["termo"]}},
    {"name": "extrair_requisitos",
     "description": "Devolve os campos estruturados de um processo e diz explicitamente o que a API nao entrega.",
     "inputSchema": {"type": "object", "properties": {"numeroControlePNCP": {"type": "string"}}, "required": ["numeroControlePNCP"]}},
    {"name": "comparar_fornecedores",
     "description": "Compara os itens e precos estimados de um processo, com o que falta para comparar fornecedores.",
     "inputSchema": {"type": "object", "properties": {"numeroControlePNCP": {"type": "string"}}, "required": ["numeroControlePNCP"]}},
    {"name": "verificar_evidencias",
     "description": "Devolve hash, datas e links de um registro, com os campos presentes e os vazios.",
     "inputSchema": {"type": "object", "properties": {"numeroControlePNCP": {"type": "string"}}, "required": ["numeroControlePNCP"]}},
]
FN = {"buscar_editais": buscar_editais, "extrair_requisitos": extrair_requisitos,
      "comparar_fornecedores": comparar_fornecedores, "verificar_evidencias": verificar_evidencias}


def handle(msg):
    m = msg.get("method")
    if m == "initialize":
        return {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                "serverInfo": {"name": "a3-pncp", "version": "0.1.0"}}
    if m == "tools/list":
        return {"tools": TOOLS}
    if m == "tools/call":
        p = msg.get("params") or {}
        name = p.get("name")
        if name not in FN:
            return {"content": [{"type": "text", "text": json.dumps({"erro": "ferramenta desconhecida"})}], "isError": True}
        try:
            res = FN[name](p.get("arguments") or {})
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}], "isError": False}
        except Exception as e:
            return {"content": [{"type": "text", "text": json.dumps({"erro": str(e)})}], "isError": True}
    if m == "ping":
        return {}
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        if "id" not in msg:
            continue
        res = handle(msg)
        if res is None:
            res = {"error": {"code": -32601, "message": "metodo nao suportado"}}
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
