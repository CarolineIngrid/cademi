
# Cademi — Tarefas do MVP

IMPORTANTE: Implementação de uma tarefa por vez. 
Não envie as seis tarefas de uma só vez, a desenvolvedora irá orquestrar uma por uma e validar

## T01 — Estrutura inicial

Objetivo:
Criar a estrutura básica do projeto Python.

Entregas:
- Estrutura de diretórios.
- Configuração de dependências.
- Configuração de variáveis de ambiente.
- Arquivo de inicialização.

Aceite:
- Projeto importa sem erros.
- Configurações sensíveis são lidas do .env.
- Existe um .env.example sem credenciais reais.

## T02 — Classificação de intenção

Objetivo:
Identificar se a mensagem é uma solicitação de pesquisa científica.

Entregas:
- Classificador com LangChain.
- Saída estruturada com intent e topic.
- Tratamento de falhas na classificação.

Aceite:
- Perguntas científicas retornam scientific_search.
- Perguntas fora do escopo retornam out_of_scope.
- A saída é validada antes de continuar.
- Testes usam respostas simuladas, sem chamada real ao LLM.

## T03 — Busca científica

Objetivo:
Consultar fontes acadêmicas.

Entregas:
- Cliente OpenAlex.
- Cliente Crossref.
- Normalização dos resultados.
- Deduplicação por DOI e, quando necessário, título.
- Filtro temporal.

Aceite:
- Busca recebe tema e período.
- Resultados possuem metadados disponíveis.
- APIs são simuladas nos testes.
- Falhas de uma fonte não derrubam toda a aplicação.

## T04 — Pipeline RAG

Objetivo:
Recuperar publicações relevantes e gerar respostas fundamentadas.

Entregas:
- Conversão de resultados em LangChain Documents.
- Embeddings.
- Indexação no ChromaDB local.
- Retriever.
- Geração de resposta com contexto recuperado.

Aceite:
- Documentos preservam seus metadados.
- Retriever recupera documentos relevantes em testes.
- Resposta utiliza o contexto recuperado.
- Sem evidências suficientes, o sistema não inventa respostas.

## T05 — Bot Telegram

Objetivo:
Disponibilizar o Cademi por meio do Telegram.

Entregas:
- Comando /start.
- Recebimento de mensagens.
- Integração com o fluxo de pesquisa.
- Respostas no Telegram.

Aceite:
- Bot apresenta boas-vindas.
- Perguntas científicas acionam o fluxo.
- Perguntas fora do escopo recebem redirecionamento.
- Erros são tratados sem encerrar o bot.

## T06 — Testes e pipeline

Objetivo:
Automatizar a validação do projeto no GitHub.

Entregas:
- Testes unitários.
- Testes de integração com mocks.
- Testes de avaliação do comportamento de IA.
- GitHub Actions.

Aceite:
- Pipeline executa automaticamente em push e Pull Request.
- Testes passam sem credenciais externas.
- Falha nos testes bloqueia a aprovação da pipeline.
