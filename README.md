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
cademi
```

## Validar

```powershell
python -m pytest -v
```
