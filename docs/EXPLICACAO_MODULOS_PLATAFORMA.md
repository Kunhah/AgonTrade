# AgonTrade — explicação dos módulos da plataforma

Este documento é um roteiro para explicar a AgonTrade a sócios, clientes ou parceiros. A AgonTrade é uma camada de pesquisa, validação, automação e controle sobre contas que o cliente mantém em corretoras e carteiras. Ela não promete lucro nem recebe custódia dos fundos.

## Visão em uma frase

> A AgonTrade ajuda o trader a encontrar uma oportunidade, testar uma estratégia, definir controles de risco, automatizar sua execução e acompanhar tudo em um só lugar.

Uma exchange é onde a ordem é executada e os fundos ficam custodiados. A AgonTrade é a estação de trabalho que organiza a decisão e a automação, podendo conectar mais de uma corretora.

## Como os módulos se conectam

```text
Corretoras e carteiras
          ↓
Mercados / Scanner / Opções ──→ Bots ──→ Automação e alertas
          ↓                       ↓
 Marketplace / Presets ──────────┘
          ↓
Perfil, plano e conexões ─→ acesso, segurança e limites
          ↓
Afiliado / Revenda ─→ distribuição comercial
          ↓
Organização e Fundos ─→ operação empresarial e gestão de equipes
```

## 1. Bots: criar, pesquisar e rodar

### O que é

É o núcleo da plataforma. Um bot é uma estratégia configurada para acompanhar um ativo e enviar ordens conforme regras predefinidas. Pode operar em simulação ou, quando o usuário decidir e estiver habilitado, na conta real conectada à corretora.

### Como funciona

1. O usuário escolhe corretora, ativo, estratégia e tamanho de posição.
2. Pode começar do zero, importar JSON, usar uma estratégia pesquisada ou copiar um preset do marketplace.
3. Antes de operar, roda backtest, Monte Carlo e walk-forward.
4. A estratégia recebe um relatório: aprovada, reprovada ou precisa de mais dados.
5. O usuário inicia o bot em simulação ou ao vivo e acompanha gráfico, histórico, análises, indicadores, configurações e ordens.
6. Pode parar, alterar, exportar dados ou publicar a estratégia no marketplace.

### Por que importa

O diferencial não é apenas automatizar uma ordem. É criar uma rotina disciplinada: pesquisar antes, limitar risco, executar regras sem emoção e registrar o que ocorreu. A comparação com buy-and-hold e a validação em períodos que o modelo não viu ajudam a evitar estratégias que só parecem boas no passado.

### Exemplo

Uma pessoa cria uma estratégia de compra em queda para ETH. Primeiro simula, verifica se o resultado supera ou não buy-and-hold no mesmo período e usa walk-forward para procurar sobreajuste. Só depois configura um limite de perda diária e decide se liga execução real.

### Estratégias disponíveis no Builder e evidência conhecida

O Builder atualmente oferece seis tipos de bot. Os resultados abaixo são históricos de pesquisa e **não são previsão de retorno**. Quando uma estratégia aparece como fraca, reprovada ou experimental, isso deve ser dito explicitamente; ela pode existir para pesquisa, simulação ou controle de drawdown, e não como promessa de lucro.

| Estratégia | Como opera | Leitura dos testes |
|---|---|---|
| Signal | Combina indicadores configuráveis para comprar ou vender | Indicadores direcionais puros não passaram no teste rigoroso; 0 de 400 configurações passaram no holdout bloqueado. |
| Grid | Compra em níveis abaixo e vende em níveis acima | Útil em faixa lateral e como redução relativa de drawdown; não superou o filtro de sobreajuste. |
| Funding Yield / Cash-and-Carry | Compra spot e vende perpétuo para buscar funding | Pesquisa de funding carry como produto de renda mostrou resultado líquido próximo de zero ou negativo; não deve ser vendido como yield. |
| Funding Fade | Opera contra funding excessivamente congestionado | Resultado histórico promissor, mas requer nova auditoria fiel à execução; permanece em paper/simulação até essa revalidação. |
| Market Making | Mantém cotações de compra e venda e gere inventário | Reprovou: seleção adversa foi maior que o spread capturado, inclusive antes das taxas. |
| Donchian Breakout | Entra em rompimentos de canal e sai em rompimentos contrários | Ajuda a reduzir perdas em quedas, mas falha em lateralização e não passou no ajuste contra testes múltiplos. |

#### 1. Signal — sinais por indicadores

É o modo padrão, dirigido por indicadores como RSI, MACD, médias móveis, VWAP, Bandas de Bollinger e volume. O usuário escolhe períodos, pesos, limiares, stop e tamanho de posição; o motor transforma essa configuração em sinais de compra, venda ou permanência fora do mercado.

O resultado importante é negativo: os testes de timing direcional com EMA, MACD, RSI, Bollinger e Ichimoku tiveram **0 aprovações em 400 testes com holdout bloqueado**, com Sharpe deflacionado próximo de zero. Isso não significa que a tela ou os indicadores sejam inúteis para análise; significa que não há evidência para prometer que uma combinação genérica desses indicadores produza retorno sistemático depois de custos.

Há uma distinção útil: a biblioteca de pesquisa também contém uma configuração específica de **reversão à média com filtro de volatilidade**. Ela só compra quedas quando a volatilidade está alta e sobreviveu em 28 de 35 altcoins em pelo menos 4 de 5 folds. Essa configuração é um template pesquisado, não uma validação de todo bot `Signal` criado livremente pelo usuário.

#### 2. Grid — captura de oscilação em spot

O grid posiciona ordens de compra em níveis iguais ou definidos abaixo do preço atual. Quando uma compra executa, uma venda é posicionada no nível seguinte acima; quando a venda executa, uma nova compra pode ser posicionada abaixo. Ele busca capturar oscilações de “comprar baixo e vender alto” dentro de uma faixa.

O risco é estrutural: numa alta forte, o bot vende o inventário cedo e fica para trás; numa queda persistente, acumula ativo que continua caindo até atingir a proteção ou o limite da faixa. Por isso, é uma estratégia de reversão à média com viés comprado, e buy-and-hold é seu benchmark correto.

Nos testes por regime, um grid amplo de ±40%, já líquido de taxas, foi melhor que buy-and-hold em lateralização (**+18,7% contra +14,2% ao ano**) e em queda (**−52,9% contra −194% ao ano**). Em alta forte, ficou atrás (**+52,0% contra +281,9% ao ano**) porque limita a própria alta. O resultado não passou no ajuste por testes múltiplos; deve ser apresentado como ferramenta de faixa e de redução de drawdown, não como alpha validado.

#### 3. Funding Yield / Cash-and-Carry — coleta de funding, neutra ao preço

Nesta estrutura, o usuário compra o ativo no mercado spot e vende o contrato perpétuo equivalente. A ideia é reduzir a exposição à direção do preço e receber funding quando o lado vendido o recebe. É uma estratégia de duas pernas: precisa de capital, execução e controle de margem nos dois mercados.

Ela tem riscos próprios: mudança de funding, diferença de base, taxas, slippage, liquidação da perna de futuros, falha de hedge e risco operacional entre venues. Ser “neutra ao preço” não significa ser livre de risco.

O resultado de pesquisa para funding carry como produto de renda foi **aproximadamente zero a negativo líquido, abaixo de T-bills**. Portanto, não há base para descrevê-la como rendimento estável. No Builder, a execução real permanece bloqueada enquanto a estratégia é validada; o uso adequado é paper/simulação e análise de custos.

#### 4. Funding Fade — reversão de funding congestionado

Funding fade busca operar contra um funding muito extremo: quando o mercado está excessivamente posicionado em uma direção, procura se beneficiar de uma reversão desse congestionamento. Diferentemente do cash-and-carry, é uma estratégia direcional em perpétuos.

O histórico de pesquisa registrou resultado promissor para BTC/ETH: **t = 3,36** e **Sharpe líquido aproximado de 1,15**. A condição mais favorável foram reversões de posicionamento congestionado, inclusive em cascatas de liquidação. A falha principal foi uma tendência sustentada sem reversão: em 2025, o resultado chegou a **−74%**.

Há uma ressalva obrigatória: uma revisão posterior pediu auditoria mais fiel à execução. Até ela terminar, o funding fade deve ser tratado como **não confirmado para operação real** e mantido em paper/simulação, apesar do resultado histórico promissor.

#### 5. Market Making — cotações dos dois lados do livro

O bot mantém ordens limitadas de compra e venda ao redor do preço, tentando ganhar o spread. Quando uma ordem é executada, passa a administrar o inventário e reposicionar cotações. Em teoria, ele é menos uma aposta direcional e mais uma forma de prover liquidez.

Na prática, o grande risco é seleção adversa: a ordem do maker costuma executar justamente quando o mercado está prestes a se mover contra ela. O teste do maker baseado em barras foi negativo em todos os regimes: a borda bruta ficou entre **−1,4 e −0,2 bps por execução antes das taxas**, o resultado líquido entre **−1,2 e −2,4 bps**, e o Sharpe deflacionado foi **−8,3**.

Logo, a versão atual deve ser tratada como experimental e de pesquisa. Para torná-la viável seria necessária uma mudança estrutural de execução — por exemplo, prioridade de fila, rebates ou uma modelagem de microestrutura — não apenas escolher melhor o regime de mercado.

#### 6. Donchian Breakout — rompimento de canal Turtle

O Donchian mede a máxima e a mínima de uma janela. O bot entra quando o preço rompe a faixa e sai quando rompe a faixa de saída em sentido contrário. A versão testada foi o modelo Turtle 20/10, long-only, com custos de ida e volta incluídos.

Sua força é sair para caixa em quedas prolongadas; sua fraqueza é a lateralização, na qual falsos rompimentos geram várias pequenas perdas. Em alta limpa, ainda pode subir, mas tende a entrar tarde e sair em correções, ficando atrás de simplesmente manter o ativo.

Nos testes por regime, em downtrend ele teve **−44% contra −194% ao ano** para buy-and-hold: perde menos, mas ainda perde. Em lateralização, teve **−44,6% contra +14,2% ao ano**, por causa dos whipsaws. Em alta, obteve **+165% ao ano**, mas abaixo de **+282%** do buy-and-hold. O Sharpe deflacionado foi **−0,87**; portanto, é ferramenta de defesa em bear market, não alpha comprovado.

## 2. Arbitragem

### O que é

Arbitragem é procurar diferenças de preço, funding ou condições de negociação entre corretoras e tentar capturar essa diferença depois de descontar taxas e custos.

### Como funciona

O terminal compara mercados e corretoras para mostrar oportunidades de spread ou funding. A análise considera preço de entrada e saída, taxas, profundidade do livro, liquidez e o risco de a oportunidade desaparecer antes da execução. Quando há uma oportunidade viável, o usuário pode estruturar as posições necessárias nas contas conectadas.

### Por que importa

Uma única exchange não mostra o mercado inteiro. A arbitragem faz sentido justamente porque compara venues diferentes. O valor da plataforma está em calcular resultado líquido, não só exibir um percentual que ignora taxa, slippage e profundidade.

### Exemplo

Se o funding de um perpétuo está muito alto em uma corretora e diferente em outra, o operador pode avaliar uma posição delta-neutra: comprado em um lado e vendido no outro. Antes de operar, verifica se o funding líquido ainda supera taxas e risco operacional.

### Cuidados ao explicar

Arbitragem não é lucro garantido. Spreads fecham rápido, ordens podem ter slippage, taxas variam e transferir capital entre exchanges pode levar tempo. A plataforma ajuda a medir e executar; não elimina esses riscos.

## 3. Mercados, Scanner e Opções

### Mercados

É a mesa de análise antes da execução. Reúne dados de preço, volume, derivativos, sentimento, notícias, leitura de gráfico, dimensionamento de posição e glossário. A função não é dar uma ordem automática de compra ou venda, e sim explicar o contexto da decisão.

Ela responde: **“o que está acontecendo com este ativo, agora, e em quais mercados?”** O usuário pode observar tendência, volume, open interest, funding, liquidez, fluxo de ordens, liquidações, notícias e comportamento entre exchanges. Antes de criar ou alterar um bot, isso permite verificar se o ativo está lateralizado, em tendência, pressionado por funding ou reagindo a um evento relevante.

Exemplo: antes de operar BTC, o usuário vê aumento de volume, open interest e funding. Se todos apontam para posicionamento muito congestionado, ele sabe que há risco de continuação, squeeze ou reversão — não uma certeza sobre a direção.

### Scanner

É um filtro automático de oportunidades. Em vez de examinar ativo por ativo, o usuário define regras — métrica, período, condição, valor e timeframe — e a plataforma lista os mercados que atendem a todos os critérios.

Pode procurar, por exemplo, pico de volume, volatilidade ATR, força de tendência por ADX, distância de SMA/EMA, posição nas Bandas de Bollinger, preço ou padrões de gráfico concluídos. Exemplo: “mostrar pares com aumento de volume, RSI abaixo de 30 e padrão de reversão no gráfico de quatro horas”.

O Scanner responde: **“quais ativos têm agora as condições que eu defini?”** Ele não é recomendação nem promessa; reduz o universo para candidatos que merecem investigação em Mercados, simulação e gestão de risco antes de qualquer ordem.

### Opções

É o módulo para analisar e operar contratos de opções. Uma opção dá ao comprador o direito, mas não a obrigação, de comprar ou vender um ativo por um preço definido até determinada data. Uma **call** dá direito de comprar; uma **put**, de vender. O preço do contrato é o prêmio; o preço acordado é o strike; a data final é o vencimento.

O usuário escolhe ativo e venue, consulta a cadeia de opções, avalia volatilidade implícita, risco e VRP (prêmio de risco de volatilidade), e monta uma ordem simples ou uma estratégia com várias pernas. Depois pode acompanhar posições, fazer hedge, rolar vencimentos ou fechar uma operação.

Opções permitem três usos principais: expressar uma visão de alta ou baixa com risco definido, proteger uma posição que o usuário já possui e montar estruturas para cenários de volatilidade. Exemplo: alguém com BTC pode comprar uma put como seguro contra queda; alguém que espera movimento forte, sem saber a direção, pode combinar call e put; uma estrutura multi-perna pode buscar receber prêmio, mas passa a carregar risco de cauda.

O resultado de pesquisa para a estrutura short-vol/VRP de put-skew iron condor foi **+18% ao ano líquido**, mas em apenas **15 trades independentes**, sem um crash de volatilidade na amostra. Por isso ela é **não ratificada**: não se deve dimensionar capital ou vender essa estrutura como estratégia comprovada, mesmo que a estatística histórica pareça boa.

### Por que importa

Esses três componentes conectam pesquisa a execução: o Scanner encontra candidatos, Mercados explica o contexto e o risco, e Opções oferece instrumentos mais precisos para expressar uma visão ou proteger uma posição. O bot ou a automação só deve entrar depois dessa cadeia de análise e validação.

## 4. Automação e alertas

### O que é

É a camada de regras e avisos da plataforma. Ela permite reagir a eventos mesmo quando o usuário não está olhando a tela.

### Como funciona

O usuário cria um gatilho, define uma condição e escolhe a ação:

- Enviar uma notificação;
- Executar uma ordem no bot escolhido, quando o plano permitir;
- Receber alerta por e-mail, Telegram, Discord ou no próprio site.

Também é possível gerar uma URL secreta para webhooks do TradingView. Quando o TradingView dispara um alerta com base em uma regra de gráfico, a AgonTrade recebe o evento e o encaminha ao bot configurado.

### Por que importa

Automação substitui acompanhamento manual repetitivo. Alertas dão visibilidade; os gatilhos transformam uma regra objetiva em ação consistente. O usuário continua responsável pelas condições e limites configurados.

### Exemplo

Um trader define: “se BTC romper este nível com volume, notifique-me”. Em outro caso, configura uma estratégia do TradingView para acionar uma ordem de um bot, com tamanho e limites já definidos.

## 5. Marketplace e Presets

### O que é

É o ambiente de descoberta e distribuição de estratégias. Presets são configurações prontas; o marketplace permite publicar, descobrir, comprar ou copiar estratégias.

### Como funciona

O usuário navega por estratégias considerando preço, licença, número de cópias e avaliações. Estratégias gratuitas são copiadas diretamente; as pagas precisam ser compradas. Em ambos os casos, a estratégia vira um bot na conta do comprador, onde pode ser revisada, simulada e ajustada.

Quem criou um bot pode publicá-lo, informando título, descrição, tipo, risco, preço e configuração. Há também presets baseados em fontes de pesquisa e estratégias em destaque.

### Por que importa

O usuário não precisa partir de uma tela em branco. Pode começar de uma ideia estruturada e adaptá-la à própria corretora, capital e tolerância a risco. Para criadores, o marketplace cria distribuição e possível receita.

### Cuidados ao explicar

Copiar uma estratégia não é copiar retorno. Desempenho passado é histórico, não previsão. Quem copia continua responsável por validar, simular e configurar risco para seu contexto.

## 6. Perfil, plano e conexões

### O que é

É a central da conta: identidade do usuário, segurança, cobrança, limites, integrações e dados pessoais.

### Como funciona

No perfil, o usuário pode:

- Consultar usuário, e-mail, status de confirmação e plano;
- Ativar autenticação em dois fatores (2FA/TOTP);
- Configurar canais de notificação e alertas de preço, PnL e drawdown;
- Ver consumo dos limites do plano;
- Fazer upgrade, gerenciar cobrança ou pagamentos em cripto;
- Conectar, editar, rotacionar ou revogar chaves de corretoras;
- Criar e revogar chaves de API para agentes de IA, quando elegível;
- Exportar dados ou solicitar exclusão da conta.

### Conexões com corretoras e carteiras

Em corretoras centralizadas, o usuário cria uma API na própria exchange e informa as credenciais à plataforma. As chaves são armazenadas de forma criptografada e podem ser rotacionadas ou revogadas. Em integrações por carteira, o usuário assina ações com a própria carteira.

Os fundos continuam na corretora ou carteira do cliente. A boa prática é usar chave com permissão somente de trade, sem saque, e com restrições de IP quando a exchange permitir.

### Por que importa

Esse módulo dá ao cliente controle sobre acesso, risco operacional e custo. O plano não é só cobrança: determina capacidade, como quantidade de bots, corretoras, pesquisas e recursos avançados.

## 7. Afiliado e Revenda

### Afiliado

O afiliado recomenda a plataforma e recebe um link de indicação. Quando uma pessoa indicada cria conta e paga, a venda é atribuída ao afiliado, que acompanha sua árvore de indicados, comissões, saldo, histórico e saques.

É adequado para criadores de conteúdo, comunidades e educadores que querem indicar a ferramenta sem comercializar licenças diretamente.

### Revenda

O revendedor atua de forma mais comercial. Ele se registra, gera links de revenda e pode comprar licenças com desconto para repassá-las aos clientes. As vendas são registradas no painel de ganhos, com análises, saldo, histórico e saque.

### Diferença em uma frase

> Afiliado ganha por indicação; revendedor compra e comercializa licenças.

### Por que importa

Esses programas criam canais de distribuição que não dependem apenas de mídia paga. Também permitem que consultores, comunidades e parceiros locais ofereçam a plataforma ao seu público.

## 8. Organização e Fundos

### Organização

É a versão empresarial da plataforma. Em vez de uma conta individual, uma empresa opera com estrutura compartilhada, controles administrativos e governança.

Uma organização pode ter membros com papéis e permissões diferentes — por exemplo, gestor, trader, analista e auditor. Também pode usar login corporativo SSO/SAML, personalização white-label, mesas de operação, limites de risco por mesa, webhooks, APIs, retenção de dados, auditoria e pesquisa interna.

### Fundos

Fundos são uma camada avançada para gestores que administram contas de clientes. O gestor cria um fundo, associa contas gerenciadas e só ativa uma conta para operação depois de obter consentimento explícito do cliente.

As estratégias devem ser validadas e, como padrão, começam em simulação. A plataforma permite acompanhar a performance agregada do fundo, sem confundir gestão de cada conta individual com a visão consolidada do gestor.

### Por que importa

Uma exchange resolve bem a conta individual, mas não a operação de equipe. Organizações e fundos acrescentam segregação de papéis, auditoria, governança e controles de risco — necessários quando mais de uma pessoa toma decisões ou quando há capital de terceiros.

### Ponto de responsabilidade

O módulo não substitui exigências jurídicas, regulatórias, contratuais ou de compliance aplicáveis a gestores e fundos. Ele é infraestrutura operacional; a organização continua responsável por permissões, consentimentos e obrigações legais.

## Fechamento: o valor da plataforma

O cliente não deve pagar apenas para “ligar um bot”. Para um bot simples em uma única exchange, a própria exchange pode bastar. O valor da AgonTrade aparece quando o usuário quer um processo mais completo:

1. Encontrar oportunidades entre mercados e corretoras;
2. Testar a estratégia com critérios mais rigorosos;
3. Definir risco e automatizar regras;
4. Centralizar operação, alertas e histórico;
5. Manter a custódia dos fundos nas próprias contas;
6. Escalar para equipe, organização ou fundo quando necessário.

> A AgonTrade não promete retorno. Ela oferece ferramentas para que o trader opere com mais evidência, disciplina e controle.

## Referências internas

- `docs/fluxos-usuario/atual-2026-10-02/TODOS-OS-FLUXOS.md`
- `PRODUCT.md`
- `docs/POSITIONING.md`
- `TradingResearchResults.md`
- `AgonTrade_Bot/docs/STRATEGY_PROFITABILITY_AUDIT_2026-07-16.md`
- `AgonTrade_Bot/docs/STRATEGY_REGIME_BREAKDOWN_2026-07-16.md`
