# Inventário completo do projeto — Agon Trade

**Data do levantamento:** 30 de outubro de 2026  
**Objetivo:** reunir em um único documento o que existe no projeto, o que ainda precisa ser concluído e o que deve ficar para uma etapa futura. Este documento é a base para o próximo roadmap; ele não define ainda datas ou sprints.

## 1. Resumo do estado atual

A Agon Trade já é uma plataforma ampla. O projeto não contém apenas bots de trading e arbitragem: também existem pesquisa e validação de estratégias, gestão de risco, dados de mercado, scanner, portfólio, rebalanceamento, opções, marketplace, copy trading, pagamentos, afiliados, revenda, organizações, fundos, API para agentes, bots de Telegram e Discord, aplicativo Vision e integrações on-chain.

O principal gargalo hoje não é a ausência de funcionalidades. É transformar uma quantidade grande de código em um produto com um escopo claro, testado de ponta a ponta, publicado e seguro para operar com cobrança, credenciais e dinheiro real.

Há quatro estados que precisam ser separados em qualquer comunicação:

| Estado | Significado |
|---|---|
| Implementado | O código e a interface existem. |
| Em validação | Existe, mas ainda precisa de teste integrado, configuração ou confirmação em ambiente real. |
| Em desenvolvimento | Há alterações locais ou fluxo incompleto; não deve ser tratado como entregue. |
| Planejado | Existe apenas como proposta, especificação ou infraestrutura ainda não ativada. |

No momento deste levantamento há alterações locais ainda não consolidadas nos repositórios de Frontend, Bot, Arbitragem e Vision. Elas incluem melhorias grandes no dashboard, mercados, portfólio, autenticação por carteira, arbitragem P2P/Polymarket e rotas entre os serviços. Portanto, essas partes devem ser tratadas como **em desenvolvimento**, mesmo quando o código já parece completo.

## 2. Estrutura técnica do projeto

### Frontend e backend da aplicação

O repositório `AgonTrade_Frontend` contém:

- Aplicação web em Dioxus;
- Build mobile Android da plataforma;
- Backend/BFF que serve a aplicação e faz a ponte com os demais serviços;
- Cadastro, login, identidade, perfil, 2FA, OAuth e carteira;
- Pagamentos, marketplace, afiliados, revenda e administração;
- Landing pages, blog, SEO, suporte e páginas legais;
- Dashboards de bots, arbitragem, mercados, opções, portfólio e on-chain.

### Motor principal de trading

O repositório `AgonTrade_Bot` contém:

- Criação e execução dos bots;
- Integrações com corretoras;
- Gestão de risco e reconciliação de ordens;
- Backtest, walk-forward, Monte Carlo e relatórios de pesquisa;
- Estratégias, indicadores, ML e filtros de mercado;
- Portfólio, rebalanceamento, DCA, ordens limite, sniper e copy trading;
- Opções, fundos, organizações e recursos empresariais;
- Dados de mercado, scanner e leitura de gráficos;
- APIs REST, WebSocket, gRPC, GraphQL, Product API e webhooks;
- Integrações EVM e Solana.

### Arbitragem

O repositório `AgonTrade_Arbitrage` contém:

- Arbitragem entre corretoras centralizadas;
- Funding e cash-and-carry;
- Spread entre perpétuos;
- Arbitragem triangular;
- DEX contra CEX;
- Stablecoins;
- Scanner e bots em paper para P2P;
- Polymarket e outros mercados de previsão;
- Gestão de risco, simulação de fills, latência, telemetria e execução.

### Produtos e integrações adicionais

- `AgonTrade_Agent`: agente de IA e ferramentas de integração com a plataforma;
- `AgonTrade_Vision`: aplicativo que lê imagens de gráficos e executa o scanner sobre os dados extraídos;
- `AgonTrade_Telegram`: controle da conta e consulta de dados pelo Telegram;
- `AgonTrade_Discord`: controle da conta e consulta de dados pelo Discord;
- `trading_bot_smart_contract`: contratos e integração EVM;
- `solana_program`: programa Anchor para cofres, swaps, risco e liquidação em Solana;
- Infraestrutura em Docker Compose, Dokploy, Helm, Kubernetes e Terraform;
- Monitoramento com Netdata/UptimeRobot e testes de carga com k6.

## 3. Inventário das funcionalidades

### 3.1 Conta, login, perfil e segurança

**O que existe:**

- Cadastro por e-mail e senha;
- Verificação de e-mail e recuperação de senha;
- Sessões com access token e refresh token;
- 2FA/TOTP;
- Login com Google, X e Discord;
- Login, vínculo e confirmação de ações sensíveis por carteira;
- Exportação e exclusão de dados;
- Consentimentos e preferências de comunicação;
- Configuração de notificações;
- Controles administrativos adicionais para logins suspeitos;
- Criptografia de credenciais e chaves de API.

**O que falta concluir:**

- Configurar `X_CLIENT_ID`, `X_CLIENT_SECRET` e as URLs de callback no painel do X;
- Testar cadastro, login, vínculo de conta e recuperação em produção para Google, X, Discord e carteira;
- Confirmar que exclusão, exportação, consentimento e 2FA funcionam em todos os tipos de conta;
- Corrigir referências antigas de domínio e marca nos arquivos de deploy e e-mail;
- Configurar captcha de produção sem depender do comportamento fail-open;
- Fechar a política de rotação e recuperação das chaves mestras de criptografia.

**Conclusão importante:** o login pelo X não precisa mais ser desenvolvido do zero. O fluxo OAuth 2.0 com PKCE já existe no código; faltam configuração e teste integrado.

### 3.2 Bots de trading

**O que existe:**

- Criação, edição, listagem, início, pausa, parada e exclusão de bots;
- Dashboard e terminal de bots;
- Importação e configuração por JSON;
- Histórico, ordens, métricas, analytics e log de decisões;
- Tamanho fixo, percentual do saldo, notional e dimensionamento por risco;
- Spot, futuros e algumas operações on-chain;
- Filtros por volatilidade, volume, regime e sentimento;
- Stop, take profit, trailing, limites de perda e proteções de exposição;
- Execução distribuída e recuperação de bots a partir de armazenamento compartilhado;
- Simulação/paper trading e modo real controlado por gates.

**Estratégias presentes no produto ou na pesquisa:**

- Signal por indicadores;
- Grid;
- Donchian Breakout;
- Funding Yield / cash-and-carry;
- Funding Fade;
- Market Making;
- Drawdown Shield;
- Balanced Shield;
- Estratégias defensivas e de preservação de capital;
- Estratégias de opções;
- Estratégias auxiliares de DCA, ordens limite, copy trading e sniper.

**O que falta concluir:**

- Teste de ponta a ponta por estratégia e por corretora;
- Testes de reinício durante uma ordem, partial fill, timeout ambíguo e reconciliação;
- Impedir duplicação nos workers de DCA, ordens limite e copy trading quando houver mais de uma réplica;
- Confirmar que todos os caminhos de criação — interface, JSON, API, Telegram, Discord, preset e marketplace — respeitam os mesmos gates de risco;
- Fechar o P&L/cost basis de operações em CEX antes de usar esse número para taxa de performance ou relatório fiscal;
- Separar claramente no produto estratégia disponível, experimental, reprovada e validada;
- Concluir e validar as novas rotas que o dashboard usa diretamente para métricas, ML e estado das estratégias.

### 3.3 Pesquisa e teste de desempenho

**O que existe:**

- Backtest histórico;
- Walk-forward com múltiplas janelas;
- Monte Carlo;
- Sharpe probabilístico e deflacionado;
- Comparação com buy-and-hold;
- Análise por regime de mercado;
- Pesquisa com GPU;
- Relatórios reproduzíveis e exportação;
- Biblioteca extensa de resultados positivos e negativos.

**O que os resultados atuais indicam:**

- Milhões de combinações de indicadores não produziram um sinal direcional robusto e generalizável;
- Market making foi reprovado nas condições testadas;
- Grid é situacional e depende de mercado lateral;
- Donchian funciona principalmente como proteção/participação em tendências específicas;
- Drawdown Shield é uma ferramenta de redução de risco, não uma promessa de superar buy-and-hold;
- Funding Fade continua restrito a paper/revalidação fiel à execução;
- A maior parte das estratégias de opções não apresentou evidência suficiente;
- Algumas infraestruturas de alocação são tecnicamente boas, mas prematuras sem um conjunto maior de estratégias validadas.

**O que falta concluir:**

- Medir custo, fila e retenção das pesquisas em produção;
- Isolar o compute pesado do caminho de execução ao vivo;
- Publicar uma metodologia única de validação;
- Atualizar automaticamente presets e marketplace quando uma estratégia perder a validação;
- Concluir holdouts ainda devidos nas estratégias que passaram nas primeiras etapas;
- Evitar qualquer linguagem que transforme resultados de pesquisa em promessa de lucro.

### 3.4 Gestão de risco e segurança de execução

**O que existe:**

- Limites por usuário, bot, símbolo, posição e perda diária;
- Circuit breakers e kill switches;
- Reconciliação de ordens pendentes;
- Idempotência em caminhos principais;
- Leases para parte da execução distribuída;
- Confirmação de risco antes de habilitar modo real;
- Verificação de permissões de saque em parte das exchanges;
- Criptografia das credenciais;
- Logs de decisões e eventos de execução.

**O que falta concluir antes de dinheiro real amplo:**

- Tornar lease distribuído obrigatório em todos os workers capazes de criar ordens;
- Ligar e testar o modo estrito de chaves sem saque;
- Exercitar falha do Valkey, failover, reinício e indisponibilidade da exchange;
- Confirmar cancelamento e fechamento de posições em cada adapter;
- Testar kill switch global e por usuário em ambiente semelhante a produção;
- Completar a trilha de auditoria financeira e a política de retenção;
- Definir resposta a incidentes e processo de reconciliação diária.

### 3.5 Corretoras e venues

O código contém adapters ou superfícies para Binance Spot, Binance Futures, Coinbase, Kraken, KuCoin, CoinEx, CoinW, MEXC, OKX, Bybit, Bitget, BloFin, Hyperliquid, GMX V2, PancakeSwap, SushiSwap e integrações on-chain.

Isso não significa que todas tenham a mesma cobertura. Lacunas conhecidas:

- Kraken Futures aparece no modelo, mas a factory principal bloqueia sua criação como não implementada;
- Bybit ainda não possui WebSocket de kline no adapter atual;
- Bitget é descrita como execution-only para parte do copy trading e não possui kline WebSocket;
- CoinEx e KuCoin têm lacunas no suporte de alavancagem;
- Consulta de ordem on-chain ainda possui caminhos não implementados;
- A checagem de permissão de saque não é completa em todas as exchanges;
- A documentação antiga lista menos exchanges que o código atual.

**Necessidade:** criar uma matriz única por exchange contendo dados, spot, futuros, WebSocket, tipos de ordem, leverage, testnet, copy trading, paper, live, fechamento, reconciliação e verificação de permissão de saque.

### 3.6 Arbitragem

**O que existe:**

- Painel e terminal próprios;
- Arbitragem CEX contra CEX;
- Scanners de funding, perp spread, triangular, DEX/CEX, stablecoin e volatilidade;
- Simulação de fills, taxas, gás, profundidade, latência e sobrevivência da oportunidade;
- Risk gates e live mode bloqueável;
- P2P screener e bots em paper;
- Polymarket/prediction scanner, bots em paper, métricas e controles de risco;
- Fluxo rápido em desenvolvimento para iniciar lado a lado um teste P2P e um teste Polymarket, sempre em paper;
- Registro de oportunidades e desempenho teórico.

**O que falta concluir:**

- Rodar os testes P2P e Polymarket por tempo suficiente para medir frequência, margem líquida, capital necessário e falsos positivos;
- Deixar explícito que resultado de paper é teórico e não P&L realizado;
- Corrigir e validar todos os caminhos de fechamento antes de arbitragem live;
- Validar as duas pernas, partial fills, slippage, saldo preso e rebalanceamento entre exchanges;
- Decidir quais scanners justificam o custo de banda e infraestrutura;
- Manter workers caros opt-in; uma execução anterior consumiu dezenas de GB em poucas horas;
- Validar depósitos, saques, regras geográficas, KYC e risco operacional do P2P;
- Manter a execução real do Polymarket atrás de flags e testes específicos.

### 3.7 Mercados, dados e scanner

**O que existe:**

- Workspace de mercados;
- Mais de quarenta ferramentas de analytics;
- Funding, open interest, liquidações, fluxo de ordens, posicionamento e comparação entre venues;
- Scanner de sinais e oportunidades;
- Tom de notícias com corpus e taxa de erro publicada;
- Dados marcados como observados, derivados ou modelados;
- Cobertura e limitações transportadas junto com cada resposta;
- Fallback em desenvolvimento para buscar open interest e funding diretamente da venue quando o coletor local não possui histórico;
- Ferramentas gratuitas de risco, journal, portfólio e chart reader.

**O que falta concluir:**

- Publicar e operar o `live_collector` com diretório persistente, cache e monitoramento;
- Garantir que ausência de dado apareça como `no_data`, nunca como zero;
- Validar freshness, rate limit e cobertura por venue;
- Integrar por completo as novas telas ao BFF e testar os caminhos anônimos e autenticados;
- Definir quais dados serão gratuitos, atrasados ou exclusivos de plano;
- Não apresentar mapas de liquidação modelados como dados observados.

**Fora de escopo por decisão atual:** chat de IA que prevê preço, impacto de notícia sem estudo de evento, rastreamento de baleias por endereço sem indexador e ferramentas de desenho semelhantes ao TradingView.

### 3.8 Portfólio, automações e alertas

**O que existe:**

- Holdings em CEX e on-chain;
- Inclusão, edição, remoção e sincronização de posições;
- Visão de oportunidades e simulação;
- Planos de rebalanceamento;
- DCA;
- Ordens limite;
- Alertas de preço, P&L, drawdown e mercado;
- Webhooks e gatilhos;
- Sniper e outras automações específicas;
- Notificações por e-mail, Telegram e Discord.

**O que falta concluir:**

- Finalizar e testar as novas rotas BFF de holdings, oportunidades e rebalanceamento;
- Confirmar execução idempotente dos planos;
- Testar permissões e isolamento por usuário/organização;
- Definir quais automações podem operar live no lançamento;
- Validar entrega, retry, unsubscribe e rate limits de alertas;
- Manter automações de maior risco em paper até passarem pelos mesmos controles dos bots principais.

### 3.9 Opções

**O que existe:**

- Dashboard de opções;
- Integração principalmente com Deribit;
- Registro, pesquisa, backtest e gestão de posições;
- Pricer, estruturas multi-leg, risk gates e processos de fechar/rolar;
- Pesquisa de VRP, straddle e iron condor.

**O que falta concluir:**

- Manter a funcionalidade como pesquisa/paper enquanto a amostra for pequena;
- Validar execução multi-leg e risco de ficar com uma perna aberta;
- Testar expiração, exercício, liquidez, margem e fechamento emergencial;
- Não promover a estratégia de iron condor como comprovada: o resultado documentado possui apenas 15 trades independentes e não atravessou um crash de volatilidade;
- Decidir se opções permanece no produto inicial ou entra em uma fase posterior.

### 3.10 Presets, marketplace e copy trading

**Presets:**

- Existe uma biblioteca de estratégias e presets;
- Há descrições de regime, validação, risco e comparação;
- O formato precisa ser adaptado ao Builder e às novas estratégias;
- Presets devem ser tratados como configurações copiáveis, não como garantia de resultado.

**Marketplace — estado real do código:**

- CRUD, publicação, busca, filtros, ratings, reviews e moderação;
- Cópia gratuita de configuração;
- Licenças e snapshots das permissões;
- Compra paga com checkout hospedado;
- Regra atual de 20% para a plataforma e 80% para o criador;
- Ledger de ganhos do criador, reembolso/chargeback e solicitação de saque;
- Gate que exige verificação do motor para vender estratégia paga;
- Motor de verificação com walk-forward e registro compartilhado no Postgres.

**O que falta concluir no marketplace:**

- Testar de ponta a ponta publicação, validação, compra, webhook repetido, licença, cópia, reembolso, chargeback e saque;
- Confirmar que nenhum número auto informado é apresentado como verificado;
- Criar ou finalizar o perfil público do criador;
- Definir impostos, termos da licença, moderação, disputas e responsabilidade;
- Decidir se a taxa 20%/80% é a política comercial definitiva;
- Só então reclassificar o marketplace de “parcial” para publicável.

**Copy trading:**

- Há cópia de configuração e também estruturas de copy trading ao vivo;
- O comportamento muda por venue e parte da documentação se contradiz;
- É necessário publicar uma matriz dizendo quando é snapshot, simulação ou espelhamento ao vivo;
- Copy ao vivo exige controles de risco do seguidor, limites de latência, tratamento de slippage e comportamento quando líder e seguidor possuem saldos diferentes.

### 3.11 Planos, cobrança e pagamentos

**O que existe no código:**

- Tiers Free/Starter ou Basic, Pro, Advanced, VIP, Fund e Enterprise;
- Limites por bots, pesquisas, volume e recursos;
- Stripe, Paddle, FastSpring, dLocal, Asaas, MercadoPago e pagamentos em cripto;
- Roteamento de provedor por região;
- Webhooks idempotentes, cancelamento, expiração, reembolso e disputa;
- Cupons e notices de renovação;
- Estrutura para impostos e pagamentos locais na América Latina.

**Estado atual:** pricing e checkout de assinatura estão deliberadamente desativados em várias rotas e páginas por `PRICING-DISABLED`. Além disso, os nomes, preços e limites não são consistentes entre frontend, backend e documentos.

**O que falta concluir:**

- Decidir o modelo comercial e os tiers finais;
- Criar uma única fonte versionada para preço, limite e entitlement;
- Reativar pricing somente depois de testar o ciclo inteiro de cobrança;
- Implementar/validar fallback de vínculo de assinatura Stripe quando faltar `user_email` no metadata;
- Definir Pix/Asaas, emissão de NFS-e, impostos, reembolso e suporte no Brasil;
- Endurecer o pagamento cripto e definir quais moedas/redes serão aceitas;
- Concluir cadastro fiscal e obrigações fora do código;
- Manter taxa de performance desligada até haver parecer jurídico, P&L correto, high-water mark auditável e processo de contestação.

### 3.12 Afiliados

**O que existe:**

- Link e código de indicação;
- Árvore com até três níveis;
- Registro de comissões sobre o valor realmente pago, descontados cupom e imposto;
- Saldo, histórico, analytics e saques;
- Reversão de comissão em reembolso/chargeback;
- Painel administrativo.

**Inconsistência que precisa ser decidida:**

- A descrição do negócio informa **60% / 15% / 5%**;
- O padrão real do código é **60% / 10% / 5%**;
- Os arquivos de ambiente do Dokploy usam `0.10,0.05,0.02`, mas o parser aceita apenas inteiros. Esses valores são descartados e o sistema volta silenciosamente ao padrão 60/10/5.

Antes do lançamento é necessário decidir a regra correta, corrigir parser/configuração, escrever testes e confirmar se a soma das comissões é sustentável junto com taxas de pagamento, impostos, suporte e margem da empresa.

### 3.13 Revenda

**O que existe:**

- Cadastro e aprovação de revendedor;
- Whitelist;
- Compra em lote por tier;
- Descontos por quantidade;
- Créditos de licenças por plano;
- Links de venda, consumo da licença, renovação e analytics;
- Checkout e reconciliação de sessões de compra.

**O que falta concluir:**

- Reativar a interface, hoje afetada por `PRICING-DISABLED`;
- Testar compra, concessão, consumo, cancelamento e renovação;
- Definir preços e descontos definitivos;
- Definir contrato, fraude, chargeback, suporte e responsabilidade do revendedor;
- Garantir que a margem de revenda não conflite com o programa de afiliados.

### 3.14 Organizações, fundos e enterprise

**O que existe:**

- Organizações e membros;
- RBAC, desks, governança e auditoria;
- SAML/SSO e SCIM;
- API keys de organização, branding e webhooks;
- Recursos de SLA e relatórios;
- Fund Manager, múltiplas contas e estrutura para taxa de performance;
- Helm e Terraform para infraestrutura dedicada por tenant;
- Arquitetura blue/green e exemplos de deploy empresarial.

**O que falta concluir:**

- Testes integrados de isolamento entre organizações;
- Teste real de SSO, SCIM, RBAC e trilha de auditoria;
- Aplicar e validar Terraform/Helm em AWS real; hoje os templates apenas renderizam e validam localmente;
- Definir suporte, SLA, custo e processo de provisionamento;
- Parecer jurídico para gestão de múltiplas contas, fundos e taxa de performance;
- Consentimento verificável do cliente e governança de operações;
- Teste de recuperação, backup e encerramento de tenant.

### 3.15 Agente de IA, API e mensageria

**O que existe:**

- Product API para integrações externas;
- Chaves de API específicas para agentes;
- MCP, REST, gRPC, GraphQL, WebSocket e webhooks;
- Agente com Groq/OpenRouter;
- Telegram e Discord com login, bots, ordens, risco, portfólio, alertas, billing, organizações, swaps e mercados.

**O que falta concluir:**

- Documentar uma superfície pública estável e versionada;
- Completar ou assumir oficialmente que GraphQL não terá paridade com REST;
- Remover da oferta endpoints de quote/swap que ainda retornem valores ou status sintéticos;
- Substituir registros de token mockados nos módulos de carteira do Telegram e Discord;
- Testar permissões, vazamento de segredo, revogação de sessão e delivery em produção;
- Definir rate limits, SLA e planos da API;
- Manter o agente como interface de suporte e operação estruturada, não como gerador de previsão de preço.

### 3.16 EVM e outras redes compatíveis

**O que existe:**

- Registry multichain;
- Swaps e adapters on-chain;
- Contratos para execução e arbitragem;
- Integração com agregadores;
- GMX V2, PancakeSwap e SushiSwap;
- Configuração de várias redes EVM.

**O que falta concluir:**

- Validar quote, assinatura, broadcast, confirmação e histórico com transações reais mínimas;
- Remover qualquer resposta sintética do caminho público;
- Auditoria externa dos contratos antes de receber capital relevante;
- Threat model, monitoramento, pausa de emergência e runbook de incidentes;
- Confirmar quais redes serão oficialmente suportadas no primeiro lançamento.

### 3.17 Solana

**O que existe:**

- Programa Anchor `epochal_swap`;
- Cofre por usuário, configuração de risco, high-water mark e performance fee;
- Jupiter para swaps;
- Jito opcional para proteção de execução;
- Pyth opcional como oracle;
- Dashboard e endpoints no Bot;
- Treasury indexer;
- Build Android e documentação técnica.

**O que falta concluir:**

- Revisão completa do programa e integração;
- Auditoria externa antes de mainnet aberta;
- Persistir o treasury indexer, hoje parcialmente em memória;
- Completar endpoints usados pelo agente para ler cofre e alterar risco;
- Tratar o edge case de depósitos após definição do high-water mark;
- Testar devnet e depois mainnet com limites mínimos;
- Definir se performance fee será usada; juridicamente e contabilmente ela continua bloqueada.

### 3.18 Stellar e Starknet

As duas integrações possuem planos técnicos detalhados, mas **nada foi implementado ainda**.

Elas devem permanecer futuras até existir pelo menos uma destas condições:

- Demanda comprovada de clientes;
- Grant que cubra desenvolvimento e auditoria;
- Motivo comercial claro que não seja apenas aumentar a lista de redes.

### 3.19 Vision e aplicativos

**O que existe:**

- App Vision para Android;
- Captura de câmera ou screenshot;
- Extração de candles e escala de preço;
- Padrões, indicadores, suportes, resistências e plano com invalidação;
- Quality score e limitações explícitas;
- Mercados, notícias, aprendizado e conta;
- Português, inglês, espanhol e francês;
- Histórico local sem armazenar a imagem no servidor;
- APKs já gerados.

**O que falta concluir:**

- Build final reproduzível e assinado;
- Política de privacidade específica;
- Analytics e crash reporting;
- Testes em aparelhos reais e versões diferentes do Android;
- Publicação na Play Store;
- Operar o modelo do chart reader no backend;
- Decidir suporte e ciclo de atualização.

iOS permanece futuro porque build e distribuição exigem ambiente macOS e processo da App Store/TestFlight.

### 3.20 Infraestrutura, deploy e operação

**O que existe:**

- Docker Compose e Dokploy;
- Estrutura blue/green;
- Helm/Kubernetes;
- Terraform para tenants empresariais;
- Postgres, Cassandra e dois usos de Valkey;
- TLS de banco documentado;
- Netdata, UptimeRobot e health checks;
- Alertas de CPU, RAM, disco e containers;
- Scripts de load test HTTP e capacidade de bots;
- Limites de CPU e memória por serviço;
- Documentação de backup e operação.

**O que falta concluir:**

- CI próprio para format, lint, testes, build, auditoria e imagens;
- Staging separado e promoção controlada até produção;
- Rollback exercitado;
- Teste real e registrado de restauração de Postgres, Cassandra e Valkey;
- Configurar alertas e webhooks reais;
- Teste de estabilidade por 24–72 horas;
- Teste com credenciais reais e limites mínimos;
- Confirmar a necessidade e o estado da migração Cassandra;
- Corrigir documentação e compose que ainda misturam marcas, domínios e imagens de datas diferentes;
- Definir processo de release para que código local, imagem e ambiente implantado sejam rastreáveis;
- Manter arbitragem e coletores caros desligados por padrão quando não estiverem sendo usados.

## 4. O que precisa ser feito antes do roadmap de crescimento

Estes itens não são novas funcionalidades; são a consolidação do que já existe.

### Bloqueadores de produto e dinheiro real

1. Consolidar e testar as alterações locais atuais.
2. Criar uma matriz real de funcionalidades por rota, ambiente, teste e evidência.
3. Criar uma matriz de capacidade por exchange.
4. Corrigir duplicação potencial em workers distribuídos.
5. Validar ordem, partial fill, cancelamento, reinício, reconciliação e fechamento.
6. Concluir a segurança e rotação das credenciais.
7. Unificar planos, preços, limites e entitlements.
8. Decidir e corrigir a regra de afiliados.
9. Testar cobrança, cancelamento, reembolso, disputa, expiração e downgrade.
10. Concluir termos, privacidade/LGPD, aviso de risco, impostos e parecer sobre execução por API.
11. Implantar CI, staging, observabilidade, backup e restauração.
12. Remover ou bloquear mocks, stubs e respostas sintéticas de superfícies públicas.

### Conclusões de produto de curto prazo

1. Rodar P2P e Polymarket em paper e publicar os resultados honestos.
2. Adequar presets ao novo Builder.
3. Publicar mercados/scanner com dados e cobertura corretos.
4. Finalizar os fluxos de portfólio e rebalanceamento em desenvolvimento.
5. Configurar e testar login pelo X.
6. Definir o escopo comercial inicial: quais bots, estratégias, exchanges e automações entram.
7. Escolher se o primeiro lançamento será gratuito/paper-first antes de liberar cobrança e live.

## 5. Funcionalidades que devem ficar para depois

- Marketplace amplamente aberto e copy trading ao vivo;
- Taxa de performance;
- Fund Manager com clientes reais;
- Cofres Solana públicos com capital relevante;
- Infraestrutura enterprise dedicada em produção;
- White-label com SLA;
- Vision publicado em lojas e versão iOS;
- Stellar;
- Starknet;
- Novas chains sem demanda comprovada;
- Market making como produto comercial;
- Indexador próprio de baleias;
- Chat preditivo de mercado;
- Ferramentas de desenho semelhantes a uma plataforma de charting completa.

## 6. Decisões que o roadmap precisará registrar

1. Qual é o produto principal do primeiro lançamento: bots, arbitragem, pesquisa ou uma combinação limitada?
2. O lançamento começa apenas com paper trading ou também com execução real controlada?
3. Quais estratégias podem ser apresentadas como validadas?
4. Quais exchanges entram oficialmente no lançamento?
5. Quais são os tiers, preços e limites finais?
6. Afiliados serão 60/15/5, 60/10/5 ou outra divisão?
7. Marketplace fica gratuito inicialmente ou abre venda paga?
8. A taxa do marketplace permanece 20% para a plataforma e 80% para o criador?
9. Quais provedores de pagamento serão usados no Brasil e fora dele?
10. Qual domínio e estrutura de marca serão definitivos?
11. Organizações e fundos serão vendidos como produto ou apenas apresentados como futuro?
12. Cassandra continua sendo parte necessária da arquitetura ou será reduzida?
13. Quais redes EVM e recursos Solana serão publicamente suportados?

## 7. Evidência e limitações deste levantamento

Foram analisados os repositórios de Frontend, Bot, Arbitragem, Agent, Vision, Telegram e Discord, além dos contratos, páginas, módulos de API, documentos de pesquisa, planos de produto, infraestrutura, deploy, monitoramento e arquivos de configuração.

Também foi executada uma verificação manual das suítes dos três repositórios principais sobre o estado local encontrado:

- Motor de bots: **1.156 testes aprovados, 0 reprovados e 6 ignorados**;
- Arbitragem: **731 testes aprovados, 0 reprovados e 8 ignorados**;
- Frontend/BFF: os **194 testes do backend** e os **2 testes de rotas** passaram, mas a biblioteca do frontend terminou com **213 aprovados e 1 reprovado**. A falha está em `branding::tests::css_override_emits_accent_variants_and_glow`, por diferença no valor esperado do CSS de glow da marca;
- A compilação do frontend também emitiu aproximadamente **1.100 warnings**, principalmente código não utilizado em targets diferentes, variáveis capturadas e chaves de tradução duplicadas/inalcançáveis. Isso não impede sozinho o build, mas precisa entrar como dívida técnica e ser reduzido antes de usar warnings como gate de CI.

Como o projeto não possui CI próprio e algumas suítes são pesadas, esses resultados devem ser repetidos em um pipeline reproduzível.

Este inventário diferencia presença de código de prontidão comercial. Uma rota, tela ou adapter existente não deve ser anunciado como pronto enquanto não houver teste integrado, configuração de produção e evidência operacional.
