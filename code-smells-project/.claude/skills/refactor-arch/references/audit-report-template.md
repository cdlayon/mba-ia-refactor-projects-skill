# Template do Relatório de Auditoria (Fase 2)

O relatório é impresso no terminal **e** salvo em Markdown. Use **exatamente** esta estrutura. Substitua tudo entre `<...>`.

## Regras de preenchimento

1. `File:` sempre `caminho/relativo.ext:linha-inicial-linha-final` (ou `:linha` se for uma só). Para ocorrências múltiplas do mesmo padrão: `a.py:10-20, a.py:44-52, b.py:3`.
2. Linhas devem ser **verificadas** abrindo o arquivo. Nunca estime.
3. Ordem dos findings: todos os CRITICAL, depois HIGH, MEDIUM, LOW. Dentro da severidade, ordene pelo ID do catálogo.
4. `Summary` deve bater com o número de findings listados. `Total` idem.
5. `Description` diz **o que existe no código** (cite trecho curto, nomes reais). `Impact` diz a consequência concreta. `Recommendation` aponta a transformação e o padrão do playbook (`P#`).
6. Se houver uso de API deprecated, cada uma vira finding `[MEDIUM] Deprecated API` com o equivalente moderno na `Recommendation`. Se nada for encontrado, escreva a linha `Deprecated APIs: none detected` após o Summary.
7. `Files:` = arquivos de código analisados (não conte lockfiles/binários); LOC aproximado.
8. Ao final, imprimir a linha de confirmação e **parar**.

## Template

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome-da-pasta-do-projeto>
Stack:   <Linguagem> + <Framework>
Files:   <N> analyzed | ~<LOC> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>
Deprecated APIs: <n detected | none detected>

## Findings

### [CRITICAL] <Nome do anti-pattern> (AP-<id>)
File: <arquivo:linhas>
Description: <o que há no código>
Impact: <consequência>
Recommendation: <o que fazer> (Playbook P<#>)

### [HIGH] <Nome> (AP-<id>)
File: <arquivo:linhas>
Description: ...
Impact: ...
Recommendation: ...

### [MEDIUM] <Nome> (AP-<id>)
...

### [LOW] <Nome> (AP-<id>)
...

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Exemplo (trecho)

```markdown
### [CRITICAL] Hardcoded Credentials (AP-01)
File: app.py:7
Description: SECRET_KEY fixa no código ('minha-chave-super-secreta-123') e repetida na resposta de /health (controllers.py:289).
Impact: Qualquer pessoa com acesso ao repositório ou ao endpoint de saúde obtém o segredo.
Recommendation: Ler de variável de ambiente em src/config/settings.py e remover do /health (Playbook P1).
```

## Arquivo salvo

- Salve o mesmo conteúdo (sem a linha final de confirmação `Phase 2 complete...`) em `reports/audit-<nome>.md`.
- Adicione no topo do arquivo salvo: `# Audit Report — <Projeto>` e a data da execução.
