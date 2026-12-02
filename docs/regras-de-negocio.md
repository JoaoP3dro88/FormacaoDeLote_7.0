# Regras de negócio

Fonte: `diagrama_prioridade.drawio` (revisão de 07/05/2026) e as regras de contabilização que você informou como inalteradas. Este documento é a especificação que os testes automáticos vão verificar. Tudo que está marcado como **a confirmar** precisa de resposta antes de ser implementado (seção 5).

## 1. Entradas por ferramenta (part number)

| Símbolo | O que é | Origem |
|---|---|---|
| Q | Quantidade em formação | Calculada pela aplicação (seção 2) |
| LM | Lote mínimo de afiação | Fonte (nova ferramenta) |
| GM | Giro mínimo (`Giro.MinimumTurnover`) | Fonte |
| GA | Giro atual (`Giro.CurrentTurnover`) | Fonte |
| E | Saldo de estoque | **A definir** |
| ES | Estoque de segurança | **A definir** |
| LT | Lead time de afiação | **A definir** |
| CD | Consumo diário | **A definir** |
| NOA | Número de operações de afiação | **A definir** |
| PI | A ferramenta está no PI? (sim/não) | **A definir** |
| QFV | A ferramenta teve quebra ou fim de vida útil? (sim/não) | **A definir** |

## 2. Contabilização da quantidade (Q)

Regra informada: a quantidade disponível de cada ferramenta continua sendo o acumulado dos movimentos, em tempo quase real:

- **Entrada:** cada apontamento soma sua quantidade a Q.
- **Saída:** cada abertura de ordem de afiação subtrai sua quantidade de Q.
- Q é acumulada a partir de uma **data de corte** com um **saldo de abertura** por ferramenta (A1).
- Cada movimento é aplicado **uma única vez**, mesmo que a leitura da fonte se repita.

Os apontamentos de refugo agora existem como tabela própria na fonte; o efeito deles em Q é a pergunta A2.

## 3. Cálculo da prioridade

```mermaid
flowchart TD
    A{"Ferramenta no PI?"}
    B{"Quebra ou fim de vida útil?"}
    C{"Q ≥ lote mínimo?"}
    D{"Giro negativo?"}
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
| 2 | PI não e QFV não | P5 (a confirmar, B2) |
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

## 5. Perguntas em aberto

### A. Contabilização
- **A1.** Qual é a data de corte e o saldo de abertura de cada ferramenta?
- **A2.** Os apontamentos de refugo subtraem de Q? Em que momento?
- **A3.** Que aberturas de ordem contam como saída: todas as ordens de afiação, ou só as de determinadas etapas?
- **A4.** Ordens e apontamentos podem ser editados ou cancelados depois de gravados? Se sim, é preciso tratar estornos.
- **A5.** Q negativa gera alerta ou ocorrência, ou apenas aparece negativa?
- **A6.** Ainda será preciso corrigir Q manualmente?

### B. Prioridade
- **B1.** O que é "giro negativo": `GA < GM`, ou um campo de saldo de giro da fonte? E o que acontece exatamente em zero?
- **B2.** No diagrama, a saída NÃO de "quebra ou fim de vida útil" não tem destino. Foi assumido P5 porque há um P5 solto logo abaixo. Confirmar.
- **B3.** O que fazer quando `ES + LT = 0`?
- **B4.** Os novos lotes são arredondados? Como (para cima, para baixo, ao mais próximo)?
- **B5.** O que mostrar quando faltam dados ou Q ≤ 0?
- **B6.** O que significa "PI" no diagrama?
- **B7.** Qual é o significado operacional de cada prioridade de P0 a P5 (para a legenda da tela)?

### C. Dados
- **C1.** De onde vêm E, ES, LT, CD, NOA, PI e QFV? A lista de fontes informada cita só ordens, giro atual e mínimo, lote mínimo, apontamentos e refugos.
- **C2.** Qual é a janela de tempo de "quebra ou fim de vida útil" (por exemplo, últimos 7 dias)?
