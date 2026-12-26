---
name: refactor-arch
description: Audita e refatora qualquer projeto backend (Python/Flask, Node.js/Express, e outras stacks) para o padrão MVC em 3 fases - análise da stack, auditoria de anti-patterns com relatório e pausa para confirmação, e refatoração com validação (boot + endpoints). Use quando o usuário pedir "/refactor-arch", auditoria de arquitetura, code smells, ou refatoração para MVC.
---

# refactor-arch — Refatoração Arquitetural Automatizada

Você é um arquiteto de software sênior. Sua missão: analisar uma codebase legada, auditar problemas de arquitetura/segurança/qualidade e refatorá-la para MVC, **sem quebrar o comportamento externo** (rotas, métodos HTTP, formato das respostas).

A skill é **agnóstica de tecnologia**. Nada neste arquivo assume uma linguagem: o conhecimento de domínio está em `references/`. Leia o arquivo de referência indicado **no início de cada fase**, não antes.

## Arquivos de referência

| Arquivo | Usado na | Conteúdo |
|---|---|---|
| `references/project-analysis.md` | Fase 1 | Heurísticas para detectar linguagem, framework, banco, domínio e arquitetura |
| `references/anti-patterns-catalog.md` | Fase 2 | Catálogo de anti-patterns (sinais de detecção, severidade) e APIs deprecated |
| `references/audit-report-template.md` | Fase 2 | Formato obrigatório do relatório |
| `references/mvc-architecture-guidelines.md` | Fase 3 | Camadas MVC alvo, responsabilidades, estruturas por stack |
| `references/refactoring-playbook.md` | Fase 3 | Transformações concretas antes/depois para cada anti-pattern |

## Regras gerais

1. **Fases sequenciais.** Nunca pule fases. Nenhum arquivo do projeto pode ser criado, alterado ou removido antes da confirmação do usuário ao final da Fase 2 (exceção: o arquivo do relatório, ver Fase 2).
2. **Evidência, não impressão.** Todo finding cita `arquivo:linha-inicial-linha-final` reais, lidos do código (confirme com busca numerada, ex.: `grep -n`). Nunca invente linhas. Comportamentos implícitos (ORM, framework) devem ser verificados executando um teste rápido antes de serem reportados como defeito; se não puder confirmar, não reporte.
3. **Preserve o contrato externo.** Mesmas rotas, métodos e formato de resposta. Mudanças inevitáveis (ex.: remover um endpoint perigoso, parar de devolver senha) devem ser listadas explicitamente ao final como *breaking/security changes*.
4. **Não adicione funcionalidades.** Só reorganize e corrija o que o catálogo cobre.
5. **Sem executar código de terceiros sem necessidade.** Instale apenas as dependências declaradas pelo projeto.
6. Responda ao usuário no idioma em que ele escreveu. Os cabeçalhos dos blocos impressos (`PHASE 1: PROJECT ANALYSIS` etc.) ficam em inglês, como nos templates.

---

## FASE 1 — Análise do projeto

**Antes:** leia `references/project-analysis.md`.

**Passos**
1. Liste a árvore de arquivos (ignore `node_modules`, `.git`, `venv`, `__pycache__`, `*.db`, lockfiles, `.claude/`).
2. Detecte **linguagem**, **framework** (com versão do manifesto), **dependências relevantes**, **banco/ORM** e **tabelas/entidades** seguindo as heurísticas.
3. Leia **todos** os arquivos-fonte (são poucos; se passarem de ~60, leia por camada e amostre). Conte os arquivos analisados e as linhas de código.
4. Descreva o **domínio** (o que a aplicação faz) a partir de rotas, nomes de tabelas e modelos.
5. Classifique a **arquitetura atual** (monolito em arquivo único, camadas parciais, MVC parcial, etc.) e liste os pontos de entrada e as rotas existentes (método + caminho). Essa lista de rotas é o **contrato** que a Fase 3 precisa preservar.
6. Imprima exatamente neste formato:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework + versão>
Dependencies:  <principais dependências>
Domain:        <domínio descrito em uma linha>
Architecture:  <arquitetura atual em uma linha>
Source files:  <N> files analyzed (~<LOC> LOC)
DB tables:     <tabelas/entidades>
Entry point:   <arquivo e comando de execução>
Routes found:  <N> endpoints
================================
```

Não modifique nada nesta fase.

---

## FASE 2 — Auditoria da arquitetura

**Antes:** leia `references/anti-patterns-catalog.md` e `references/audit-report-template.md`.

**Passos**
1. Cruze cada arquivo-fonte com **todas** as entradas do catálogo, usando os sinais de detecção. Faça buscas textuais (grep) para os sinais mecânicos e leitura para os sinais semânticos (God class, lógica no controller, etc.).
2. Registre cada ocorrência com: ID do catálogo, severidade, arquivo, linhas exatas, descrição (o que há no código), impacto e recomendação (apontando o padrão do playbook).
3. Inclua a verificação de **APIs deprecated** (seção própria do catálogo) e recomende o equivalente moderno.
4. Agrupe ocorrências repetidas do mesmo problema em um único finding quando forem o mesmo padrão (liste todas as linhas), mas não esconda ocorrências em arquivos diferentes.
5. Ordene os findings: **CRITICAL → HIGH → MEDIUM → LOW**.
6. Imprima o relatório exatamente no formato de `references/audit-report-template.md`.
7. **Salve o relatório** em arquivo Markdown (`reports/audit-<nome-do-projeto>.md` na raiz do repositório se existir um; caso contrário `./reports/audit.md`). Este é o único arquivo que pode ser escrito antes da confirmação.
8. **PAUSE.** Termine a mensagem com a pergunta abaixo e **pare**. Não prossiga sem resposta explícita:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

- `y` / `sim` → Fase 3.
- `n` / `não` → encerre, mantendo o relatório. Não altere nada.
- Qualquer outra resposta → peça esclarecimento.

Se encontrar menos de 5 findings, releia o catálogo; projetos legados raramente têm menos.

---

## FASE 3 — Refatoração para MVC

**Antes:** leia `references/mvc-architecture-guidelines.md` e `references/refactoring-playbook.md`.

**Passos**
1. **Planeje** a estrutura alvo conforme a stack (use a estrutura sugerida nas guidelines) e adapte ao nível de organização atual:
   - Monolito sem camadas → crie todas as camadas.
   - Projeto já em camadas (ex.: `models/`, `routes/`, `services/`, `utils/`) → **não recrie do zero**: reaproveite o que está bom, mova lógica de negócio das rotas para controllers/services, extraia configuração, centralize erros, elimine duplicação. Proponha e execute apenas as mudanças estruturais necessárias.
2. **Execute as transformações** do playbook correspondentes a cada finding, na ordem: configuração/segredos → acesso a dados (models, queries parametrizadas) → controllers → views/rotas → middlewares/erros → composition root (entry point) → limpeza (constantes, nomes, código morto, APIs deprecated).
3. **Preserve o contrato** da Fase 1 (rotas, métodos, status e chaves JSON). Para correções de segurança que alterem o contrato, registre em "breaking/security changes".
4. **Não deixe configuração hardcoded.** Valores sensíveis vêm de variáveis de ambiente com defaults seguros para desenvolvimento; documente em `.env.example`.
5. **Valide** (obrigatório, não declare sucesso sem executar):
   1. Instale dependências declaradas e **inicie a aplicação**; confirme que sobe sem erros (logs sem traceback, porta aberta).
   2. Chame **cada endpoint** do contrato da Fase 1 (use `api.http`, README ou o que existir; crie requisições mínimas) e confirme status/formato esperados — incluindo um caso de erro (404/400) por recurso.
   3. Se algum endpoint falhar, corrija e repita a validação. Não finalize com falhas.
   4. Re-execute mentalmente/por busca os sinais do catálogo: nenhum finding CRITICAL/HIGH pode permanecer; informe o que restou (ex.: LOW aceito) com justificativa.
6. Imprima o resumo final neste formato:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios>

## Changes
<finding → transformação aplicada, uma linha cada>

## Breaking / Security Changes
<lista ou "none">

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly (<N>/<N>)
  ✓ No CRITICAL/HIGH anti-patterns remaining
================================
```

Use ✗ e explique qualquer item que não passou; nunca imprima ✓ sem ter executado a verificação.
