# FormacaoDeLote

Aplicação web que mostra, em tempo quase real, a **quantidade disponível de cada ferramenta em formação de lote** e a **prioridade de afiação** de cada uma. Substitui o aplicativo desktop anterior.

Publicada em `https://ct0devtefsrv01.br.bosch.com/FormacaoDeLote` (após o primeiro deploy).

## Como funciona

A API lê as ordens de afiação, os apontamentos e os dados de giro e de lote mínimo da nova ferramenta (SQL Server, somente leitura), aplica as regras de negócio e grava as quantidades e prioridades em um banco SQL Server próprio da aplicação. A tela consulta a API. Detalhes em [docs/arquitetura.md](docs/arquitetura.md).

## Estrutura

```
.
├── backend/     API (Python, FastAPI)
├── frontend/    Tela (React, Vite): criada depois do backend
├── docs/        Regras de negócio, arquitetura e ficha de deploy
└── scripts/     Build e deploy: criados quando forem necessários
```

## Desenvolvimento do backend

Requer Python 3.11 ou superior e o driver ODBC do SQL Server instalado.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env      # depois preencha o .env
python -m pytest
ruff check .
```

## Documentação

- [Regras de negócio](docs/regras-de-negocio.md): contabilização, fluxo de prioridade e perguntas em aberto
- [Arquitetura](docs/arquitetura.md): decisões e organização do código
- [Deploy](docs/deploy.md): ficha do servidor e pendências

## Status

Em construção. Etapa atual: estrutura do projeto e especificação das regras. Próxima: backend.
