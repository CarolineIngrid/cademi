
# Cademi — Especificação do MVP

## 1. Objetivo

Criar um assistente de pesquisa científica no Telegram que
compreenda perguntas em linguagem natural, busque publicações
científicas recentes e responda com base nas evidências encontradas.

## 2. Comportamento inicial

Ao receber /start, o bot deve apresentar:

"Olá! Sou o Cademi, seu assistente de pesquisa científica.
Gostaria de descobrir pesquisas, artigos ou estudos sobre algum
assunto? Pode perguntar usando linguagem natural."

## 3. Escopo da conversa

O sistema deve classificar cada mensagem em:

- scientific_search
- out_of_scope

Perguntas fora do escopo não devem acionar a busca científica.

Exemplos:
- "Pesquisas recentes sobre saudade" -> scientific_search
- "O que a ciência diz sobre ansiedade?" -> scientific_search
- "Você gosta de música?" -> out_of_scope
- "Que dia é hoje?" -> out_of_scope

## 4. Busca científica

Para scientific_search:

1. Extrair o tema da pergunta.
2. Identificar período, quando informado.
3. Usar sete dias como período padrão para "últimas pesquisas".
4. Consultar OpenAlex e Crossref.
5. Normalizar e deduplicar os resultados.
6. Priorizar publicações dentro do período solicitado.

Cada publicação deve conter, quando disponível:
- Título
- Autores
- Data
- Resumo
- DOI
- URL
- Fonte

## 5. RAG

1. Converter as publicações recuperadas em LangChain Documents.
2. Preservar metadados bibliográficos.
3. Gerar embeddings.
4. Indexar os documentos no ChromaDB local.
5. Recuperar os documentos relevantes à pergunta.
6. Enviar pergunta e documentos recuperados ao LLM.
7. Gerar resposta fundamentada nas evidências.

A cada nova pergunta, realizar nova busca nas fontes.
Resultados antigos não podem ser apresentados como atuais.

## 6. Resposta

A resposta deve:
- Ser escrita em português.
- Sintetizar as evidências recuperadas.
- Apresentar referências e links.
- Diferenciar resumo de texto integral.
- Informar quando não houver evidência suficiente.
- Não inventar referências ou conclusões.

## 7. Fora do escopo

Para perguntas não científicas, responder educadamente:

"Essa pergunta está fora da minha especialidade.
Meu foco é ajudar você a encontrar pesquisas, artigos e estudos
científicos. Quer investigar algum assunto?"

## 8. Restrições técnicas

- Execução local.
- Python 3.12.
- Telegram com long polling.
- LangChain para orquestração.
- ChromaDB local.
- OpenAlex e Crossref como fontes.
- GitHub Actions para testes automatizados.
- Sem frontend web.
- Sem deploy em nuvem no MVP.
- Sem chamadas reais a LLM ou APIs externas na CI.

## 9. Critérios de aceite

CA01: /start apresenta a mensagem inicial.

CA02: O sistema entende perguntas científicas em linguagem natural.

CA03: Perguntas fora do escopo não acionam as APIs científicas.

CA04: Cada pesquisa consulta novamente OpenAlex e Crossref.

CA05: Resultados são normalizados e deduplicados.

CA06: O RAG recupera documentos relevantes.

CA07: A resposta usa evidências recuperadas e apresenta referências.

CA08: O sistema informa quando não há evidências suficientes.

CA09: O sistema não afirma ter lido o texto integral sem acesso a ele.

CA10: Os testes automatizados passam na pipeline do GitHub.
