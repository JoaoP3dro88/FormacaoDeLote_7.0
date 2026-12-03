# Arquitetura

## Visão geral

```
Nova ferramenta                       API FormacaoDeLote                 Banco da aplicação
(SQL Server "fonte")  ── leitura ──►  (FastAPI, .exe no servidor)  ◄──►  (SQL Server dedicado)
ordens, giro, lote mínimo,                   ▲                           quantidades, lotes salvos,
apontamentos, refugos                        │ HTTPS, porta 59009        controle de sincronização
                                             │
                                       Tela (React, no IIS)
```

A API lê a fonte, aplica as regras de negócio e grava o resultado no banco da aplicação. A tela só consulta a API.

## Decisões

| Tema | Decisão | Origem |
|---|---|---|
| Backend | Python, FastAPI, empacotado com PyInstaller (padrão do servidor) | Definida |
| Frontend | React + Vite (padrão do servidor), depois do backend | Definida |
| Bancos | Dois SQL Server: fonte (somente leitura) e da aplicação (leitura e escrita). Sem SQLite | Definida |
| Publicação | Servidor `CT0DEVTEFSRV01`, seguindo o guia de deploy | Definida |
| Acesso a dados | SQLAlchemy 2 com pyodbc, pool de conexões configurado | Proposta |
| Migrações | Alembic para o banco da aplicação | Proposta |
| Regras de negócio | Funções puras em `domain/`, sem acesso a banco ou HTTP | Proposta |
| Execução | Um único worker; a sincronização roda como tarefa dentro do processo | Proposta |
| Contabilização | Cursor por ID crescente da fonte; movimento aplicado uma vez; saldo e cursor gravados na mesma transação | Proposta |

As decisões marcadas como **Proposta** são minhas e podem mudar depois de vermos o esquema real da fonte.

## Estrutura alvo do backend

```
backend/
├── app/
│   ├── main.py        fábrica da aplicação FastAPI, CORS
│   ├── cli.py         argumentos de linha de comando do guia de deploy
│   ├── config.py      caminhos relativos ao .exe e leitura do .env
│   ├── api/           rotas HTTP (health, quantidades, prioridades)
│   ├── jobs/          sincronização periódica com a fonte
│   ├── domain/        regras de negócio puras (contabilização e prioridade)
│   ├── sources/       leitura da fonte (interface + SQL Server + dados falsos para teste)
│   └── storage/       banco da aplicação (modelos, repositórios, migrações)
├── tests/
└── tools/             utilitários, como o levantamento do esquema da fonte
```

## Regras de dependência

- `domain/` não importa nada do restante do projeto.
- `api/` e `jobs/` orquestram: leem de `sources/`, passam pelo `domain/` e gravam em `storage/`.
- `sources/` e `storage/` são os únicos que falam com banco.

Com isso, toda regra do diagrama é testada sem banco e sem rede.

## Segurança

- Credenciais só em `.env` (fora do git). A conta da fonte deve ter permissão apenas de `SELECT`.
- O guia de deploy lembra que um ID de usuário gerado no navegador não é autenticação. Enquanto a aplicação for só de consulta e na rede interna, não é um bloqueio; se virar edição de dados, avaliar Windows Authentication.
