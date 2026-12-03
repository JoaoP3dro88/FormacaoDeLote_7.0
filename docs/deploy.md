# Deploy

Ficha da aplicação conforme a seção 2 do guia de deploy do servidor. O guia completo continua sendo a referência; aqui ficam só os valores desta aplicação.

| Item | Valor |
|---|---|
| Aplicação (`<APP>`) | `FormacaoDeLote` |
| Stack do frontend | React + Vite |
| Stack do backend | FastAPI empacotado com PyInstaller |
| Porta da API | `59009` (a validar no servidor, ver pendências) |
| Pasta do frontend no servidor | `D:\inetpub\Bosch\AplicationHTTPS\FormacaoDeLote\` |
| Pasta do backend no servidor | `D:\inetpub\Bosch\WebCoreAPIHTTPS\FormacaoDeLote\` |
| URL do frontend | `https://ct0devtefsrv01.br.bosch.com/FormacaoDeLote` |
| URL da API | `https://ct0devtefsrv01.br.bosch.com:59009` |
| Executável | `FormacaoDeLote_api.exe` |
| Spec do PyInstaller | `FormacaoDeLote_api.spec` |
| Serviço Windows | `FormacaoDeLote_API` |
| Usa banco de dados? | Sim: dois SQL Server (fonte e aplicação) |
| Responsável | _preencher_ |

## Pendências antes do primeiro deploy

- [ ] Validar a porta 59009 no servidor (`netsh interface ipv4 show excludedportrange protocol=tcp` e `Get-NetTCPConnection -LocalPort 59009`). Ela está na faixa dinâmica do Windows (49152 a 65535), onde reservas de Hyper-V e Docker são comuns; o guia registra um caso de `WinError 10013` por esse motivo.
- [ ] Confirmar que o servidor `10.21.157.22` alcança os dois SQL Server na porta 1433 (`Test-NetConnection -ComputerName <host> -Port 1433`, **rodado no servidor**).
- [ ] Criar uma conta somente leitura para a fonte e uma conta de leitura e escrita para o banco da aplicação.
- [ ] Copiar `cert.pem` e `key.pem` de uma aplicação que já funciona.
- [ ] Liberar a porta no firewall.
- [ ] Registrar a porta na tabela de portas em uso do guia.

## Particularidades desta aplicação

- O `.env` do servidor guarda as credenciais dos dois bancos (modelo em `backend/.env.example`).
- O banco da aplicação é externo ao servidor de arquivos, então a pasta `data\` guarda apenas arquivos auxiliares, não os dados de negócio.
- Atualizações do backend não podem sobrescrever `.env`, `cert.pem`, `key.pem`, `data\` nem `logs\`.
