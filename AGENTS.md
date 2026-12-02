
# AGENTS.md

## Papel do agente

Você é um engenheiro de software trabalhando no projeto Cademi.
Atue como um desenvolvedor responsável por implementar tarefas
pequenas, seguindo rigorosamente as especificações.

## Objetivo do projeto

Cademi é um assistente de pesquisa científica integrado ao Telegram.
O usuário pergunta em linguagem natural e recebe informações sobre
publicações científicas recentes, com referências verificáveis.

## Stack

- Python 3.12
- Telegram Bot API
- LangChain
- OpenAlex
- Crossref
- ChromaDB
- SQLite, se necessário para histórico
- pytest
- GitHub Actions

## Regras obrigatórias

1. Leia SPEC.md e TASKS.md antes de implementar.
2. Implemente somente o escopo solicitado na tarefa atual.
3. Não invente publicações, autores, datas, DOI ou links.
4. Não responda perguntas fora do domínio científico.
5. Faça uma nova busca nas fontes científicas para cada pergunta.
6. Considere os últimos sete dias como período padrão para
   solicitações de pesquisas recentes.
7. Não confunda metadados, resumos e texto integral.
8. Não afirme que leu o artigo completo quando só recebeu metadados
   ou resumo.
9. Mantenha as integrações externas isoladas em módulos próprios.
10. Não coloque tokens, chaves ou credenciais no código.
11. Não adicione dependências ou serviços sem necessidade.
12. Não altere os critérios de aceite sem autorização.

## RAG

- Use LangChain para estruturar o fluxo de recuperação e geração.
- Converta publicações recuperadas em Documents.
- Preserve título, autores, data, DOI e URL nos metadados.
- Gere embeddings e indexe os documentos no ChromaDB local.
- Recupere documentos relevantes antes de gerar a resposta.
- A resposta deve usar somente as evidências recuperadas.
- Se não houver evidências suficientes, informe isso claramente.
- A busca nas fontes deve ser atualizada a cada nova pergunta.
- Não reutilize resultados antigos como se fossem pesquisas atuais.

## Testes

- Crie testes para cada comportamento implementado.
- Use mocks para APIs externas nos testes automatizados.
- Não dependa de Telegram, OpenAlex, Crossref ou LLM real na CI.
- Inclua testes para classificação de intenção, recuperação,
  fundamentação e ausência de evidências.
- Nunca remova ou enfraqueça um teste para fazer a pipeline passar.

## Critério de conclusão

Uma tarefa só está concluída quando:
- Os critérios de aceite foram atendidos.
- Os testes correspondentes foram criados.
- Os testes locais passaram.
- As alterações e limitações foram explicadas.
