# ///////////////////////////////////////////// FERRAMENTAS CONTEMPLADAS NA LISTA DA FORMAÇÃO ///////////////////////////////////////////// #

O critério para a ferramenta aparecer na lista da formação de lote é possuir a flag "Controle de giro" habilitada na tela de Seleção de Ferramentas do Tool Management.
Isso implica na existência de cadastros posteriores de vida útil da ferramenta, ou seja, para a ferramenta aparecer na lista, ela deve possuir cadastros de vida útil e estar com o giro habilitado.

Essa flag disponibiliza a norma da ferramenta na tabela vw_TurnoverSelections do banco do ToolMGNT, Server 10.21.241.30, sem esse cadastro, a ferramenta não deverá aparecer na lista de ferramentas da formação de lote.


Atenção: Critérios para o cálculo de prioridade não dependem necessariamente de tal flag, ou seja, é possível que uma ferramenta apareça na formação mas sem valores de prioridade calculado. Para casos assim, verificar critérios de cáclulo de prioridade.




# Regras de negócio



## 1. Entradas por ferramenta (part number)

| Símbolo | O que é | Origem |
|---|---|---|
| Q | Quantidade em formação | Calculada pela aplicação (seção 2) |
| LM | Lote mínimo de afiação | Fonte (nova ferramenta) |
| GM | Giro mínimo (`Giro.MinimumTurnover`) | Fonte |
| GA | Giro atual (`Giro.CurrentTurnover`) | Fonte |
| E | Saldo de estoque | Fonte (view a mapear, C3) |
| ES | Estoque de segurança | Fonte (view a mapear, C3) |
| LT | Lead time de afiação | Fonte (view a mapear, C3) |
| CD | Consumo diário | Fonte (view a mapear, C3) |
| NOA | Número de operações de afiação | Fonte (view a mapear, C3) |
| PI | A ferramenta está no PI? (sim/não) | Fonte (view a mapear, C3) |
| QFV | A ferramenta teve apontamento de quebra ou fim de vida útil nos últimos 6 meses? (sim/não) | Fonte (view a mapear, C3) |

Toda a leitura vem de uma única base (a fonte). O cálculo e o armazenamento dos dados novos ficam em outro banco, o da aplicação. O mapeamento de cada entrada para as views da fonte está pendente (C3).

## 2. Contabilização da quantidade (Q)

Regra informada: a quantidade disponível de cada ferramenta continua sendo o acumulado dos movimentos, em tempo quase real:

- **Entrada:** cada apontamento soma sua quantidade a Q.
- **Saída:** cada abertura de ordem de afiação subtrai sua quantidade de Q.
- Q é acumulada a partir de uma **data de corte** com um **saldo de abertura** por ferramenta (A1).
- Cada movimento é aplicado **uma única vez**, mesmo que a leitura da fonte se repita.

Os apontamentos de refugo **não** alteram Q. Eles servem apenas para exibir, na tela, o histórico de apontamentos.

## 3. Cálculo da prioridade

```mermaid
flowchart TD
    A{"Ferramenta no PI?"}
    B{"Apontamento de quebra ou fim de vida útil nos últimos 6 meses?"}
    C{"Q ≥ lote mínimo?"}
    D{"Giro negativo? (GA abaixo de GM)"}
    E{"Tem estoque?"}
    F{"Estoque suficiente para repor o giro?"}
    T1["Ajuste de lote mínimo tipo 1"]
    G{"Novo lote > 0?"}
    H{"Q ≥ novo lote?"}
    T2["Ajuste de lote mínimo tipo 2"]
    I{"Q ≥ novo lote?"}
    A -- SIM --> C
    A -- NÃO --> B
    B -- SIM --> C
    B -- NÃO --> P5(["P5"])
    C -- SIM --> P2(["P2"])
    C -- NÃO --> D
    D -- NÃO --> P4a(["P4"])
    D -- SIM --> E
    E -- SIM --> F
    E -- NÃO --> T1
    F -- SIM --> P3(["P3"])
    F -- NÃO --> T1
    T1 --> G
    G -- SIM --> H
    H -- SIM --> P1a(["P1"])
    H -- NÃO --> P4b(["P4"])
    G -- NÃO --> T2
    T2 --> I
    I -- SIM --> P0(["P0"])
    I -- NÃO --> P1b(["P1"])
```

### Definições confirmadas

- **Giro negativo** é o giro atual abaixo do giro mínimo (`GA < GM`, estritamente). Com `GA = GM` o giro **não** é negativo e o resultado é P4. A fonte também traz um campo de saldo de giro; a aplicação usa os dois valores base, e a equivalência com o saldo da fonte deve ser conferida com dados reais.
- **P5** vale para a ferramenta que não consta no PI e não tem apontamento de quebra ou fim de vida útil nos últimos 6 meses.

### 3.1 Fórmulas dos ajustes de lote mínimo

**Tipo 1**, exatamente como está no diagrama:

```
FerrEstoqueSeg = (GM − LM) + ((LM − GM) / (ES + LT))
GiroPuro       = GM − LM − FerrEstoqueSeg
NovoLote       = (GA − GiroPuro) × 0,8
```

Simplificação algébrica, útil como verificação cruzada nos testes: `GiroPuro = (GM − LM) / (ES + LT)`, logo `NovoLote = 0,8 × (GA − (GM − LM) / (ES + LT))`.

**Tipo 2:**

```
NovoLote = GA − (CD × NOA)
```

### 3.2 Caminhos possíveis (viram os casos de teste de aceitação)

| # | Caminho | Resultado |
|---|---|---|
| 1 | (PI sim, ou PI não e QFV sim) e Q ≥ LM | P2 |
| 2 | PI não e QFV não | P5 |
| 3 | Q < LM e giro não negativo | P4 |
| 4 | Q < LM, giro negativo, há estoque e é suficiente para repor o giro | P3 |
| 5 | Q < LM, giro negativo, sem estoque ou insuficiente, novo lote tipo 1 > 0 e Q ≥ novo lote | P1 |
| 6 | Mesmo caminho do 5, mas Q < novo lote | P4 |
| 7 | Mesmo caminho do 5, mas novo lote tipo 1 ≤ 0, e Q ≥ novo lote tipo 2 | P0 |
| 8 | Mesmo caminho do 7, mas Q < novo lote tipo 2 | P1 |

## 4. Situações que o diagrama não cobre

O diagrama mostra só o caminho feliz. Para cada situação abaixo, o backend precisa de um comportamento explícito (B3 a B5):

- Divisão por zero no tipo 1, quando `ES + LT = 0`.
- Q menor ou igual a zero.
- Ferramenta sem lote mínimo, sem dados de giro ou sem algum dado necessário aos ajustes.
- Valores nulos vindos da fonte.

## 5. Perguntas

### Respondidas

| Pergunta | Resposta |
|---|---|
| C1. Origem de E, ES, LT, CD, NOA, PI e QFV | Todas vêm da mesma base (a fonte). O cálculo e os dados novos ficam em outro banco |
| A2. Apontamento de refugo subtrai de Q? | Não. Serve só para mostrar o histórico de apontamentos na tela |
| B1. O que é giro negativo? | Giro atual abaixo do mínimo (a fonte também tem um campo de saldo; tanto faz o que usar) |
| B2. Destino do NÃO de "quebra ou fim de vida" | P5 |
| C2. Janela de quebra ou fim de vida útil | Últimos 6 meses |
| Porta da API | 59009 |

### Em aberto

**A. Contabilização**
- **A1.** Qual é a data de corte e o saldo de abertura de cada ferramenta?
- **A3.** Que ordens contam como saída da formação: filtro por `Processo` e por `Status` na view de ordens?
- **A4.** Ordens e apontamentos podem ser editados ou cancelados depois de gravados? A view de ordens tem `Status` e `DataFechamento`; se uma ordem aberta puder ser cancelada ou ter a quantidade alterada, é preciso tratar estornos.
- **A5.** Q negativa gera alerta ou ocorrência, ou apenas aparece negativa?
- **A6.** Ainda será preciso corrigir Q manualmente?

**B. Prioridade**
- **B3.** O que fazer quando `ES + LT = 0`?
- **B4.** Os novos lotes são arredondados? Como (para cima, para baixo, ao mais próximo)?
- **B5.** O que mostrar quando faltam dados ou Q ≤ 0?
- **B6.** O que significa "PI" no diagrama?
- **B7.** Qual é o significado operacional de cada prioridade de P0 a P5 (para a legenda da tela)?

**C. Dados**
- **C3.** Qual view e coluna da fonte alimenta cada entrada da seção 1 (mapeamento pendente, enviado pelo responsável)?
- **C4.** Qual é a unidade de "ferramenta": só o part number (`Tool`), ou a combinação `Tool` + `Pdcl` + centro de custo? As views de giro trazem uma linha por combinação, e agregar ou não muda o resultado.
- **C5.** Onde ficam os apontamentos (entradas de ferramentas na formação) e os apontamentos de refugo? Não identifiquei views com esses nomes na lista recebida.
