# A3 PNCP MCP

Servidor MCP (Model Context Protocol) que expõe a leitura de compras públicas brasileiras do PNCP como ferramentas para agentes de IA.

*An MCP server that exposes Brazil's public procurement registry (PNCP) as tools: search tenders, extract structured requirements, compare estimated item prices, and verify evidence hashes. It reads a local snapshot of real API responses and makes no network calls.*

## Ferramentas

| ferramenta | o que devolve | entrada |
| --- | --- | --- |
| `buscar_editais` | editais e contratações por termo do objeto, UF e prazo de proposta | `termo` (obrigatório), `uf`, `somente_com_proposta_aberta` (padrão `true`), `limite` (padrão `5`) |
| `extrair_requisitos` | campos estruturados do processo e o que a API não entrega | `numeroControlePNCP` |
| `comparar_fornecedores` | itens e valores unitários estimados do processo | `numeroControlePNCP` |
| `verificar_evidencias` | hash SHA-256 do registro e do snapshot, datas, links, campos presentes e vazios | `numeroControlePNCP` |

## Exemplo real (23/12/2026)

`buscar_editais` com `{"termo": "seguro veicular", "limite": 3}` devolveu 3 processos dentro dos 45 registros do snapshot:

| processo | órgão | UF | valor estimado | encerra |
| --- | --- | --- | --- | --- |
| 15114696000154-1-000022/2026 | Fundo Municipal de Assistência Social de Pinheiros | ES | R$ 2.233,82 | 23/12/2026 23:59 |
| 10836927000110-1-000026/2026 | Fundo Municipal de Saúde (Pinheiros) | ES | R$ 9.997,24 | 23/12/2026 23:59 |
| 26867267000174-1-000021/2026 | Câmara Municipal de Itapuranga | GO | R$ 6.735,18 | 23/12/2026 17:00 |

O termo "video" devolveu 0 resultado, que é a resposta correta para este snapshot.

`comparar_fornecedores` no processo 26461699000180-1-000291/2025 (CONAB/RJ) devolve 10 itens, com valor unitário estimado entre R$ 1.826,31 e R$ 7.325,90.

`verificar_evidencias` no mesmo processo devolve `hash_registro_sha256` 484a58ee...d752 e `hash_snapshot_sha256` 80e05e69...7131.

## Como rodar

Python 3.10 ou mais novo, sem dependências externas.

```bash
python3 server.py
```

Transporte: JSON-RPC 2.0 por stdio, uma mensagem JSON por linha. Métodos implementados: `initialize`, `notifications/initialized`, `tools/list`, `tools/call`, `ping`. Versão de protocolo declarada: 2025-06-18.

Com Docker:

```bash
docker build -t a3-pncp .
docker run -i a3-pncp
```

## Dados

`data/pncp_editais.json`: 45 registros reais da API pública do PNCP, coletados em 23/12/2026 16:00. São 35 dispensas abertas publicadas em 23/12/2026 (modalidade 8) e 10 pregões da janela de 20 a 31/12/2026 (modalidade 6, lidos de 2.579 registros).

`data/pncp_itens.json`: 10 itens do processo 26461699000180-1-000291/2025.

## Limitações do snapshot

- O servidor não faz chamadas de rede. Ele lê o snapshot; para tempo real é preciso consultar a API do PNCP.
- `comparar_fornecedores` só responde para o processo 26461699000180-1-000291/2025, o único com itens no snapshot. Para os outros ele devolve erro declarado, com a lista dos números disponíveis.
- A API do PNCP entrega metadados e itens, não o texto do edital: anexos, exigências de habilitação e termo de referência ficam nos documentos do processo.
- O hash prova integridade local do registro, não autenticidade da fonte.

## Licença

MIT. Veja [LICENSE](LICENSE).
