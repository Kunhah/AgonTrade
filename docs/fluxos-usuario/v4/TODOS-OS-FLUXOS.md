# Fluxos do usuário EpochalQuant — versão 4

Código Mermaid de cada fluxograma.
Cores: azul = público, verde = requer login, roxo = depende do plano, laranja = admin/Enterprise, cinza = serviço externo, borda tracejada âmbar = novo nesta versão.

## 01. Mapa geral

```mermaid
flowchart LR
subgraph IN["Canais de entrada"]
A1["Home / Preços"]
A2["Blog, Notícias,<br/>páginas SEO"]
A3["Ferramentas grátis"]
A4["Freebies"]
A5["Link de afiliado ou revenda"]
A6["Bot Telegram / Discord"]
A7["App Android / Vision"]
A8["Agente de IA via API/MCP"]
end
IN --> R["Cadastro único<br/>e-mail, Google, X, Discord ou carteira"]
R --> C["Completa o cadastro:<br/>usuário, plano, termos, captcha"]
C --> V{"E-mail precisa<br/>ser confirmado?"}
V -- sim --> CE["Confirma e-mail"] --> S
V -- "não" --> S["Sessão criada"]
LG["Login: senha, OAuth ou carteira"] --> D
S --> P{"Plano pago?"}
P -- sim --> PAY["Checkout cartão ou cripto"] --> D
P -- não --> D["Dashboard"]
D --> O{"Já tem bot?"}
O -- não --> OB["Onboarding: conectar carteira<br/>→ criar primeiro bot"]
O -- sim --> W["Workspace"]
OB --> W
W --> B1["Bots: criar, pesquisar, rodar"]
W --> B2["Arbitragem"]
W --> B3["Mercados, Scanner, Opções"]
W --> B4["Automação e alertas"]
W --> B5["Marketplace / Presets"]
W --> B6["Perfil, plano, conexões"]
W --> B7["Afiliado / Revenda"]
W --> B8["Organização e Fundos"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class A1,A2,A3,A4,A5,CE pub
class A6,A7,A8 ext
class D,W,B1,B3,B4,B5,B6,B7 auth
class PAY,B2 paid
class B8 adm
class R,C,V,S,LG,O,OB novo
```

## 02. Visitante e aquisição

```mermaid
flowchart TD
V["Visitante chega"] --> H["Home"]
H --> PR["Preços"]
H --> BL["Blog e Notícias"]
H --> SEO["Landing SEO por ativo,<br/>exchange e concorrente"]
H --> GUIA["Guias: iniciante,<br/>API de corretora, JSON de bot"]
H --> DL["Download apps Android"]
H --> SUP["Suporte / FAQ"]
H --> BIZ["Empresas"]
H --> T["Ferramentas grátis"]
H --> FB["Freebies"]
BL --> NL["Assinar newsletter"]
T --> T1["Tamanho de posição"]
T --> T2["Analisador de diário"]
T --> T3["Backtest de portfólio"]
T --> T4["Leitor de gráfico"]
T1 & T2 & T3 & T4 --> Q{"Cota diária<br/>acabou?"}
Q -- não --> RES["Resultado"]
Q -- sim --> WALL["Parede: crie conta grátis<br/>e use sem limite"]
FB --> FBF["Nome + e-mail"] --> FBE["Recebe materiais por e-mail"]
BIZ --> BIZR["Formulário de empresa"] --> LEAD["Lead para vendas"]
PR --> CTA["Começar / Assinar"]
WALL & CTA & SEO --> REG["Cadastro único (seção 03)"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class V,H,PR,BL,SEO,GUIA,DL,SUP,BIZ,T,FB,NL,T1,T2,T3,T4,Q,RES,WALL,FBF,FBE,CTA,REG pub
class BIZR,LEAD adm
```

## 03. Cadastro unificado

```mermaid
flowchart TD
S["/register"] --> M{"Método escolhido"}
M -- "E-mail" --> E1["Usuário, e-mail, senha"]
M -- "Google / X / Discord" --> O1["Autoriza no provedor"] --> O2["Volta para /register<br/>com nome e e-mail preenchidos<br/>(ainda sem sessão)"]
M -- "Carteira" --> W1["Conecta a carteira do navegador:<br/>MetaMask, Rabby, Coinbase Wallet, Brave<br/>(no celular: navegador do app da carteira)"]
W1 --> W2["Assina uma mensagem de login<br/>(sem custo, não é transação)"]
W2 --> W3["Endereço verificado,<br/>volta para /register"]
W3 --> W4["Informa e-mail (obrigatório)<br/>e confirma pelo link"]
E1 & O2 & W4 --> U["Confirma nome de usuário"]
U --> P["Plano + ciclo<br/>(mensal / anual / anual parcelado)<br/>+ forma de pagamento"]
P --> LGL["Aceita Termos e aviso de risco"]
LGL --> CAP["Captcha"]
CAP --> VAL{"Validação"}
VAL -- "e-mail descartável, usuário em uso,<br/>carteira já cadastrada" --> U
VAL -- ok --> ACC["Conta criada"]
ACC --> EV{"E-mail já verificado?"}
EV -- "não" --> CM["Tela 'verifique seu e-mail'<br/>→ clica no link"]
EV -- "sim (provedor OAuth)" --> TR
CM --> TR{"Elegível ao teste?<br/>(nunca testou, limite por IP)"}
TR -- sim --> T14["Teste Pro de 14 dias ativado"]
TR -- não --> NT["Sem teste"]
T14 & NT --> SES["Sessão criada automaticamente<br/>(o link do e-mail já faz login)"]
SES --> PP{"Escolheu plano pago?"}
PP -- sim --> CK["Checkout (seção 06)"] --> DB
PP -- não --> DB["Dashboard com onboarding"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class S,M,E1,U,P,LGL,CAP,VAL,ACC,EV,CM,TR,NT pub
class O1 ext
class T14,CK paid
class DB auth
class O2,W1,W2,W3,W4,SES novo
```

## 04. Login, carteira, 2FA e senha

```mermaid
flowchart TD
L["/login"] --> M{"Método"}
M -- "usuário ou e-mail + senha" --> CR["Credenciais"]
M -- "Carteira" --> WL1["Conecta a carteira"] --> WL2["Assina mensagem de login"]
WL2 --> WL3{"Carteira vinculada<br/>a uma conta?"}
WL3 -- não --> REG["Vai para o cadastro único<br/>com a carteira preenchida"]
WL3 -- sim --> T
M -- "Google / X / Discord" --> OA["Autoriza no provedor"] --> OA2{"Conta existe?"}
OA2 -- não --> REG
OA2 -- sim --> T
M -- "SSO da organização" --> SSO["Informa ID da org<br/>→ login SAML"] --> DASH
M -- "Esqueci a senha" --> RP["/reset-password"]
RP --> RP1["Informa e-mail"] --> RP2["Recebe link"] --> RP3["Define nova senha"] --> L
CR --> E{"Pede código por e-mail?"}
E -- "admin, 2FA por e-mail ligado,<br/>ou IP e dispositivo novos" --> EC["Código de 6 dígitos do e-mail"] --> T
E -- não --> T{"TOTP ativado?"}
T -- sim --> TC["Código do app autenticador"] --> CK
T -- não --> CK{"Veio com plano pago<br/>na URL?"}
CK -- sim --> PAY["Checkout (seção 06)"]
CK -- não --> AD{"É admin?"}
AD -- sim --> ADM["Painel admin"]
AD -- não --> DASH["Dashboard"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class L,M,CR,RP,RP1,RP2,RP3,E,EC,T,TC,CK,OA pub
class DASH auth
class PAY paid
class SSO,AD,ADM adm
class WL1,WL2,WL3,REG,OA2 novo
```

## 05. Menu e navegação

```mermaid
flowchart TD
NAV["Barra superior"] --> LOGO["Logo → Home"]
NAV --> ST{"Logado?"}
ST -- não --> N1["Início · Blog · Notícias<br/>(na home: Recursos e Preços rolam a página)"]
ST -- não --> N2["Dashboard → leva ao login"]
ST -- não --> N3["Entrar → /login<br/>Começar → /register"]
ST -- sim --> L1["Opções · Scanner · Markets · Automação"]
ST -- sim --> L2["Arbitragem (mesa de arbitragem)"]
ST -- sim --> L3["Funds (planos Fund e Enterprise)"]
ST -- sim --> L4["Dashboard"]
ST -- sim --> CB["+ Criar bot (botão fixo, destaque)"]
ST -- sim --> BELL["Sino: notificações não lidas<br/>→ clicar marca como lida"]
ST -- sim --> ACC["Menu da conta: nome + plano"]
ACC --> A1["Dashboard"]
ACC --> A2["Configurações → Perfil"]
ACC --> A3["Conexões: mostra a carteira conectada<br/>→ abre a aba Conexões"]
ACC --> A4["Admin (só administradores)"]
ACC --> A5["Sair → volta para a home"]
NAV --> MORE["Mais ▾"]
MORE --> MO1["Guia iniciante · Configurar corretora ·<br/>Guia JSON de bot"]
MORE --> MO2["Backtest · Download · Freebies · Ferramentas"]
MORE --> MO3["Preços · Cadastro · Suporte · Perfil"]
MORE --> MO4["Afiliado · Revenda · Empresas"]
NAV --> LANG["Idioma EN / PT / ES<br/>(continua na mesma página)"]
CB --> WIZ["Assistente de criação (seção 08)"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class NAV,LOGO,ST,N1,N2,N3,MORE,MO1,MO2,MO3,MO4,LANG pub
class L1,L4,ACC,A1,A2,A5 auth
class L3,A4 adm
class CB,BELL,A3,WIZ,L2 novo
```

## 06. Planos, pagamento e cobrança

```mermaid
flowchart TD
ORI["Origem: cadastro, Preços,<br/>home, Perfil, /billing no bot"] --> LG{"Logado?"}
LG -- não --> LOGIN["Login com plano na URL"] --> CRT
LG -- sim --> CRT["Cria pagamento:<br/>plano + ciclo + forma + cupom + revenda"]
CRT --> G{"Forma de pagamento"}
G -- "Cartão / Link / PayPal / carteira" --> HOST["Checkout hospedado<br/>(Stripe, Paddle ou FastSpring)"]
G -- "Cripto" --> INV["Página da fatura cripto:<br/>token, destinatário, valor"]
INV --> POLL["Status atualiza sozinho<br/>até confirmar na rede"]
HOST --> WH["Webhook do provedor"]
POLL --> WH2["Pagamento confirmado"]
WH & WH2 --> PROV["Plano liberado + bots sincronizados<br/>+ e-mail + comissão de afiliado/revenda"]
PROV --> DASH["Dashboard com novos limites"]
DASH --> PORT["Portal de cobrança"]
DASH --> INST["Anual parcelado: status, pausar, retomar"]
DASH --> OVR["Excedente de volume"]
INV -. "expira sem renovar" .-> LAPSE["Plano volta ao anterior"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class ORI,LG,LOGIN,DASH auth
class CRT,G,INV,POLL,PROV,PORT,INST,OVR,LAPSE paid
class HOST,WH,WH2 ext
```

## 07. Conectar para operar (carteira primeiro)

```mermaid
flowchart TD
IN["Precisa operar em real"] --> Q{"Como você quer operar?"}
Q -- "Carteira cripto (recomendado)" --> W0{"Entrou com carteira?"}
W0 -- sim --> W5
W0 -- não --> W1["Carteira do navegador<br/>(MetaMask, Rabby, Coinbase Wallet, Brave)"]
W1 --> W2["Aprova a conexão na carteira"]
W2 --> W3{"Rede suportada?"}
W3 -- não --> W4["A carteira pede para trocar de rede"] --> W5
W3 -- sim --> W5["Autorização única para o bot operar:<br/>allowance dos tokens (spot)<br/>e carteira-agente (futuros)"]
W5 --> W6["Explica o que o contrato pode e não pode fazer<br/>+ link do contrato no explorer"]
W6 --> W7["Assina"] --> OK["Pronto para operar<br/>volta para onde estava"]
Q -- "Conta em exchange (API)" --> X1["Escolhe a exchange: Binance, Bybit, OKX,<br/>KuCoin, Bitget, MEXC, Kraken, BloFin, Coinbase"]
X1 --> X2{"Coinbase?"}
X2 -- sim --> X3["OAuth Coinbase"] --> OK
X2 -- não --> X4["Botão Conectar abre a página de API da exchange<br/>+ checklist: permissões de leitura e trade,<br/>sem saque, IP liberado"]
X4 --> X5["Cola chave, segredo<br/>(e passphrase em OKX)"] --> OK
OK --> LIM{"Limite de conexões do plano"}
LIM -- atingido --> UP["Convite para upgrade"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class IN,X1,X2,X5,OK auth
class X3,X4 ext
class LIM,UP paid
class Q,W0,W1,W2,W3,W4,W5,W6,W7 novo
```

## 08. Criar bot rápido

```mermaid
flowchart TD
subgraph ENT["Pontos de entrada"]
E1["+ Criar bot no menu superior"]
E2["Botão no topo do dashboard"]
E3["Estado vazio: 'Você ainda não tem bots'"]
E4["Scanner: 'Criar bot neste mercado'"]
E5["Card de bot em simulação:<br/>'Promover para real'"]
end
ENT --> S1["Passo 1 · Mercado<br/>busca o ativo (ex.: BTC)"]
S1 --> S1v{"Tem exchange conectada?"}
S1v -- não --> S1b
S1v -- sim --> S1c["Onde operar: carteira (padrão)<br/>ou exchange conectada"] --> S1b
S1b{"Spot ou Futuros?"}
S1b -- Spot --> S2
S1b -- Futuros --> LEV["Escolhe só a alavancagem<br/>(2x a 10x)"] --> S2
S2["Passo 2 · Estratégia<br/>a recomendada já vem selecionada<br/>(lista de estratégias validadas)"]
S2 --> S3["Passo 3 · Quanto usar<br/>valor em USD por operação"]
S3 --> S4{"Passo 4 · Simulação ou real?"}
S4 -- "Simulação (padrão)" --> GO
S4 -- Real --> CON{"Carteira ou exchange conectada?"}
S4 -- Real --> ACK["Marca: entendo os riscos"]
ACK --> GO
CON -- não --> CONN["Conecta ali mesmo<br/>(seção 07, carteira primeiro)"] --> GO
CON -- sim --> GO
GO["Resumo numa tela + botão 'Criar e iniciar'"]
GO --> LB{"Limite de bots do plano?"}
LB -- estourou --> UP["Upgrade"]
LB -- ok --> RUN["Bot criado e rodando<br/>→ abre o painel do bot"]
S2 -.-> ADV["Ajustes avançados<br/>(formulário completo: seção 09)"]
ADV -.-> GO
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class LB,UP paid
class E1,E2,E3,E4,E5,S1,S1v,S1c,S1b,LEV,S2,S3,S4,CON,CONN,ACK,GO,RUN,ADV novo
```

## 09. Bot: ajustes avançados

```mermaid
flowchart TD
A["Ajustes avançados"] --> G1["Identidade: nome do bot,<br/>simulação ou real"]
G1 --> G2["Mercado: onde operar (carteira ou exchange),<br/>símbolo, spot ou futuros, timeframe<br/>aviso: 15m ou menos, as taxas comem a margem"]
G2 --> G3["Estratégia validada como ponto de partida<br/>(preenche o resto do formulário)"]
G3 --> G4["Tamanho: quantidade fixa, valor fixo em USD,<br/>% do patrimônio ou risco por trade<br/>+ alavancagem, tipo de margem, lado da posição"]
G4 --> G5["Limites de risco do bot"]
G5 --> G6["Saídas de proteção<br/>presets Conservador, Equilibrado, Agressivo<br/>stop-loss, take-profit, saída em escada,<br/>trailing stop, break-even, tempo máximo na posição"]
G6 --> G7["Filtro de mercado: volatilidade e volume<br/>presets: evitar caos, evitar mercado parado,<br/>exigir volume normal"]
G7 --> G8["Filtro de sentimento: faixa do índice medo/ganância,<br/>segurar entradas com compras lotadas (só ao vivo)"]
G8 --> G9["Indicadores: reversão à média, seguir tendência<br/>ou adaptativo; watchlist; só o sinal mais forte;<br/>conjunto mínimo; config JSON de indicadores"]
G9 --> G10["JSON bruto: presets de exemplo,<br/>template vazio, sincronizar do formulário"]
G10 --> VAL{"Validação"}
VAL -- "falta nome, mercado, quantidade,<br/>alocação, conexão para real;<br/>JSON inválido" --> G1
VAL -- ok --> REV["Revisão: bot, mercado, modo,<br/>tamanho, preset, conexão"]
REV --> CR["Criar e iniciar / Só criar"]
REV --> BK["Rodar backtest / Monte Carlo<br/>antes de criar (seção 10)"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class A,G1,G3,G5,G6,G7,G8,G9,G10,VAL,REV auth
class G4,BK paid
class G2,CR novo
```

## 10. Bot: validação e pesquisa

```mermaid
flowchart TD
B["Bot selecionado"] --> R["Aba Pesquisa → Rodar nova pesquisa"]
R --> MD{"Simples ou Avançado?"}
MD -- Simples --> F["Nome da pesquisa, início e fim, símbolo, período,<br/>saldo inicial, candles históricos, limiar de sinal,<br/>sensibilidade de compra e venda,<br/>taxa (bps), slippage (bps)"]
MD -- Avançado --> J["Template completo do runner em JSON"]
F & J --> K{"Qual teste?"}
K -- Backtest --> BT["Reprodução histórica"]
K -- "Monte Carlo" --> MC["Iterações, passos do horizonte,<br/>trades por passo"]
K -- "Walk-forward" --> WF["Segmentos (máximo pelo plano)"]
K -- "Relatório completo" --> RR["Backtest + permutação de timing<br/>+ walk-forward com significância<br/>+ Monte Carlo + custos"]
BT & MC & WF & RR --> Q{"Cota diária do plano"}
Q -- acabou --> UP["Popup de upgrade"]
Q -- ok --> RUNR["Banner 'executando' no card do bot"]
RUNR --> RES["Resultados: retorno, drawdown, trades<br/>+ lista de backtests recentes"]
RES --> VD{"Veredito do relatório"}
VD -- APROVADO --> GO["Sinal verde para operar em real<br/>→ 'Promover para real' no card"]
VD -- REPROVADO --> FIX["Ajustar parâmetros ou trocar de estratégia"] --> R
VD -- "PRECISA DE MAIS DADOS" --> MORE["Deixar rodando em simulação<br/>e testar de novo depois"]
B --> ML["Aba ML: atualizar status → treinar modelo<br/>→ backtest treino/teste com e sem ML<br/>→ ganho do ML, importância das features"]
ML --> MLQ{"Plano VIP ou superior?"}
MLQ -- não --> UP
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class B,R,MD,F,J,K,RES,VD,FIX,MORE auth
class BT,MC,WF,RR,Q,UP,RUNR,ML,MLQ paid
class GO novo
```

## 11. Bot: execução, monitoramento e encerramento

```mermaid
flowchart TD
S["Iniciar (no card ou no painel)"] --> C1{"Modo"}
C1 -- Simulação --> RS["Rodando em simulação<br/>dados ao vivo, sem ordens reais"]
C1 -- Real --> CH["O motor confere conexão,<br/>saldo e volume do plano"]
CH -- "falhou" --> ERR["Motivo aparece no card<br/>('Não iniciou: …')"]
ERR --> FIX["Conectar carteira, depositar,<br/>liberar excedente ou upgrade"] --> S
CH -- ok --> RR["Rodando em real"]
RS & RR --> MON["Painel do bot"]
MON --> M1["Gráfico ao vivo, troca de intervalo"]
MON --> M2["Análises: PnL por período, métricas"]
MON --> M3["Indicadores ao vivo"]
MON --> M4["Histórico de trades → CSV / JSON"]
MON --> M5["Trade manual: quantidade → Comprar ou Vender"]
MON --> M6["Config: parâmetros de criação + JSON"]
RS --> PR["Promover para real<br/>→ assistente já em 'Real'"]
RS & RR --> EV{"Eventos enquanto roda"}
EV --> E1["Trade executado → notificação"]
EV --> E2["PnL passou do limite de ganho ou perda → alerta"]
EV --> E3["Drawdown passou do aviso → alerta"]
EV --> E4["Ordem acima do limite de risco → bloqueada"]
RS --> STS["Parar (simulação): para na hora"] --> STD
RR --> STOP["Parar (real)"]
STOP --> SP["Aviso: parar não fecha posições;<br/>elas continuam na carteira ou exchange"]
SP --> SP1["Parar e manter posição"] --> STD
SP --> SP2["Parar e abrir Vender<br/>(aba Trade do bot)"] --> STD
SP --> SP3["Cancelar"]
STD["Parado"] --> RE["Iniciar de novo"] --> S
STD --> DEL["Excluir → confirmação<br/>'não pode ser desfeito'"]
STD --> PUB["Publicar no marketplace:<br/>título, descrição, tipo, risco, preço"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class S,C1,RS,MON,M1,M2,M3,M4,M5,M6,EV,E1,E2,E3,E4,STD,RE,DEL,PUB,STS,CH auth
class RR,FIX paid
class ERR,PR,STOP,SP,SP1,SP2,SP3 novo
```

## 12. Roteamento de ordens (DEX e protocolo escondidos)

```mermaid
flowchart TD
U["O usuário escolhe só:<br/>ativo, spot ou futuros,<br/>alavancagem (futuros) e valor"] --> T{"Tipo de operação"}
T -- "Spot pela carteira" --> TK{"O token existe<br/>na rede da carteira (Polygon)?"}
TK -- sim --> AG["Agregador EpochalQuant<br/>cota todas as DEXs da rede"]
TK -- não --> PP1["Spot como perpétuo 1x, só compra<br/>(nunca abre venda a descoberto)"] --> EX2
AG --> BEST["Escolhe a rota de menor custo total:<br/>taxa + slippage + gás"]
BEST --> EX1["Executa o swap pelo contrato"]
T -- "Futuros com alavancagem" --> PP["Backend escolhe o protocolo de perpétuos<br/>e usa a chave de trading aprovada"]
T -- "Simulação" --> SIMD["Preços públicos do protocolo de perpétuos<br/>(sem chave, sem ordem real)"]
PP --> EX2["Abre a posição com a alavancagem escolhida"]
T -- "Exchange conectada (API)" --> CEX["Ordem direto na exchange do usuário"]
EX1 & EX2 & CEX --> SHOW["O usuário vê: preço executado, taxa total,<br/>alavancagem e PnL<br/>(nunca o nome da DEX ou do protocolo)"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class CEX ext
class U,T,TK,AG,BEST,EX1,PP,PP1,EX2,SIMD,SHOW novo
```

## 13. Dashboard: visão geral e Construtor

```mermaid
flowchart TD
D["/dashboard"] --> FIRST{"Tem algum bot?"}
FIRST -- não --> EMPTY["Estado vazio: 'Crie seu primeiro bot'<br/>botão grande → assistente (seção 08)<br/>+ 'Conectar carteira' se ainda não conectou"]
FIRST -- sim --> TOP["Topo: abas do workspace, uso do plano,<br/>sino, novidades, chat com a IA"]
TOP --> TABS["Construtor · Markets · Conexões · Automação ·<br/>Opções · Operações · Marketplace · Blockchain · Admin"]
TABS --> B["Construtor"]
B --> L["Painel esquerdo:<br/>+ Criar bot e lista de bots"]
L --> CARD["Card do bot: nome, mercado,<br/>simulação ou real, status, indicadores ao vivo"]
CARD --> CA1["Iniciar / Parar"]
CARD --> CA2["Ações ▾ → Excluir (confirma)<br/>· Publicar (abre modal)"]
CARD --> CA3["Pesquisa → abre a aba Pesquisa"]
CARD --> SEL["Clique no card → seleciona o bot"]
SEL --> HDR["Cabeçalho: nome + selo Simulação / Ao vivo"]
HDR --> BT["Abas do bot"]
BT --> T1["Gráfico: candles ao vivo, intervalo"]
BT --> T2["Análises: período do PnL, detalhamento, métricas"]
BT --> T3["Indicadores do bot"]
BT --> T4["Histórico: trades → baixar CSV"]
BT --> T5["Pesquisa: laboratório (seção 10)"]
BT --> T6["ML: status, treinar, comparar"]
BT --> T7["Trade: quantidade → Comprar / Vender"]
BT --> T8["Config: parâmetros + JSON"]
B --> NOSEL["Nenhum bot selecionado:<br/>'Selecione um bot à esquerda ou crie um'<br/>+ botão para o assistente"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class D,FIRST,TOP,B,L,CARD,CA1,CA2,CA3,SEL,HDR,BT,T1,T2,T3,T4,T5,T7,T8 auth
class T6 paid
class EMPTY,TABS,NOSEL novo
```

## 14. Dashboard: demais abas

```mermaid
flowchart LR
MK["Markets"] --> MK1["Painel de derivativos · Sentimento ·<br/>Ferramentas de mercado · Leitor de gráfico (upload) ·<br/>Notícias e tom · Tamanho de posição · Glossário"]
CO["Conexões"] --> CO1["Como você quer operar? Carteira (padrão):<br/>aprovar tokens (spot) e chave de trading (futuros)"]
CO --> CO2["Exchanges: adicionar (Conectar + checklist),<br/>editar (revela e rotaciona), revogar"]
AU["Automação"] --> AU1["Ordem limite · DCA · Copy trading ·<br/>Sniper · Portfólio → preencher → Criar"]
OPC["Opções"] --> OP1["Venue → subjacente → cadeia, VRP, risco<br/>→ ordem simples ou multi-perna<br/>→ posições: hedge, rolar, fechar"]
OPS["Operações"] --> OS1["Relatórios: escolhe bot → pré-visualizar → CSV"]
OPS --> OS2["Auditoria: eventos → atualizar"]
OPS --> OS3["Uso: quanto resta de cada limite"]
OPS --> OS4["Segurança: e-mail verificado, 2FA (→ Perfil),<br/>portal de cobrança, faturas cripto"]
OPS --> OS5["Ciclo de vida: ID da ordem → linha do tempo"]
OPS --> OS6["Gestão de risco: limites do usuário"]
OPS --> OS7["Risco da org: escopo → carregar → salvar limites"]
OPS --> OS8["Organização (seção 31)"]
MP["Marketplace"] --> MP1["Estratégias publicadas → comprar / copiar<br/>· líderes em destaque → seguir"]
BC["Blockchain"] --> BC1["Painéis Solana e EVM (seção 28)"]
ADM["Admin"] --> AD1["Usuários · métricas de negócio ·<br/>avisos e broadcast"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class MK,MK1,AU,AU1,OPC,OP1,OPS,OS1,OS2,OS3,OS4,OS5,OS6,MP,MP1,CO2 auth
class BC,BC1 paid
class OS7,OS8,ADM,AD1 adm
class CO,CO1 novo
```

## 15. Arbitragem: acesso e primeiros passos

```mermaid
flowchart TD
M["Menu superior → Arbitragem"] --> HERO["Mesa de Arbitragem:<br/>estratégias delta-neutras, sem apostar na direção"]
HERO --> PLAN["Faixa do plano: bots, ativos,<br/>contas, nocional máximo e<br/>'operação real disponível' ou 'só paper'"]
HERO --> NAV["Navegação em 4 grupos"]
NAV --> G1["Monitorar: Visão geral · Feed ao vivo · Histórico"]
NAV --> G2["Construir: Bots · Backtest"]
NAV --> G3["Mercados: Scanners · Arb. de predição"]
NAV --> G4["Configuração: Contas · Latência · Auto-sweep"]
HERO --> FB["Barra do bot em foco (em toda aba de bot):<br/>escolher bot · status · paper/real · nº de pares<br/>· Iniciar/Pausar · Editar · + Novo bot"]
FB --> ST{"Situação da conta"}
ST -- "sem conta de corretora" --> TOACC["Abre a aba Contas<br/>(seção seguinte)"]
ST -- "conta, mas sem bot" --> TONEW["Abre o formulário Novo bot"]
ST -- "já tem bot" --> OV["Visão geral"]
OV --> STEPS["Primeiros passos: 1 conectar conta ·<br/>2 criar bot em paper · 3 rodar amostra ·<br/>4 revisar resultados (✓ quando feito)"]
OV --> HEALTH["Saúde: serviço online/offline · feed ao vivo<br/>ou atrasado · bots rodando · contas ·<br/>atualidade das cotações · tentativas em 30 s ·<br/>taxa de execução limpa · edge realizado médio"]
OV --> HOW["Como as estratégias funcionam: spot entre<br/>corretoras · rebate de maker · protegido por<br/>risco · paper primeiro"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class HERO,NAV,G1,G2,G3,G4,FB,ST,OV,STEPS,HEALTH,HOW,PLAN paid
class M,TOACC,TONEW novo
```

## 16. Arbitragem: conectar contas

```mermaid
flowchart TD
A["Aba Contas"] --> L["Contas conectadas: rótulo, corretora,<br/>selo Testnet ou Chaves reais"]
A --> ADD["Adicionar uma corretora"]
ADD --> V{"Corretora"}
V -- "Exchange (CEX)" --> F["Rótulo da conta (ex.: binance-principal)<br/>+ chave de API + chave secreta<br/>+ senha da API (Coinbase, OKX, KuCoin)"]
V -- "Carteira on-chain (não custodial)" --> W["Endereço da carteira"]
F --> VAL{"Validação"}
VAL -- "sem rótulo ou sem chaves" --> F
VAL -- ok --> CAP{"Limite de contas do plano?"}
W --> CAP
CAP -- "estourou" --> UP["Upgrade"]
CAP -- ok --> OK["'Corretora conectada' → aparece na lista"]
L --> ED["Editar chaves: cola nova chave e segredo<br/>→ Salvar (troca em todos os bots que a usam)"]
L --> RM["Remover → Confirmar remoção ou Manter"]
OK --> NEXT["Volta para o Novo bot quando<br/>já houver 2 contas"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class A,L,ADD,V,F,W,VAL,OK,ED,RM paid
class CAP,UP paid
class NEXT novo
```

## 17. Arbitragem: criar e configurar um bot

```mermaid
flowchart TD
NB["+ Novo bot (barra do bot em foco,<br/>aba Bots ou estado vazio)"] --> PRE{"Ponto de partida"}
PRE -- "Preset de estratégia" --> P1["Equilibrado · Seletivo · Alto volume ·<br/>Com margem · Baixa latência · Maker de stablecoin ·<br/>Conservador · Triangular · Carry de funding"]
PRE -- "Pacote pronto" --> P2["Universo de altcoins (120 pares) ·<br/>Presets de stablecoin · Reajuste de grid ·<br/>Braços A/B de retenção"]
PRE -- "Candidato de um scanner" --> P3["'Usar em paper' (seção de scanners)"]
PRE -- "Do zero" --> NAME
P2 --> RUNNOW["'▶ rodar agora': cria e inicia em paper<br/>ou 'somar ao formulário'"]
P1 & P2 & P3 --> NAME["Nome e descrição"]
NAME --> MODE{"Modo de operação"}
MODE -- "Paper trading (padrão)" --> PAIRS
MODE -- "Operação real" --> LIVEQ{"Plano permite real<br/>e risco aceito no dashboard?"}
LIVEQ -- não --> LIVEERR["Recusado: fazer upgrade ou<br/>aceitar o aviso de risco"]
LIVEQ -- sim --> PAIRS
PAIRS["Pares (ex.: BTC/USDT) + Adicionar par<br/>cada par: edge mínimo · idade máx. da cotação ·<br/>nocional por operação · slippage<br/>(Padrões para novos pares ▾)"]
PAIRS --> NOT{"Nocional acima do teto do plano?"}
NOT -- sim --> NOTERR["Recusado: reduzir o tamanho ou upgrade"]
NOT -- não --> ACC["Contas de corretora (escolha 2 ou mais)<br/>cada uma: taxa taker · taxa maker ·<br/>intervalo de consulta · latência simulada (paper)<br/>· pares ativos nesta corretora"]
ACC --> EX{"Execução"}
EX -- Taker --> RISK
EX -- Maker --> MK["Validade da ordem · melhoria de preço ·<br/>limite de reprecificação · carência · margem"] --> RISK
EX -- Triangular --> TRI["Corretora única · moeda base (ex.: USDT) ·<br/>três pernas comprar/vender"] --> RISK
EX -- "Cash & carry" --> CC["Long spot numa corretora,<br/>short no perpétuo em outra"] --> RISK
RISK["Limites de risco: kill switch · perda diária ·<br/>rebaixamento do dia · exposição bruta, por par e<br/>por corretora · perdas seguidas"]
RISK --> HOLD["Risco e retenções: reter em venda falha ·<br/>revender no breakeven · evitar execuções parciais ·<br/>exigir breakeven · permitir perps (avançado) ·<br/>alocação adaptativa por rota · stop da retenção ·<br/>tempo máximo retido · alvo que decai · stop por<br/>volatilidade · compensação reversa · saída maker ·<br/>venda em parcelas · comprar agora/vender depois ·<br/>desconto/repeg de stablecoin"]
HOLD --> GRID["Grid de stablecoin (opcional): níveis de suporte ·<br/>múltiplo da parede do livro · parede mínima ·<br/>validade da ordem · limite de spread · consenso"]
GRID --> VAL{"Validação"}
VAL -- "sem nome, sem par, triangular incompleto,<br/>menos de 2 contas" --> NAME
VAL -- ok --> CAPB{"Limite de bots do plano?"}
CAPB -- estourou --> UPB["Upgrade"]
CAPB -- ok --> SAVED["Salvo → bot aparece na barra em foco<br/>(parado, pronto para Iniciar)"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class NB,PRE,P1,P2,P3,RUNNOW,NAME,MODE,PAIRS,ACC,EX,MK,TRI,CC,RISK,HOLD,GRID,VAL,SAVED paid
class LIVEQ,LIVEERR,NOT,NOTERR,CAPB,UPB paid
```

## 18. Arbitragem: rodar e acompanhar ao vivo

```mermaid
flowchart TD
S["Iniciar (barra do bot em foco ou aba Bots)"] --> ACT{"Limite de bots ativos do plano?"}
ACT -- estourou --> UPA["Pausar outro bot ou upgrade"]
ACT -- ok --> RUN["Rodando (paper ou real)"]
RUN --> TICK["A cada tick: lê os livros das corretoras,<br/>calcula spread bruto − taxas − margem de<br/>slippage/breakeven = edge líquido"]
TICK --> DEC{"Edge líquido ≥ edge exigido?"}
DEC -- não --> NM["Quase-oportunidade registrada<br/>(motivo: sem profundidade, preço mudou,<br/>maker não executado, saída longe, etc.)"]
DEC -- sim --> RK{"Limites de risco permitem?"}
RK -- não --> REJ["Recusada por risco<br/>(contada por motivo)"]
RK -- sim --> EXE["Executa as duas pernas"]
EXE --> OUT{"Resultado"}
OUT -- "duas pernas" --> OK1["Sucesso: comprou numa, vendeu na outra"]
OUT -- "só a compra" --> HB{"Reter em venda falha?"}
HB -- sim --> HELD["Posição retida → revende no breakeven,<br/>stop, tempo máximo ou alvo que decai"]
HB -- não --> H1["Hedge de compra (limita a perda)"]
OUT -- "só a venda" --> H2["Hedge de venda"]
OUT -- "nenhuma" --> FAIL["Falha (rejeição da corretora<br/>ou cotação desatualizada)"]
RUN --> FEED["Feed ao vivo"]
FEED --> F1["Saúde: taxa de acerto · edge médio ·<br/>atualidade das cotações · melhor gap ao vivo"]
FEED --> F2["Cotações por corretora vs. melhor ·<br/>saldos livres · oportunidades · execuções"]
FEED --> F3["Quase-oportunidades → clique mostra o cálculo:<br/>preços, taxas, edge exigido, quanto faltou"]
FEED --> F4["Log de atividades (Todos/Erro/Aviso/Info)<br/>· oportunidades detectadas"]
RUN --> PR["Resultados do teste em paper: execuções limpas ·<br/>resultados lucrativos · lucro médio · saídas com<br/>hedge · falhas · alocação adaptativa por rota"]
RUN --> RC["Controles de risco: P&L de hoje · rebaixamento ·<br/>operações de hoje · perdas seguidas · exposição<br/>bruta · utilização de cada limite · exposição por<br/>corretora e por par · rotas em pausa"]
RC --> HALT{"Limite estourou?"}
HALT -- "sim (ex.: perda diária)" --> STOPPED["Operações interrompidas:<br/>retoma sozinho em X ou precisa reativar"]
RUN --> PAUSE["Pausar"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class S,ACT,UPA,RUN,TICK,DEC,NM,RK,REJ,EXE,OUT,OK1,HB,HELD,H1,H2,FAIL,FEED,F1,F2,F3,F4,PR,RC,HALT,STOPPED,PAUSE paid
```

## 19. Arbitragem: histórico, resultados e passar para real

```mermaid
flowchart TD
H["Aba Histórico (bot em foco)"] --> FIL["Filtro: Todas · Sucesso · Ignoradas · Retidas ·<br/>Hedge de compra · Hedge de venda · Falhas"]
FIL --> LIST["Operações: quando · par · rota · qtd ·<br/>edge esperado · edge real · P&L · status<br/>(Carregar mais)"]
LIST --> DET["Clique → cálculo completo: quantidade,<br/>nocional, preços detectados vs. executados,<br/>slippage, spread bruto, taxas, P&L realizado ou<br/>marcado a mercado, veredito, o que aconteceu"]
H --> HELDL["Posições retidas: abertas · travado ·<br/>não realizado"]
H --> PNL["Detalhamento de P&L (Hoje · 7d · 30d · Tudo):<br/>realizado · arbitragem · retenção ·<br/>hedge de compra · hedge de venda"]
H --> BYP["Desempenho por par (pior → melhor):<br/>líquido · taxa de acerto · retorno % · 'remover?'"]
H --> BYE["Desempenho por corretora"]
H --> PROJ["Retorno projetado (estimativa linear):<br/>retorno · por dia · por mês · por ano"]
BYP --> REV{"Resultados bons?"}
REV -- "par ruim" --> ED["Editar: tirar o par ou ajustar edge/tamanho"] --> SAVE["Salvar"]
REV -- "bom em paper" --> LIVE["Editar → Modo de operação: Operação real"]
LIVE --> GATE{"Plano permite real e<br/>aviso de risco aceito?"}
GATE -- não --> UP["Upgrade ou aceitar o aviso no dashboard"]
GATE -- sim --> SAVE
REV -- "testar variação" --> DUP["Duplicar bot ('nome (cópia)')"]
H --> DEL["Excluir → Confirmar exclusão ou Manter"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class H,FIL,LIST,DET,HELDL,PNL,BYP,BYE,PROJ,REV,ED,SAVE,LIVE,GATE,UP,DUP,DEL paid
```

## 20. Arbitragem: scanners

```mermaid
flowchart TD
SC["Aba Scanners"] --> T1["Desvio de stablecoin"]
SC --> T2["Rotas voláteis"]
SC --> T3["Convergência de perps"]
SC --> T4["P2P"]
SC --> T5["Funding"]
SC --> T6["Triangular"]
SC --> T7["DEX ↔ CEX"]
T1 --> T1F["Filtros: dias mínimos de histórico · amplitude<br/>diária mínima (bps) · máximo de dias com peg rompido ·<br/>suportes mínimos · buscar par/corretora"]
T1F --> T1R["Pares qualificados: corretoras, desconto atual,<br/>amplitude média, líquido após custo, suportes, alertas<br/>+ prévia de rejeitados"]
T1R --> T1U["'Usar estratégia de desvio de stablecoin em paper'<br/>→ formulário do bot preenchido"]
T2 --> T2F["Filtro: edge líquido mínimo (bps)"] --> T2R["Rotas: comprar na X → vender na Y,<br/>líquido de bruto, taxas, profundidade no topo"]
T2R --> T2U["'Usar rota em paper' → formulário preenchido"]
T3 --> T3R["Long na mais barata, short na mais cara:<br/>gap bruto, parte que converge, baseline,<br/>taxas, funding, profundidade (só sinal)"]
T4 --> T4F["Moeda fiduciária · ticket (USDT) ·<br/>método de pagamento · só anúncios abertos<br/>a contas novas"]
T4F --> T4R["Rotas: aceitar os dois anúncios ou aceitar<br/>e publicar o seu · bruto, custos, líquido,<br/>por ticket · rejeitadas · envio ao exterior via USDT ·<br/>anúncios por corretora · histórico 24h"]
T4R --> T4P["Testar rotas P2P em paper: nome · líquido mínimo ·<br/>janela de pagamento · tempo de transferência ·<br/>operações simultâneas · tipos de rota<br/>→ 'Criar e iniciar bot em paper'"]
T4P --> T4B["Bots P2P: Iniciar/Pausar · Zerar · Excluir ·<br/>resultados: encerradas, em andamento, ganhas/perdidas,<br/>P&L, anunciado vs. realizado"]
T5 --> T5F["Tipo: perp/perp, spot/perp ou ambos ·<br/>corretoras em que você opera ·<br/>incluir rotas não verificadas"]
T5F --> T5R["Rotas: long, short, carry/dia, custos, equilíbrio,<br/>líquido 24h/7d/30d, real 7d · maior e menor<br/>funding agora (só sinal)"]
T6 --> T6R["Ciclos USDT → ALT → BTC → USDT por corretora:<br/>bruto, taxas, líquido, cabe no tamanho, por que não<br/>(só sinal)"]
T7 --> T7R["Mesmo token on-chain (7 redes EVM e Solana)<br/>vs. corretora: direção, preços, gas, líquido $,<br/>roteado por (só sinal)"]
SC --> REQ["Testes em paper solicitados:<br/>'par · corretora → carregar' num grid de 1 corretora"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class SC,T1,T2,T3,T4,T5,T6,T7,T1F,T1R,T1U,T2F,T2R,T2U,T3R,T4F,T4R,T4P,T4B,T5F,T5R,T6R,T7R,REQ paid
```

## 21. Arbitragem: predição (Polymarket), latência, backtest e auto-sweep

```mermaid
flowchart TD
subgraph PM["Arb. de predição (Polymarket)"]
  P0["Existe edge? Veredito: sem edge · marginal ·<br/>edge presente · sem dados (janela em horas)"]
  P0 --> P1["Métricas: episódios executáveis, mercados vistos,<br/>edge no topo vs. em profundidade, tamanho<br/>executável, persistência, lucro teórico"]
  P2["Configuração não custodial: sua carteira de<br/>depósito 0x… → Delegar / Atualizar / Revogar<br/>status: ativo · delegado · não configurado"]
  P3["Bots de predição: Ativar / Pausar / Excluir"]
  P4["Criar bot de predição: nome · paper ou real ·<br/>margem líquida mín. · taxa do vencedor ·<br/>reserva de gas · nocional máx. · liquidez mín. ·<br/>mercados: YES+NO binário, cesta neg-risk,<br/>lado de venda → Criar bot"]
  P4 --> P3
  P5["Oportunidades ao vivo (por bot ou todos):<br/>custo por set, sets, nocional, lucro estimado"]
end
subgraph LT["Latência"]
  L1["Corretoras (REST) e RPCs de blockchain:<br/>última, p50, p95, mín, máx, disponível, bloco"]
  L1 --> L2["Roteamento ao vivo ou consultivo · mais rápido<br/>de N · alternativas · Atualizar agora"]
end
subgraph BT["Backtest"]
  B1["Reproduz livros de ofertas gravados (hoje pelo<br/>terminal do serviço; tela no painel chega em breve)"]
end
subgraph SW["Auto-sweep (por conta)"]
  W1["Escolhe a conta"] --> W2["Configurações: ativar · stablecoin de destino ·<br/>limite (USD) · nocional mínimo · ativos excluídos ·<br/>margem de breakeven · reservas · preços mínimos ·<br/>taxa taker · intervalo · idade mínima · estilo<br/>mercado ou maker · validade maker → Salvar"]
  W1 --> W3["Conversão manual: ativo de origem · quantidade ·<br/>para → Converter (ou 'Converter mesmo assim'<br/>se abaixo do breakeven)"]
  W1 --> W4["Histórico de conversões: quando, rota,<br/>solicitado, executado, origem"]
end
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class P0,P1,P2,P3,P4,P5,L1,L2,B1,W1,W2,W3,W4 paid
```

## 22. Mercados

```mermaid
flowchart TD
MK["Markets"] --> D["Painel de derivativos"]
MK --> S["Sentimento"]
MK --> T["Ferramentas de mercado"]
MK --> R["Leitor de gráfico"]
MK --> N["Notícias e tom"]
MK --> Z["Tamanho de posição"]
MK --> G["Glossário"]
D --> D1["Mercados cobertos · open interest · funding<br/>ponderado por OI · leituras · o que se destaca<br/>(Auto 60s · Atualizar)"]
D1 --> D2["Tabela por mercado: preço, variação 24h, OI,<br/>ΔOI 24h e 7d, OI/volume, funding previsto e anual,<br/>liquidações long/short, spread, % no bid, fluxo<br/>(ordenar por qualquer coluna)"]
D2 --> D3["Clique no mercado → detalhe: preço ao vivo,<br/>posição na faixa 24h, OI 7 dias, funding liquidado,<br/>linha do tempo de liquidações, microestrutura,<br/>cobertura dos dados"]
S --> S1["Índice de sentimento 0–100 (medo extremo →<br/>ganância extrema) · variação 1h/24h · confiança ·<br/>lotação (longs ou shorts lotados)"]
S1 --> S2["Componentes: nota, peso, contribuição,<br/>dado bruto · leituras recentes · Atualizar"]
T --> T1["Símbolos · corretora · intervalo · lado<br/>→ indicadores e comparação entre corretoras"]
R --> R1["Envia foto ou print · símbolo e timeframe<br/>opcionais · preço máximo e mínimo do gráfico"]
R1 --> R2["Qualidade da leitura · plano de trade (entrada,<br/>stop, alvo, risco/retorno) · prós e contras ·<br/>estrutura · candles · suportes e resistências ·<br/>indicadores"]
N --> N1["Filtrar por ativo → Carregar manchetes"]
N1 --> N2["Tom das manchetes · com que frequência a nota<br/>acerta · erros de direção · pontuar suas<br/>próprias manchetes"]
Z --> Z1["Entrada · stop · tamanho da conta · risco por<br/>trade (%) · alavancagem (opcional) → Calcular"]
G --> G1["Padrões, candles, indicadores, níveis,<br/>planejamento: como medimos, o que não é,<br/>como costuma falhar"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class MK,D,S,T,R,N,Z,G,D1,D2,D3,S1,S2,T1,R1,R2,N1,N2,Z1,G1 auth
```

## 23. Scanner de mercado

```mermaid
flowchart TD
SC["Menu → Scanner"] --> RB["Encontre mercados que batem com suas regras"]
RB --> RULE["Cada regra: métrica (pico de volume, volatilidade<br/>ATR %, força de tendência ADX, distância da SMA/EMA,<br/>posição nas Bandas de Bollinger, posição na faixa,<br/>preço) · período · condição · valor"]
RULE --> ADD["Adicionar outra regra (todas precisam bater)"]
RULE --> TF["Timeframe"] --> RUN["Rodar varredura"]
RUN --> LIM{"Mercados por varredura<br/>dentro do plano?"}
LIM -- não --> UP["Upgrade"]
LIM -- sim --> RES["Resultados: N mercados de M varridos,<br/>ordenados pela métrica, valores de cada regra"]
RES --> CB["'Criar bot neste mercado'<br/>→ assistente já com o ativo"]
SC --> SD["Detector de setups (só paper):<br/>direção, nota, tipo, gatilho, invalidação,<br/>compressão, volume"]
SD --> CB
SC --> CR["Leitor de gráfico: padrões de preço concluídos<br/>→ Ler gráficos"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class SC,RB,RULE,ADD,TF,RUN,RES,SD,CR auth
class LIM,UP paid
class CB novo
```

## 24. Opções

```mermaid
flowchart TD
O["Opções"] --> AC{"Conta / venue"}
AC -- "Papel (padrão)" --> PAPER["Dados ao vivo, execuções simuladas"]
AC -- "Conectar chaves da Deribit" --> K["Venue (Deribit Testnet ou Deribit) · rótulo ·<br/>Client ID · segredo (só negociação, sem saque)<br/>→ Conectar chaves"]
K --> KS{"Qual conta?"}
KS -- Testnet --> TN["Ordens na testnet da Deribit"]
KS -- Produção --> LV["Ao vivo: ordens com fundos reais"]
O --> U["Ativo subjacente (BTC, ETH)"]
U --> VRP["Sinal VRP: vol implícita (DVOL) vs. realizada 30d,<br/>spread, z-score → cara (vender vol) · barata<br/>(comprar vol) · neutra · aquecendo"]
VRP --> INT["Intenção da estratégia: iron condor vendido ou<br/>comprado, com viés de put · pernas: direção,<br/>instrumento, ação, contratos"]
INT --> SEND1["Carregar · Enviar iron condor<br/>(todas as pernas de uma vez)"]
U --> CH["Cadeia de opções: vencimento perto de 30 dias,<br/>strike ATM destacado, compra, venda, IV de marca"]
CH --> ORD["Ordem: instrumento · lado · contratos · tipo<br/>mercado ou limitada · preço limite · straddle<br/>(perna call/put pareada) → Enviar ordem"]
ORD --> CAP{"Posições abertas<br/>dentro do plano?"}
CAP -- não --> UPO["Upgrade"]
SEND1 & CAP --> POS["Suas posições: líquido, entrada média, marca,<br/>realizado, não realizado, totais"]
POS --> RK["Risco: delta, gamma, vega e theta líquidos ·<br/>hedge sugerido no perpétuo → Fazer hedge do delta"]
POS --> MG["Por posição: dias para o vencimento →<br/>Fechar ou Rolar"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class O,AC,PAPER,K,KS,TN,LV,U,VRP,INT,SEND1,CH,ORD,POS,RK,MG auth
class CAP,UPO paid
```

## 25. Análises e assistente de IA

```mermaid
flowchart TD
A["Menu → Análises"] --> HB{"Tem bots?"}
HB -- não --> EMP["'Ainda não há bots' →<br/>Criar meu primeiro bot"]
HB -- sim --> ACC["Performance da conta (bots + arbitragem):<br/>P&L vitalício · retorno sobre o capital (anualizado) ·<br/>Sharpe · drawdown máximo · bots ativos"]
ACC --> ACC2["Retornos mensais e anuais · curva de capital ·<br/>drawdown · volume no tempo · P&L por hora e por<br/>dia da semana · melhor/pior hora e dia ·<br/>P&L e retorno por bot"]
HB -- sim --> SEL["Escolhe um bot (botões no topo)"]
SEL --> IND["Indicadores ao vivo: preço, volume, RSI, MACD,<br/>EMAs, VWAP, Bollinger, sinal"]
SEL --> PERF["Resumo: trades, taxa de acerto, ganhos, perdas,<br/>P&L, trade médio, melhor e pior · fator de lucro ·<br/>nocional médio · recomendação · último trade"]
SEL --> HIST["Histórico de trades: lado, qtd, total, P&L, horário"]
SEL --> LOG["Registro de atividade: cada avaliação do mercado,<br/>o que decidiu e por quê (TRADE, ENTER, EXIT,<br/>REBALANCE, WARMUP, ERROR)"]
AG["Menu → Agente (chat com IA)"] --> AG1["Pergunta livre ou sugestões: configurar bot,<br/>backtest vs. real, tamanho de posição"]
AG1 --> AG2["Resposta com contexto da plataforma"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class A,HB,ACC,ACC2,SEL,IND,PERF,HIST,LOG,AG,AG1,AG2 auth
class EMP novo
```

## 26. Automação e alertas

```mermaid
flowchart TD
A["/automation"] --> T["Gatilhos por evento"]
A --> WH["Alertas TradingView / webhook"]
A --> VO["Excedente de volume"]
A --> TRL["Status / ativar teste grátis"]
T --> T1["Define condição"] --> T2{"Ação"}
T2 -- "notificar" --> N["Notificação"]
T2 -- "executar trade (Pro+)" --> BOT["Ordem no bot escolhido"]
BOT -.-> NB["Sem bot: atalho para criar um"]
WH --> WH1["Gera URL secreta do webhook para um bot"] --> WH2["TradingView envia alerta"] --> BOT
VO --> VO1["Valor extra em USD para operar além do limite"]
N --> CH{"Canal"}
CH --> C1["E-mail"]
CH --> C2["Telegram"]
CH --> C3["Discord"]
CH --> C4["Sino no site"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class A,T,T1,T2,N,CH,C4,TRL auth
class WH,WH1,BOT,VO,VO1 paid
class WH2,C1,C2,C3 ext
class NB novo
```

## 27. Marketplace, presets e copy trading

```mermaid
flowchart TD
M["/marketplace"] --> BR["Estratégias: preço, cópias,<br/>licença, avaliações"]
BR --> BUY{"Grátis ou paga?"}
BUY -- grátis --> CP["Copiar para minha conta"]
BUY -- paga --> PAY["Comprar"] --> CP
CP --> WZ["Vira um bot no Construtor"]
BR --> RT["Avaliar estratégia"]
MY["Meu bot"] --> PUBF["Publicar: título, descrição,<br/>tipo, risco, preço, config"] --> M
PRE["/trading-presets"] --> PS["Presets testados em backtest"] --> AP["Aplicar com um clique"] --> WZ
CT["/copy-trading"] -. "redireciona" .-> PRE
FEAT["Líderes em destaque"] --> FOL{"Seguir em simulação ou real?"} --> WZ
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class M,BR,BUY,RT,MY,PUBF,PRE,PS,CT,FEAT,CP,WZ,AP auth
class PAY,FOL paid
```

## 28. On-chain: Solana e EVM

```mermaid
flowchart LR
subgraph SOL["Solana"]
S1["Contadores públicos do tesouro"] --> S2["Cola chave pública da carteira"]
S2 --> S3["Estado do vault e configuração de risco"]
S3 --> S4{"Ação"}
S4 --> S5["Inicializar vault"]
S4 --> S6["Depositar"]
S4 --> S7["Sacar"]
S4 --> S8["Atualizar risco"]
S5 & S6 & S7 & S8 --> S9["Assina na Phantom, Backpack ou Solflare"]
end
subgraph EVM["EVM"]
E1["Conecta MetaMask, Rabby,<br/>Coinbase Wallet ou Brave"] --> E2["Escolhe rede e tokens"]
E2 --> E3["Cotação: rota + taxa"]
E3 --> E4{"Allowance suficiente?"}
E4 -- não --> E5["Assina aprovação"] --> E6
E4 -- sim --> E6["Assina swap"]
E6 --> E7["Status e histórico de swaps"]
end
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class S1,S2,S3,S4,S5,S6,S7,S8,E1,E2,E3,E4,E7 paid
class S9,E5,E6 ext
```

## 29. Perfil

```mermaid
flowchart TD
P["Perfil"] --> LG{"Logado?"}
LG -- não --> LGN["'Entre para ver seu perfil' → login"]
LG -- sim --> S1["Dados: usuário, e-mail,<br/>status do e-mail, plano, 2FA"]
S1 --> S2["Métodos de login: senha, Google, X, Discord,<br/>carteiras → vincular / desvincular"]
S2 --> S3["Segurança: Ativar 2FA → QR code e chave<br/>→ digita código → Verificar (ou desativar)"]
S3 --> S4["Notificações: canal (e-mail, Telegram chat ID,<br/>Discord webhook) → limites de ganho e perda de PnL,<br/>aviso de drawdown, relatório agendado,<br/>boletim de mercado grátis → Salvar → Enviar teste"]
S4 --> S5["Alertas de preço: símbolo, acima ou abaixo,<br/>preço, nota → Adicionar · lista → Remover"]
S5 --> S6["Uso do plano: quanto resta de cada limite"]
S6 --> S7["Plano e cobrança: resumo → abrir portal<br/>· anual parcelado: status, cancelar, retomar"]
S7 --> S8["Upgrade: escolhe plano → mensal, anual,<br/>anual à vista ou cripto → checkout"]
S8 --> S9["Conexões: carteira e exchanges (seção 07)"]
S9 --> S10["Chaves de API pessoais: nome → Criar<br/>(mostrada uma vez) → copiar prompt do agente<br/>· lista → Revogar"]
S10 --> S11["Seus dados: exportar · excluir conta (confirma)"]
S11 --> S12["Afiliado: criar meu link"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class P,LG,S1,S3,S4,S5,S6,S11,S12 auth
class LGN pub
class S7,S8,S10 paid
class S2,S9 novo
```

## 30. Afiliado e revenda

```mermaid
flowchart TD
subgraph AF["Afiliado"]
A1["/affiliate"] --> A2["Ranking público de afiliados"]
A1 --> A3["Registrar como afiliado"] --> A4["Link com ?ref="]
A4 --> A5["Indicado se cadastra e paga"] --> A6["Comissão em níveis"]
A6 --> A7["Ganhos: árvore de indicados, análises,<br/>saldo, histórico, saque"]
end
subgraph RS["Revenda"]
R1["/reseller"] --> R2["Registrar como revendedor"]
R2 --> R3["Gera link de revenda"]
R2 --> R4["Comprar licenças com desconto:<br/>cotação → checkout"]
R3 --> R5["Cliente compra pelo link"]
R5 --> R6["Vendas registradas"]
R6 --> R7["Ganhos: análises, saldo, histórico, saque"]
end
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class A1,A2 pub
class A3,A4,A7,R1,R2,R3,R6,R7 auth
class A5,A6,R4,R5 paid
```

## 31. Empresas, organizações e gestores de fundos

```mermaid
flowchart TD
B["/business"] --> BR["Formulário: organização, contato,<br/>escopo, implantação, escala"] --> SALES["Vendas responde em até 1 dia útil"] --> ENT["Conta Enterprise"]
ENT --> ORG["Operações → Organização"]
ORG --> O1["Membros e papéis (RBAC)"]
ORG --> O2["SSO SAML"]
ORG --> O3["White-label: nome, logo, cores"]
ORG --> O4["Mesas de trading e risco por mesa"]
ORG --> O5["Webhooks e chaves de API da org"]
ORG --> O6["Limites, retenção, SLA, governança"]
ORG --> O7["Auditoria e pesquisa da org"]
O2 --> LOGIN["Membros entram pelo botão SSO no login"]
FUND["Plano Fund ou Enterprise"] --> F["/funds"]
F --> F1["Criar fundo"] --> F2["Contas gerenciadas de clientes"]
F2 --> F3{"Cliente deu consentimento<br/>só para operar?"}
F3 -- não --> F4["Conta não pode ser ativada"]
F3 -- sim --> F5["Implantar estratégia validada<br/>(padrão: simulação)"]
F5 --> F6["Performance agregada"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class B,BR pub
class SALES,ENT,ORG,O1,O2,O3,O4,O5,O6,O7,LOGIN,FUND,F,F1,F2,F3,F4,F5,F6 adm
```

## 32. Telegram e Discord

```mermaid
flowchart TD
U["Usuário abre o bot"] --> ST["/start · /help · /guide"]
ST --> PUB["Sem login: /public · /market · /agent"]
ST --> AC{"Tem conta?"}
AC -- não --> REG["/register email senha [usuário]"]
AC -- sim --> LOG["/login usuário senha"]
REG --> LOG
LOG --> SUB["/subscribe alerts, daily, weekly ou all"]
LOG --> CMD["Comandos com login"]
CMD --> C1["/bots · /trades · /brokers · /credentials"]
CMD --> C2["/backtests · /montecarlo · /risk"]
CMD --> C3["/limit · /dca · /copy · /sniper · /portfolio"]
CMD --> C4["/swaps · /connectwallet"]
CMD --> C5["/marketplace · /orgs · /audit · /reports"]
CMD --> C6["/billing · /usage"]
CMD --> C7["/alerts · /notifications · /profile"]
CMD --> OUT["/logout"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class U,ST,PUB,AC,REG ext
class LOG,SUB,CMD,C1,C2,C3,C5,C7,OUT auth
class C4,C6 paid
```

## 33. App Vision (Android)

```mermaid
flowchart LR
I["Instala o APK"] --> RD["Read: foto ou screenshot<br/>+ limites de preço opcionais"]
RD --> UP["Envia a imagem para análise"]
UP --> RES["Result: qualidade e avisos → plano de trade<br/>→ estrutura, padrões, S/R, indicadores → barras"]
RES --> CSV["Exportar barras CSV"]
I --> MKT["Markets: 40+ ferramentas ao vivo"]
I --> NEWS["News: manchetes com tom"]
I --> LRN["Learn: glossário"]
I --> ACC["Account: idioma, watchlist,<br/>plano, privacidade, servidor"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class I,RD,UP,RES,CSV,MKT,NEWS,LRN,ACC ext
```

## 34. Agentes de IA (API de produtos e MCP)

```mermaid
flowchart TD
P["Perfil → Chaves de API pessoais"] --> PL{"Plano pago?"}
PL -- não --> UP["Link para upgrade"]
PL -- sim --> CR["Nome → cria a chave<br/>(mostrada uma única vez)"]
CR --> PR["Prompt pronto apontando o agente para /SKILL.md"]
PR --> HOW{"Como o agente conecta"}
HOW -- REST --> REST["/api/products/* com a chave"]
HOW -- MCP --> MCP["/mcp com a chave"]
REST & MCP --> LIM["Mesmos limites de plano e registro de uso"]
CR --> LIST["Lista: criada em, último uso"] --> REV["Revogar"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class P,PL,LIST,REV auth
class UP,CR,PR,LIM paid
class HOW,REST,MCP ext
```

## 35. Admin interno

```mermaid
flowchart LR
L["Login de admin + código por e-mail"] --> V["Painel admin"]
V --> V1["Usuários"]
V --> V2["Métricas de negócio"]
V --> V3["Credenciais, ordens, risco,<br/>auditoria, relatórios"]
V --> V4["Editar estratégias do marketplace"]
L --> D["Aba Admin no dashboard: avisos e broadcast"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef novo fill:#f59e0b2e,stroke:#d97706,stroke-width:2.5px,stroke-dasharray:6 3
class L,V,V1,V2,V3,V4,D adm
```
