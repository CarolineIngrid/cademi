# cademi
Assistente de pesquisa acadêmica com inteligência artificial, desenvolvido em Python e integrado ao Telegram, utilizando fontes públicas de dados científicos.

## Executar localmente

Python 3.12 ou superior é suportado.

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip install -e .
Copy-Item .env.example .env
# Configure TELEGRAM_BOT_TOKEN no arquivo .env
cademi
```

O bot usa long polling e permanece em execução até o processo ser encerrado.

## Validar

```powershell
python -m pytest -v
```

## Classificador Gemini

Para usar o serviço de classificação, configure `GEMINI_API_KEY` no `.env`.
`GEMINI_MODEL` é opcional e, quando omitido, usa `gemini-3.1-flash-lite`.
O classificador é independente dos handlers atuais do Telegram.
