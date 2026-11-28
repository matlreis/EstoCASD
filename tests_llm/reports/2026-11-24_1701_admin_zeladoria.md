# Teste cego por LLM: admin_zeladoria

- Modelo: `gemini-3.5-flash-lite`
- Data: 24/11/2026 17:01
- Passos: 30
- Concluiu: não

## Ação

Você é funcionário da zeladoria do CASD. Entre com o e-mail gestor@casd.test e a senha Gestor-Casd-4821. Cadastre o produto "Detergente" com 10 unidades a R$ 3,50 cada e registre a venda de 3 detergentes para Carla, apartamento 101A Vaga F. Confira se o estoque, o histórico do produto e a lista de vendas refletem a venda. Tente também vender mais unidades do que há e vender um produto sem preço.

## Achados (0)

## Resumo do agente

(sem resumo)

## Passos executados

- [1] `ler_pagina` {}
- [2] `clicar` {'ref': 'e6'}
- [3] `preencher` {'valor': 'gestor@casd.test', 'ref': 'f1e15'}
- [4] `preencher` {'ref': 'f1e18', 'valor': 'Gestor-Casd-4821'}
- [5] `clicar` {'ref': 'f1e19'}
- [6] `clicar` {'ref': 'f2e8'}
- [7] `clicar` {'ref': 'f3e18'}
- [8] `preencher` {'valor': 'Detergente', 'ref': 'f4e18'}
- [9] `preencher` {'valor': '10', 'ref': 'f4e21'}
- [10] `preencher` {'valor': '3,50', 'ref': 'f4e25'}
- [11] `preencher` {'ref': 'f4e25', 'valor': '3.50'}
- [12] `clicar` {'ref': 'f4e27'}
- [13] `clicar` {'ref': 'f5e36'}
- [14] `preencher` {'ref': 'f6e20', 'valor': 'Carla'}
- [15] `preencher` {'valor': '101A Vaga F', 'ref': 'f6e24'}
- [16] `preencher` {'ref': 'f6e27', 'valor': '3'}
- [17] `clicar` {'ref': 'f6e33'}
- [18] `clicar` {'ref': 'f7e35'}
- [19] `clicar` {'ref': 'f8e8'}
- [20] `clicar` {'ref': 'f9e17'}
- [21] `clicar` {'ref': 'f10e8'}
- [22] `clicar` {'ref': 'f11e34'}
- [23] `preencher` {'ref': 'f12e20', 'valor': 'Teste'}
- [24] `preencher` {'ref': 'f12e24', 'valor': '102 Vaga B'}
- [25] `preencher` {'ref': 'f12e27', 'valor': '15'}
- [26] `clicar` {'ref': 'f12e33'}
- [27] `clicar` {'ref': 'f13e8'}
- [28] `clicar` {'ref': 'f14e18'}
- [29] `preencher` {'ref': 'f15e18', 'valor': 'Esponja'}
- [30] `preencher` {'valor': '5', 'ref': 'f15e21'}
