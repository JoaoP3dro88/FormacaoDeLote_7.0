# Plano Industrial

## Server: 10.21.240.113
## Banco: PlanoIndustrial

| **Lista de produtos que estão em produção no mes atual:**
| select distinct material as Part from [ViewStockProductionVolumeToolManagement]
        where DataRegistro = DATEFROMPARTS(year(getdate()),month(getdate()),1)
        and Valor > 0




# ToolManagement

## Server: 10.21.241.30
## Banco: ToolMGNT

| **Lista de ferramentas, Estoque de segurança e LeadTime de afiação:**
| select distinct Tool, PresetSafetyStock, SharpeningLeadTime from [vw_TurnoverSelections]




| **lista de ferramentas por produto:**
| select distinct Tool, Part from [vw_ToolLifespan]




| **lista de ferramentas com Quebras ou Fim de Vida útil:**
| SELECT DISTINCT PartNumber
    FROM [vw_TurnoverManagement_Exchanges]
    WHERE ExchangeDate >= DATEADD(MONTH, -3, GETDATE())
    AND ExchangeReason IN ('End of life', 'Quebra da ferramenta')
    UNION
    SELECT DISTINCT PartNumber
    FROM [vw_TurnoverManagementReduceTurnover]
    WHERE Data >= DATEADD(MONTH, -3, GETDATE())




| **lista de ferramentas e seu estoque, giro atual, giro mínimo, e a diferença do atual - mínimo:**
| SELECT 
        Tool,
        AVG(StockBalance) AS StockBalance,
        SUM(MinimumTurnover) AS MinimumTurnover,
        SUM(CurrentTurnover) AS CurrentTurnover,
        SUM(TurnoverBalance) AS TurnoverBalance
    FROM (
        SELECT 
            Tool,
            CostCenter,
            MAX(StockBalance) AS StockBalance,
            MAX(MinimumTurnover) AS MinimumTurnover,
            MAX(CurrentTurnover) AS CurrentTurnover,
            MAX(TurnoverBalance) AS TurnoverBalance
        FROM [vw_TurnoverCalculationFinal]
        WHERE Tool IN ({})
        GROUP BY Tool, CostCenter
    ) AS Unicos
    GROUP BY Tool




| **Quantidade de operações de afiação que a ferramenta faz:**   `//////////////////// ESSA VIEW AINDA NÃO EXISTE ////////////////////`
| select 
    PartNumber as Tool,
    count(distinct name) as QtdAfiações
FROM [vw_RegisterSharpening]
where Type = 'Afiação'
group by PartNumber




| **Consumo diário da ferramenta:**
| SELECT 
    Tool,
    CAST(SUM(ToolsByDay) AS VARCHAR) AS Consumo_diario
FROM [vw_TurnoverCalculation]
GROUP BY Tool




| **Lista de Lote mínimo de afiação:**
| WITH RankedData AS (
        SELECT 
            Tool,
            Pdcl,
            CostCenter,
            MinimumTurnover,
            CurrentTurnover,
            TurnoverBalance,
            UpdSync,
            ROW_NUMBER() OVER (
                PARTITION BY Tool, Pdcl, CostCenter 
                ORDER BY UpdSync DESC
            ) AS rn
        FROM [vw_TurnoverCalculationHistoric]
        WHERE MinimumTurnover > 0
    ),
    RankedSelections AS (
        SELECT 
            Tool,
            StockBalance,
            Pdcl,
            CostCenter,
            CurrentTurnover,
            PresetSafetyStock,
            MinimumSharpeningLot,
            ROW_NUMBER() OVER (
                PARTITION BY Tool, Pdcl, CostCenter 
                ORDER BY MinimumSharpeningLot desc
            ) AS rn_sel
        FROM [vw_TurnoverSelections]
    )
    SELECT 
        s.Tool,
        SUM(s.MinimumSharpeningLot) as MinimumSharpeningLot
    FROM RankedSelections s
    INNER JOIN RankedData r 
        ON s.Tool = r.Tool 
        AND s.Pdcl = r.Pdcl 
        AND s.CostCenter = r.CostCenter
        AND r.rn = 1
    WHERE s.rn_sel = 1
    GROUP BY s.Tool
    ORDER BY s.Tool ASC




| **Apontamentos de entrada:**
| SELECT
        Norma as Tool,
        Sum(Quantidade) as Quantidade,
        CAST(Data AS DATETIME2(0)) as Data,
        Usuario
    FROM [vw_SerialNumberHistory]
    where NumeroOperacao like '0002' 
    AND Terminal like 'Formação de Lote'
    Group by Norma, CAST(Data AS DATETIME2(0)), Usuario
    order by Data desc




| **Apontamentos de refugo:**
| SELECT
        Norma as Tool,
        Sum(Quantidade) as Quantidade,
        CAST(Data AS DATETIME2(0)) as Data,
        Usuario
    FROM [vw_SerialNumberHistory]
    where NumeroOperacao like '0000' 
    AND Terminal like 'Formação de Lote'
    Group by Norma, CAST(Data AS DATETIME2(0)), Usuario
    order by Data desc




| **Ordens de afiação:**
| select 
        Ferramenta as Tool,
        Quantidade,
        NroOrdemSAP,
        DataAbertura,
        DataFechamento,
        LeadTimePlanejado,
        Status
    from [vw_TurnoverManagementOrders]
    where Processo like 'Afiação' 
    order by DataAbertura desc




# Tool_Data

## Server: 10.21.157.22
## Banco: Tool_Data
