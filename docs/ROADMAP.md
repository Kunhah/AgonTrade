# Roadmap do Negócio — EpochalQuant

28 de setembro de 2026 (atualizado em 30 de setembro de 2026) · Pedro Cunha de Oliveira

Versão online (com diagrama): https://claude.ai/code/artifact/eaf675ed-b3e3-4be7-9097-ec590a011ac2

## Resumo em uma página

**A ideia central:** o EpochalQuant não vende lucro. Vende ferramentas para criar, testar com honestidade e automatizar estratégias de trading de cripto. É a única plataforma que diz ao usuário quando a estratégia dele não funciona.

**Onde estamos:** o produto está quase todo construído. Temos robôs de trading, validação walk-forward, marketplace, leitor de gráficos por foto (Vision), ferramentas de análise de mercado, bots de Telegram e Discord, swaps on-chain e duas marcas (EpochalQuant e Agon Trade). O que falta não é código novo. Falta ligar a cobrança, resolver o jurídico e trazer os primeiros clientes.

**Para onde vamos:** uma plataforma com dois produtos principais, o Terminal de Arbitragem e o Terminal de Robôs. Os dados são grátis ou baratos e atraem o público; a execução é paga. Em 12 meses, ser a referência em trading automatizado honesto para o público de língua portuguesa e espanhola.

**As 3 prioridades agora:**

1. **Poder cobrar com segurança.** Corrigir os bloqueios de segurança e cobrança da revisão de junho e fechar a parte jurídica (termos, riscos, LGPD).
2. **Conseguir os primeiros 100 clientes pagantes.** Lançar o canal no YouTube com o vídeo "3,5 milhões de backtests que falharam" e abrir a versão gratuita.
3. **Focar, não espalhar.** Parar de adicionar funcionalidades e novas blockchains até ter clientes usando o que já existe.

## Direção do negócio

**Decisão:** uma única plataforma técnica (login, chaves, cobrança e risco compartilhados) com **dois produtos vendidos separadamente**: o Terminal de Arbitragem e o Terminal de Robôs. A arbitragem começou como um serviço à parte e hoje está integrada; continua sendo atualizada no seu próprio repositório.

**Por que dois produtos:** quem faz arbitragem e quem roda robô são pessoas diferentes. O primeiro quer o spread líquido real, profundidade e velocidade. O segundo quer automatizar uma ideia e saber se ela funciona. Uma página que vende os dois confunde os dois.

**Como os dois se conectam:**

1. **Dados grátis ou baratos atraem o público.** Matrizes de funding e spread, painel de mercado, Vision e ferramentas grátis.
2. **Execução é o que se paga.** O botão "Executar" em cada linha, robôs ao vivo, posições automáticas.
3. **Validação honesta liga tudo.** Toda estratégia, de arbitragem ou de robô, passa pelo mesmo teste antes de usar dinheiro real.

**Estilo dos painéis:** muitos dados, organizados de forma simples. Matrizes (moeda × corretora, estratégia × par), tabelas largas com grupos de colunas, e todos os painéis ligados por uma única seleção. Os dois protótipos já existem: [Terminal de Arbitragem](https://claude.ai/artifact/K6gmQXcrPkFFLRLMidtQy7) e [Terminal de Robôs](https://claude.ai/artifact/XRs39uKeLKny2p9kYSUJr3).

**Para quem vendemos, em ordem:**

1. **Traders de arbitragem e funding** com US$ 10 mil a US$ 500 mil em corretoras. Pagam mais e valorizam precisão.
2. **Traders que querem automatizar com honestidade.** Chegam pelo YouTube e pelas ferramentas grátis.
3. **Parceiros marca branca** (modelo Agon Trade), depois que houver clientes reais.

**Para quem não vendemos:** iniciantes procurando "renda passiva". Esse mercado, como o da CryptoRobotics, vive de promessa de lucro, e nós não fazemos essa promessa.

## Produtos principais e argumentos de venda

Vendemos cinco coisas. As duas primeiras são o centro do negócio; as outras se apoiam nelas.

| Produto | Para quem | Argumento de venda | Como cobra |
| --- | --- | --- | --- |
| **Terminal de Arbitragem** | Quem caça funding e spreads | Do dado à execução no mesmo lugar: 45 corretoras conectadas, spread líquido depois de todas as taxas e da profundidade, e a posição de duas pernas aberta e gerenciada com as chaves do próprio usuário. A p2p.army para no alerta; nós executamos | Dados com atraso grátis; tempo real e alertas pagos; execução nos planos maiores |
| **Terminal de Robôs** | Quem quer automatizar uma estratégia | Cada robô comparado com simplesmente segurar o mesmo par, validação walk-forward, diário de decisões (inclusive quando não operou) e limites de risco visíveis | Plano Free no papel; liberação do modo real e capacidade nos planos pagos |
| **Drawdown Shield** | Quem segura cripto e tem medo de quedas | A estratégia com a validação mais forte da nossa pesquisa: reduziu a queda máxima de 74% para 46% em 18 de 18 moedas | Plano Pro |
| **Marketplace verificado** | Criadores e compradores de estratégias | Só se vende estratégia com resultados calculados pelo nosso motor, nunca autodeclarados | Comissão por venda |
| **API e marca branca** | Parceiros, fundos pequenos, agentes de IA | A plataforma inteira por API, ou com a marca do parceiro (como a Agon Trade) | Contrato mensal |

**Os 5 argumentos que usamos em toda venda:**

1. **Honestidade medida.** Todo número mostra de onde veio e o que o invalidaria. Mostramos quando uma estratégia falha.
2. **Sempre comparado com segurar.** Nenhum resultado aparece sem o buy-and-hold do mesmo período ao lado.
3. **Dado e execução juntos.** O concorrente de dados (p2p.army, DCT Alpha) não executa; o concorrente de robôs (3Commas, CryptoRobotics) mostra pouco dado.
4. **O dinheiro nunca sai da conta do cliente.** Operamos pelas chaves de API dele, só com permissão de trade, sem saque.
5. **Feito para a América Latina.** Português e espanhol, preço em moeda local, P2P em real e peso.

## Produtos gratuitos

Os produtos grátis são o nosso marketing. Cada um resolve um problema real sozinho, mostra a nossa honestidade na prática e termina num próximo passo dentro da plataforma.

| Produto grátis | O que faz | Como leva ao plano pago |
| --- | --- | --- |
| **EpochalQuant Vision** (app) | Tira foto de um gráfico e recupera os candles. Mostra padrões com erro de encaixe em vez de "87% de confiança", suportes, plano de operação com o que o invalidaria, notícias e mais de 40 ferramentas de mercado. Português, inglês, espanhol e francês | "Leve este plano para um backtest" e "rode isto como robô no papel" |
| **Trade Risk Card** (download) | Calculadora offline: tamanho de posição, perda máxima e alvo a partir da conta, entrada e stop | Captura o e-mail e entrega os guias de primeira semana |
| **Analisador de diário** | Recebe um CSV de trades fechados e dá um veredito honesto. Os dados ficam no navegador | Mostra o que o robô com validação faria diferente |
| **Backtest de carteira** | Testa uma carteira no navegador, sem enviar nada | Leva à validação walk-forward completa |
| **Leitor de gráfico (web)** | A mesma leitura do Vision, no site | Mesmo caminho do Vision |
| **Validação walk-forward** | Backtest, walk-forward em 5 segmentos e Monte Carlo no plano Free | Mais segmentos, buscas maiores e mais robôs nos planos pagos |
| **Dados dos terminais com atraso** | Matrizes de funding e spread, painel de mercado e P2P, com alguns minutos de atraso | Tempo real, alertas e o botão Executar são pagos |

**Regras para os gratuitos:**

- Cada ferramenta tem um limite diário grátis; criar uma conta grátis mantém o acesso. Isso já existe no site.
- Nunca "grátis por 7 dias". O grátis é permanente; o pago é para escalar.
- O Vision é o produto mais fácil de viralizar. Ele deve ir para as lojas de apps na Fase 2.

## Estratégias

A conclusão da nossa pesquisa (3,5 milhões de backtests e cinco rodadas de estudo) é simples: **num mercado de alta forte, nada vence segurar a moeda.** O que funciona é defesa: perder menos nas quedas. Vendemos as estratégias com essa verdade na frente.

| Estratégia | Veredito da pesquisa | Funciona quando | Falha quando | Como oferecemos |
| --- | --- | --- | --- | --- |
| **Drawdown Shield** (sai para caixa abaixo de uma média lenta e ajusta o tamanho pela volatilidade) | Validada. Queda máxima de 74% para 46% em 18 de 18 moedas, 86 de 90 períodos | Baixa e crash | Alta forte (devolve parte do ganho) e mercado lateral | Produto principal do Terminal de Robôs |
| **Balanced Shield** | Validada, versão mais leve | Mantém quase toda a alta e corta parte da baixa | Pouco | Para quem não quer ficar de fora da alta |
| **Reversão à média com filtro de volatilidade** | Sobreviveu ao teste em 28 de 35 altcoins | Baixa, lateral e alta volatilidade | Alta forte | Opção para mercado em queda |
| **Funding fade** (aposta contra o lado lotado do funding em BTC e ETH) | Era a melhor descoberta; após a auditoria de agosto de 2026 está "não refutada" e aguarda nova auditoria | Reversões de posições lotadas, em alta ou baixa | Tendência longa sem reversão | Só no papel até a nova auditoria |
| **Grid** | Fraca; serve para reduzir queda | Mercado lateral e baixa | Alta forte (vende cedo) | Disponível, com o aviso |
| **Donchian (rompimento)** | Mista; serve para reduzir queda | Baixa (sai para caixa) | Lateral (entra e sai demais) | Disponível, com o aviso |
| **DCA** | Não é sinal, é acumulação programada | Qualquer mercado, no longo prazo | Não se aplica | Simples, para iniciantes |
| **Venda de volatilidade em opções** | Não ratificada: poucos trades e nenhum crash de volatilidade na amostra | Volatilidade implícita alta | Um pico real de volatilidade | Só pesquisa |
| **Indicadores (RSI, MACD, médias, Ichimoku) como sinal** | Refutada: 0 de 400 passaram no teste final | Nunca | Sempre | Apenas como filtro, nunca como sinal |
| **Momentum entre moedas, carry como rendimento, alavancagem** | Refutadas | Nunca | Sempre | Não vendemos |
| **Market making por candle** | Falha antes das taxas em todo tipo de mercado | Nunca | Sempre | Não vendemos |

**O que isso significa para o produto:**

- **O usuário pode rodar qualquer estratégia**, mas o robô mostra o veredito e o comparativo com segurar antes de liberar o modo real.
- **Escolher a estratégia pelo momento do mercado** é o conselho honesto: alta forte, segure (ou Balanced Shield); medo de queda, Drawdown Shield; mercado lateral, Grid ou reversão à média.
- **Rodar várias estratégias pouco correlacionadas juntas** deixa o resultado mais suave do que qualquer uma sozinha. Esse é o jeito honesto de vender "cripto com menos dor".
- **A matriz estratégia × par** do Terminal de Robôs mostra isso para cada usuário, com os dados dele.

## Arbitragem P2P

**O que é:** comprar USDT com real (ou outra moeda) no P2P de uma corretora e vender no P2P de outra, onde o preço é maior. No P2P, as pessoas negociam entre si e pagam por Pix ou transferência bancária; a corretora só segura o USDT enquanto o pagamento acontece.

**O que já temos:** uma tela P2P dentro do Terminal de Arbitragem que lê os anúncios de USDT de **Binance, Bybit, OKX, Bitget, KuCoin, HTX e MEXC** a cada minuto. Ela mostra:

- as rotas "compre aqui, venda ali" para uma moeda, um tamanho de ordem e um meio de pagamento;
- o ágio do mercado sobre a cotação oficial (em países como a Argentina, isso é informação valiosa por si só);
- rotas entre moedas, úteis para remessas (por exemplo, real para peso);
- um filtro que descarta anúncios que exigem tempo de conta, histórico ou país de KYC específico.

**Como o P2P melhora a nossa arbitragem:**

1. **É a porta de entrada do dinheiro.** O usuário latino-americano chega com real ou peso. Mostrar o caminho mais barato para virar USDT já é lucro, antes de qualquer arbitragem.
2. **Os spreads são maiores.** No P2P de moedas locais, a diferença entre anúncios costuma ser maior que entre livros de ordens de grandes corretoras, onde robôs profissionais já fecham o spread em milissegundos.
3. **É onde estamos mais perto da p2p.army.** O ponto forte deles é P2P em mais de 120 moedas. Não competimos em quantidade; competimos em profundidade na América Latina e em juntar o P2P com a arbitragem entre corretoras na mesma tela.
4. **Funciona com qualquer capital.** Quem tem pouco dinheiro pode começar pelo P2P, e depois ir para funding e spreads.

**O que NÃO vamos fazer no P2P:** executar pelo usuário. Uma operação P2P termina num Pix entre duas pessoas; não há botão "executar" possível, e nem devemos tentar. O P2P fica como **dados e alertas**.

**Riscos que precisamos explicar ao usuário:**

- **Golpes:** pagamento falso, estorno depois de receber o USDT, conta de terceiros.
- **Bloqueio bancário:** muitas transferências para estranhos podem travar a conta do usuário.
- **Impostos e lavagem de dinheiro:** no Brasil, operações frequentes podem exigir declaração à Receita; o advogado precisa revisar como apresentamos o P2P.
- **Limites das corretoras:** tempo de conta, verificação e limites por anúncio mudam o lucro real.

**Próximos passos do P2P:** mais moedas latino-americanas (BRL, ARS, MXN, COP, CLP, PEN, VES), alerta no Telegram quando uma rota passar de um lucro mínimo, e histórico de ágio por moeda.

## Por que não somos DeFi

**Somos uma empresa de software, não um protocolo financeiro.** Vendemos ferramentas para analisar, testar e automatizar. Usamos redes DeFi como mais um lugar para executar ordens, do mesmo jeito que usamos a Binance, mas não guardamos o dinheiro de ninguém nem prometemos rendimento.

| | Protocolo DeFi típico | EpochalQuant |
| --- | --- | --- |
| O que é | Contratos inteligentes que guardam dinheiro (empréstimo, pools de liquidez, rendimento) | Software de dados, validação e automação |
| Onde fica o dinheiro | Dentro do protocolo | Na conta do próprio cliente, na corretora ou na carteira dele |
| De onde vem o retorno | Juros, taxas de pool e emissão de token | De lugar nenhum: não prometemos retorno. O cliente paga pela ferramenta |
| Token próprio | Quase sempre | Não temos e não teremos |
| Como ganha dinheiro | Taxas do protocolo e valorização do token | Assinatura, créditos, comissão do marketplace, licenças |
| Maior risco para o usuário | Bug no contrato, ataque, colapso do token | A estratégia dele perder dinheiro, e nós mostramos isso antes |
| Regulação | Zona cinzenta; token pode ser tratado como valor mobiliário | Empresa de software; o advogado ainda precisa confirmar os detalhes |

**Por que escolhemos não ser DeFi:**

1. **Coerência com a nossa promessa.** Já recusamos vender carry de funding como "rendimento", porque ele não vence segurar a moeda. Um produto DeFi de rendimento seria a mesma promessa que recusamos.
2. **Risco jurídico menor.** Sem token e sem guardar dinheiro, ficamos longe de valores mobiliários e de custódia, os dois temas mais perigosos do setor.
3. **Confiança.** Os grandes desastres do setor (Celsius, BlockFi, ataques a pontes e pools) aconteceram onde alguém guardava o dinheiro dos outros.
4. **Foco.** Nosso diferencial é dado, validação e execução. Construir e auditar protocolos é outro negócio.

**Onde usamos DeFi, e como:**

- **Swaps on-chain** em Solana e em 7 redes EVM, assinados na carteira do próprio usuário. Somos a interface, não o dono do dinheiro.
- **Arbitragem DEX/CEX** no Terminal de Arbitragem: a DEX é só uma das pontas.
- **Cofres de robô em Solana** (com AUDD): são o ponto mais próximo de DeFi que temos. Cada cofre pertence ao usuário, os limites de risco ficam gravados no contrato, e o contrato precisa de auditoria externa antes de qualquer divulgação ampla.
- **Starknet e Stellar** ficam na Fase 4, só se houver demanda ou uma grant.

**Frase para usar:** "Não somos um banco, não somos um protocolo e não temos token. Somos a ferramenta. Seu dinheiro fica com você."

## O que o EpochalQuant é hoje

Temos um produto grande e maduro para uma empresa sem clientes pagantes ainda. A tabela mostra o que existe e em que estado está.

| Produto | O que faz, em palavras simples | Estado |
| --- | --- | --- |
| Robôs de trading | Executam a estratégia do usuário 24 horas por dia em Binance, Bybit, OKX, Kraken, Coinbase e outras | Pronto |
| Validação honesta | Backtest, walk-forward em vários períodos, Monte Carlo e Sharpe deflacionado. Diz "sua estratégia falhou" quando falha | Pronto, grátis em todos os planos |
| Drawdown Shield | Estratégia que protege quem quer segurar cripto sem sofrer quedas de 75% | Pronto, com bugs a corrigir antes do modo real |
| Marketplace de estratégias | Criadores publicam e vendem estratégias; compradores copiam | 2/3 construído, cobrança desligada |
| Copy trading | Seguir traders do ranking | Parcial (cópia da configuração, não cópia ao vivo) |
| Ferramentas de mercado | Mapas de liquidação, funding, fluxo de ordens, baleias, relatório diário (~40 ferramentas) | Pronto, não publicado |
| Vision (app) | Tira foto de um gráfico e recebe padrões, suportes, plano de operação e notícias, em 4 idiomas | Pronto, não publicado |
| Arbitragem | Cash-and-carry (spot contra perpétuo) | Funciona, com bugs de fechamento de posição |
| On-chain | Swaps e cofres em 7 redes EVM e Solana; AUDD; planos para Starknet e Stellar | Solana e EVM prontos; Starknet e Stellar só no papel |
| Bots de Telegram e Discord | Controlar os robôs pelo chat | Pronto |
| API para agentes de IA | Outras empresas e agentes integram com a plataforma | Pronto, com guia |
| Cobrança | Stripe, Paddle e cripto; preços em 10 moedas | Pronto, mas com divergências de limites |

**Duas marcas, um código.** O mesmo site roda como EpochalQuant e como Agon Trade. Isso permite testar dois posicionamentos ou vender a versão "marca branca" para parceiros.

**Planos atuais:** Free $0, Basic $14,70, Pro $34,70, Advanced $69,70, VIP $99,70, Fund $169,70 e Enterprise sob consulta (valores mensais em dólar).

**O ponto fraco:** construímos muito e vendemos nada. Cada mês sem clientes é um mês sem aprender o que o mercado realmente quer pagar.

## Mercado e concorrentes

Nenhum concorrente grande promete lucro, mas quase todos vendem backtests bonitos que não se sustentam. Esse é o espaço que ocupamos. Preços abaixo são de memória e aproximados; confirmar nos sites antes de usar em material de venda.

| Empresa | O que vende | Preço aproximado (US$/mês) | Ponto forte | Ponto fraco que podemos explorar |
| --- | --- | --- | --- | --- |
| 3Commas | Robôs DCA, grid, terminal | ~20 a ~50+ (futuros só no plano de ~50) | Marca conhecida, muitas corretoras | Vazamento de chaves de API em 2022; sem validação fora da amostra |
| Cryptohopper | Robôs, marketplace, market making | ~24 a ~107,50 | Marketplace grande | Resultados do marketplace são autodeclarados |
| Pionex | Robôs grátis dentro da própria corretora | Grátis, cobra taxa por operação | Zero atrito para começar | Preso a uma corretora; custódia do dinheiro |
| Bitsgap | Grid e arbitragem entre corretoras | ~25 a ~120 | Grid fácil | Pouca pesquisa e validação |
| TradingView | Gráficos, alertas, Pine Script | ~15 a ~60 | Padrão de mercado para gráficos | Não executa robôs sozinho; backtest simples |
| DCT Alpha | Terminal de análise (~100 ferramentas) | Assinatura | Muitas ferramentas de fluxo | Números sem fonte nem taxa de erro |
| Chart Detector AI | Foto do gráfico vira análise | Assinatura no app | Simples e viral | "87% de confiança" sem base verificável |
| p2p.army | Scanner de arbitragem: funding (17 corretoras), CEX (~40), DEX/CEX e P2P (9+ corretoras, 120+ moedas), alertas no Telegram | Grátis para começar; planos pagos (preço não publicado na página inicial) | Maior base de dados de P2P; lucro já líquido de taxas | Só dados e alertas: não executa nem gerencia a posição |
| CryptoRobotics | Robôs "com IA", sinais para copiar, terminal, 14+ corretoras | Grátis limitado; 0,15% por ordem; Unlimited US$ 699 | Marketing para iniciantes; diz ter 107 mil usuários | Vende com lucros de 25% a 60% na vitrine; pouca transparência sobre validação |
| EpochalQuant | Automação + validação honesta + análise + Vision | 0 a 169,70 | Tudo em um lugar, com honestidade medida | Marca desconhecida, sem clientes, sem histórico público |

**O que aprender com cada um:**

- **Pionex:** começar grátis e sem fricção converte muito. Nosso plano Free precisa ter um robô rodando em menos de 5 minutos.
- **Cryptohopper:** marketplace gera receita sem esforço nosso, porque os criadores vendem por nós.
- **3Commas:** um vazamento de segurança destrói a confiança. Segurança das chaves é argumento de venda, não só engenharia.
- **TradingView:** comunidade e conteúdo gratuito são o maior canal de aquisição do setor.

**O mercado que ninguém atende bem:** brasileiros e latino-americanos que querem automatizar cripto, em português ou espanhol, pagando em moeda local. Os grandes são todos em inglês e cobram em dólar.

## Como nos destacar

Nossa frase: **"Construa. Tente quebrar. Só então opere."** Somos a plataforma que testa sua estratégia de verdade antes de você arriscar dinheiro, e que mostra de onde vem cada número.

**Os 6 diferenciais, em ordem de força:**

1. **Honestidade medida.** Todo número mostra a fonte e o que o invalidaria. Concorrentes dizem "87% de confiança"; nós mostramos o erro de encaixe do padrão, o preço de invalidação e a taxa de erro do nosso próprio modelo.
2. **Validação grátis para todos.** Walk-forward, Monte Carlo e Sharpe deflacionado no plano Free. Ninguém paga para descobrir que a estratégia está quebrada.
3. **Marketplace verificado.** Só se vende estratégia com resultados calculados pelo nosso motor. Nada autodeclarado. O Cryptohopper não faz isso.
4. **Tudo em um lugar.** Robôs, análise de mercado, leitura de gráfico por foto, on-chain e chat bots. Hoje o trader paga 3Commas + TradingView + CoinGlass separados.
5. **Feito para a América Latina.** Português e espanhol, preços em real, peso e sol, Pix quando possível. Os grandes não fazem isso.
6. **Segurança das chaves como vitrine.** Criptografia por cliente, chaves só de trade (sem saque) e auditoria externa publicada. Um selo de segurança vende depois do caso 3Commas.

**O que NÃO fazer para nos destacar:**

- Não competir em quantidade de ferramentas com DCT Alpha, nem em número de corretoras com 3Commas.
- Não prometer rendimento. Nosso próprio estudo mostrou que nenhuma estratégia simples de indicador vence o buy-and-hold fora da amostra.
- Não abrir novas blockchains (Starknet, Stellar) só porque dá. Só se houver clientes ou uma grant pedindo.

**Frases prontas para usar:**

- "A única plataforma que te diz quando sua estratégia não funciona."
- "Nós tentamos quebrar sua estratégia para o mercado não quebrar você."
- "Validação é grátis. Você só paga para escalar o que funciona."

## Clientes e como ganhamos dinheiro

Começamos por um cliente só: o trader de cripto brasileiro que já perdeu dinheiro com robô ou curso milagroso e quer uma ferramenta séria. Os outros vêm depois.

| Cliente | Quem é | O que compra | Quando focar |
| --- | --- | --- | --- |
| Trader queimado | Já caiu em golpe de robô; quer algo honesto | Free, depois Basic ou Pro | Agora |
| Holder cauteloso | Tem cripto parada e tem medo de quedas | Drawdown Shield no Pro | Agora |
| Trader quant iniciante | Programa um pouco, quer testar ideias | Pro ou Advanced, créditos de computação | Agora |
| Criador de estratégias | Tem seguidores e quer vender estratégias | Marketplace (ganha comissão) | 3 a 6 meses |
| Parceiro marca branca | Influenciador, corretora ou comunidade que quer plataforma própria | Licença no modelo Agon Trade | 6 a 12 meses |
| Fundos pequenos e empresas | Gestoras, family offices, desenvolvedores de agentes de IA | Fund, Enterprise, API | 12 meses ou mais |

**As 5 fontes de receita, na ordem em que ligamos:**

1. **Assinaturas** (já funciona). Free, Basic, Pro, Advanced, VIP, Fund.
2. **Liberação do modo real.** O usuário testa grátis no papel e paga quando quer operar com dinheiro de verdade. É o momento de maior intenção de compra, e hoje não conseguimos vendê-lo.
3. **Créditos de computação.** Pacotes para backtests e buscas pesadas. O sistema existe, mas a recarga está desligada.
4. **Marketplace.** Ficamos com uma parte de cada venda de estratégia. A cobrança está desligada no código.
5. **Licença marca branca e API.** Contratos maiores e mensais com parceiros.

A taxa de performance (% do lucro) fica desligada até o jurídico aprovar, porque é a mais arriscada do ponto de vista regulatório.

**Preço no Brasil:** mostrar em reais, arredondado (ex.: R$ 79 e R$ 189 por mês), com desconto no plano anual. Pix reduz a taxa de pagamento e é o que o brasileiro espera.

## Roadmap por fases

O plano tem 4 fases. Cada fase só começa quando a anterior bate a meta do portão, não quando a data chega.

| Fase | Quando | O que fazer | Portão para a próxima fase |
| --- | --- | --- | --- |
| **1. Pronto para cobrar** (fase atual) | out a dez 2026 (0 a 3 meses) | Corrigir os bloqueios críticos e altos da revisão de junho · Advogado no Brasil: termos, aviso de risco e LGPD · Uma fonte única de limites; vender a liberação do modo real · Vídeo principal no YouTube e lançamento do plano Free | 100 pagantes e jurídico aprovado |
| **2. Crescer no Brasil** | jan a mar 2027 (3 a 6 meses) | Preços em reais e Pix via dLocal ou EBANX · Lançar os terminais de arbitragem e de robôs (dados grátis) · Publicar o Vision nas lojas; comunidade no Telegram · Recarga de créditos de computação | 500 pagantes e churn abaixo de 8% |
| **3. Expandir na LatAm** | abr a set 2027 (6 a 12 meses) | Espanhol e preços locais: México, Colômbia, Chile e Peru · Marketplace verificado e copy trading ao vivo · Primeiros parceiros marca branca (modelo Agon Trade) · Auditoria de segurança externa publicada | 1.500 pagantes e US$ 60 mil de MRR |
| **4. Escalar** | a partir de out 2027 (12 meses ou mais) | Planos Fund e Enterprise; API para agentes de IA · Starknet e Stellar só com demanda de clientes ou grant · Taxa de performance, se o jurídico permitir · Contratar suporte e marketing | — |

A Fase 1 é quase toda de correção e jurídico, não de funcionalidade nova. As datas são estimativas; os portões são o que manda.

**Por que nesta ordem:**

- **Fase 1 antes de tudo:** cobrar com falhas de segurança ou sem termos jurídicos pode encerrar a empresa.
- **Brasil antes da LatAm:** é nosso idioma e mercado; aprender com um país é mais barato que com seis.
- **Marketplace na Fase 3:** precisa de usuários para ter compradores; sem público, os criadores não vêm.
- **Marca branca na Fase 3:** parceiros só compram quando veem clientes reais usando a plataforma.
- **Terminais na Fase 2:** os dados grátis trazem o público; só faz sentido lançar depois que já for possível cobrar pela execução.
- **Novas redes só na Fase 4:** hoje não há cliente pedindo, e cada rede custa de 2 a 8 semanas de trabalho.

## Marketing e aquisição

Nosso marketing é a própria honestidade: mostrar o que não funciona, com provas, e deixar a ferramenta fazer o resto. Não há orçamento para anúncio pago no começo, e nem precisa.

**Canais, em ordem de prioridade:**

1. **YouTube (em português primeiro).** O roteiro do vídeo principal já existe: "Rodei 3,5 milhões de backtests de cripto. Todos falharam." Depois, 1 vídeo por semana alternando "o que falha" e "o que fazer".
2. **Shorts, Reels e TikTok.** Um número chocante por vídeo, cortado dos vídeos longos.
3. **Comunidade no Telegram e Discord.** Já temos os bots; falta o grupo público onde os usuários conversam e tiram dúvidas.
4. **Blog e SEO.** Os posts em `marketing/blog-posts` traduzidos para português. Buscas como "robô de cripto funciona?" e "backtest confiável".
5. **Parcerias com criadores.** Criadores ganham comissão pelo programa de afiliados (já existe, 3 níveis) e vendem estratégias no marketplace.
6. **Vision nas lojas de apps.** O leitor de gráfico por foto é o produto mais fácil de viralizar e traz gente para a plataforma.

**O caminho do cliente:**

1. Vê um vídeo ou post e confia porque mostramos os fracassos.
2. Cria conta grátis e testa uma estratégia em menos de 5 minutos.
3. Roda o robô no papel (dinheiro fictício) por algumas semanas.
4. Paga para liberar o modo real.
5. Paga mais para escalar: mais robôs, mais corretoras, mais computação.

**Regras de comunicação:** nunca "ganhe dinheiro dormindo", nunca "X% ao mês". Todo número de desempenho vem marcado como passado e não é previsão.

## Riscos, regulação e segurança

O maior risco não é técnico: é cobrar antes de ter o jurídico resolvido. A revisão de junho de 2026 listou os bloqueios; alguns já foram corrigidos (o segredo interno de sincronização agora é obrigatório no deploy), outros precisam ser confirmados.

| Risco | O que pode acontecer | O que fazer |
| --- | --- | --- |
| Jurídico e regulação | Ser tratado como gestor de investimentos ou prestador de serviços de ativos virtuais sem licença | Contratar advogado no Brasil; revisar termos, aviso de risco e LGPD antes de cobrar |
| Impostos no Brasil | Cobrança de estrangeiro exige CNPJ e nota fiscal (NFS-e) pela reforma tributária | Usar um intermediário (dLocal ou EBANX) ou abrir empresa no Brasil |
| Processadores de pagamento | Stripe, dLocal ou EBANX podem recusar negócio de robô de cripto | Ter cripto e Paddle como alternativas; plano B já escrito |
| Vazamento de chaves | Perder a confiança de todos de uma vez, como a 3Commas | Chaves só de trade, auditoria externa, rotação de todos os segredos do `.env` |
| Bugs com dinheiro real | Posição dobrada, alavancada sem fechar, arbitragem com uma perna aberta | Manter Drawdown Shield, funding-fade e arbitragem só no papel até corrigir |
| Propaganda enganosa | Página de preços promete limites 2 a 3 vezes maiores do que o sistema entrega | Uma única fonte de limites alimentando página e servidor |
| Pessoa-chave | Tudo depende de uma pessoa só | Documentar operação, CI automático, backups testados |
| Foco | Construir mais em vez de vender | Congelar novas funcionalidades até ter 100 pagantes |

Antes de aceitar o primeiro pagamento, todos os itens "críticos" e "altos" da revisão de junho precisam estar resolvidos ou desligados.

## Métricas e próximos passos

Medimos poucas coisas, toda semana. As metas abaixo são pontos de partida para ajustar depois do primeiro mês de dados reais.

| Métrica | O que mostra | Meta em 3 meses | Meta em 12 meses |
| --- | --- | --- | --- |
| Contas grátis criadas | Se o marketing funciona | 1.000 | 20.000 |
| Ativação (validou 1 estratégia em 7 dias) | Se o produto é fácil | 40% | 50% |
| Clientes pagantes | Se as pessoas valorizam | 100 | 1.500 |
| Conversão grátis para pago | Se o preço faz sentido | 3% | 5% a 7% |
| Receita mensal recorrente (MRR) | Saúde do negócio | US$ 3 mil | US$ 60 mil |
| Cancelamento mensal (churn) | Se o cliente fica | abaixo de 10% | abaixo de 6% |
| Inscritos no YouTube | Alcance da marca | 2.000 | 30.000 |

**Próximos passos desta semana:**

- [ ] Conferir quais bloqueios da revisão de junho ainda estão abertos e fazer uma lista única
- [ ] Rotacionar todos os segredos do `.env` e mover para o gerenciador de segredos do deploy
- [ ] Marcar conversa com advogado especializado em cripto no Brasil
- [ ] Gravar o vídeo principal (roteiro pronto em `marketing/flagship_video_script.md`)
- [ ] Decidir se Agon Trade é uma segunda marca para o público ou uma vitrine para parceiros marca branca
- [ ] Configurar o painel de métricas (contas, ativação, pagantes, MRR)
