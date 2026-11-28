# Teste cego por LLM: admin_zeladoria

- Modelo: `gemini-3.5-flash-lite`
- Data: 24/11/2026 16:51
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
- [10] `preencher` {'valor': '3.50', 'ref': 'f4e25'}
- [11] `clicar` {'ref': 'f4e27'}
- [12] `clicar` {'ref': 'f5e36'}
- [13] `preencher` {'ref': 'f6e20', 'valor': 'Carla'}
- [14] `preencher` {'ref': 'f6e24', 'valor': '101A Vaga F'}
- [15] `preencher` {'ref': 'f6e27', 'valor': '3'}
- [16] `clicar` {'ref': 'f6e33'}
- [17] `clicar` {'ref': 'f7e35'}
- [18] `clicar` {'ref': 'f8e8'}
- [19] `clicar` {'ref': 'f9e17'}
- [20] `clicar` {'ref': 'f10e8'}
- [21] `clicar` {'ref': 'f11e44'}
- [22] `voltar` {}
- [23] `clicar` {'ref': 'f13e18'}
- [24] `preencher` {'valor': 'Esponja', 'ref': 'f14e18'}
- [25] `preencher` {'ref': 'f14e21', 'valor': '5'}
- [26] `clicar` {'ref': 'f14e27'}
- [27] `clicar` {'ref': 'f15e43'}
- [28] `clicar` {'ref': 'f16e46'}
- [29] `preencher` {'ref': 'f17e20', 'valor': 'Teste'}
- [30] `preencher` {'valor': '25', 'ref': 'f17e27'}
