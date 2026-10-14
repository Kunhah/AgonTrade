# Fluxos do usuário EpochalQuant

Código Mermaid de cada fluxograma. Estado do código em 02/10/2026.
Cores: azul = público, verde = requer login, roxo = depende do plano, laranja = admin/Enterprise, cinza = serviço externo.

## 01. Mapa geral

```mermaid
flowchart LR
subgraph IN["Canais de entrada"]
  A1["Home / Preços"]
  A2["Blog, Notícias,<br/>páginas SEO /trade /compare"]
  A3["Ferramentas grátis /tools"]
  A4["Freebies (isca por e-mail)"]
  A5["Link de afiliado ou revenda"]
  A6["Bot Telegram / Discord"]
  A7["App Android / Vision"]
  A8["Agente de IA via API/MCP"]
end
IN --> R["Cadastro<br/>(form ou Google / X / Discord)"]
R --> C["Confirma e-mail<br/>→ teste Pro 14 dias"]
C --> L["Login<br/>(+ código e-mail / TOTP)"]
L --> P{"Escolheu plano pago<br/>no cadastro?"}
P -- sim --> PAY["Checkout<br/>cartão ou cripto"]
P -- não --> D
PAY --> D["Dashboard"]
D --> B1["Conectar corretora"]
B1 --> B2["Criar bot → pesquisar → iniciar"]
D --> B3["Mercados, Scanner, Opções"]
D --> B4["Automação e alertas"]
D --> B5["Marketplace / Presets"]
D --> B6["On-chain Solana / EVM"]
D --> B7["Perfil, plano, notificações"]
D --> B8["Afiliado / Revenda"]
D --> B9["Organização e Fundos"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
class A1,A2,A3,A4,A5,R,C,L pub
class A6,A7,A8 ext
class D,B1,B2,B3,B4,B5,B7,B8 auth
class PAY,B6 paid
class B9 adm
```

## 02. Visitante e aquisição

```mermaid
flowchart TD
V["Visitante chega"] --> H["Home /{lang}"]
H --> PR["Preços /pricing"]
H --> BL["Blog e Notícias"]
H --> SEO["Landing SEO<br/>/trade/{ativo}/{exchange}<br/>/trade-on/{exchange}<br/>/compare/{concorrente}"]
H --> GUIA["Guias: iniciante,<br/>API de corretora, JSON de bot"]
H --> DL["Download apps Android"]
H --> SUP["Suporte / FAQ"]
H --> BIZ["Empresas /business"]
H --> T["Ferramentas grátis /tools"]
H --> FB["Freebies /freebies"]
BL --> NL["Assinar newsletter"]
T --> T1["Tamanho de posição"]
T --> T2["Analisador de diário de trades"]
T --> T3["Backtest de portfólio"]
T --> T4["Leitor de gráfico (foto)"]
T1 & T2 & T3 & T4 --> Q{"Cota diária<br/>acabou?"}
Q -- não --> RES["Resultado"]
Q -- sim --> WALL["Parede de conta:<br/>crie conta grátis<br/>e use sem limite"]
FB --> FBF["Nome + e-mail"] --> FBE["Recebe materiais por e-mail"]
BIZ --> BIZR["Formulário /business/request"] --> LEAD["Lead para vendas<br/>(resposta 24–48h)"]
PR --> CTA["Começar / Assinar"]
WALL --> REG["Cadastro"]
CTA --> REG
SEO --> REG
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
class V,H,PR,BL,SEO,GUIA,DL,SUP,BIZ,T,FB,NL,T1,T2,T3,T4,Q,RES,WALL,FBF,FBE,CTA,REG pub
class BIZR,LEAD adm
```

## 03. Cadastro e confirmação de e-mail

```mermaid
flowchart TD
S["/register"] --> OA{"Como quer entrar?"}
OA -- "Google / X / Discord" --> OAF["OAuth no provedor"] --> SESS["Sessão criada"] --> DASH["Dashboard"]
OA -- "Formulário" --> P1["Passo 1: usuário, e-mail, senha"]
P1 --> P2["Passo 2: plano + ciclo<br/>(mensal / anual / anual parcelado)<br/>+ forma de pagamento (cartão / cripto)"]
P2 --> LEG["Aceita Termos e aviso de risco"]
LEG --> CAP["Captcha (Turnstile)"]
CAP --> VAL{"Validação"}
VAL -- "e-mail descartável,<br/>usuário em uso,<br/>senha fraca" --> P1
VAL -- ok --> OK["/register/success<br/>'Verifique seu e-mail'"]
OK --> MAIL["E-mail de confirmação"]
MAIL --> CONF["Clica no link"]
CONF --> TR{"Já usou teste<br/>ou já paga?<br/>Limite por IP?"}
TR -- não --> TRIAL["Teste Pro de 14 dias ativado"]
TR -- sim --> NOTR["Conta confirmada sem teste"]
TRIAL & NOTR --> LOGIN["Login com ?registered=1<br/>+ tier, billing, ref"]
LOGIN --> ALW["Cartão opcional:<br/>aprovar allowance on-chain<br/>(e registrar indicação)"]
ALW --> NEXT["Segue para o fluxo de login"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class S,OA,P1,P2,LEG,CAP,VAL,OK,CONF,TR,NOTR,LOGIN,NEXT pub
class OAF,MAIL ext
class SESS,DASH auth
class TRIAL,ALW paid
```

## 04. Login, verificação em duas etapas e senha

```mermaid
flowchart TD
L["/login"] --> M{"Método"}
M -- "usuário + senha" --> CR["Credenciais"]
M -- "SSO da organização" --> SSO["Informa ID da org<br/>→ login SAML no IdP"] --> DASH
M -- "Google / X / Discord" --> OA["OAuth"] --> DASH
M -- "Esqueci a senha" --> RP["/reset-password"]
RP --> RP1["Informa e-mail"] --> RP2["Recebe link"] --> RP3["Define nova senha"] --> L
CR --> E{"Pede código por e-mail?"}
E -- "admin, 2FA por e-mail ligado,<br/>ou IP e dispositivo novos" --> EC["Digita código de 6 dígitos<br/>enviado por e-mail"]
E -- não --> T
EC --> T{"TOTP ativado?"}
T -- sim --> TC["Digita código do app autenticador"] --> CK
T -- não --> CK{"Veio com plano pago<br/>na URL?"}
CK -- sim --> PAY["Cria checkout<br/>(ver seção 05)"]
CK -- não --> AD{"É admin?"}
AD -- sim --> ADM["Painel admin"]
AD -- não --> DASH["/{lang}/dashboard"]
DASH --> OUT["Sair (menu da conta)<br/>→ volta para a home"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
class L,M,CR,RP,RP1,RP2,RP3,E,EC,T,TC,CK,OA pub
class DASH,OUT auth
class PAY paid
class SSO,AD,ADM adm
```

## 05. Planos, pagamento e cobrança

```mermaid
flowchart TD
ORI["Origem: cadastro, /pricing,<br/>home, perfil (upgrade), /billing no bot"] --> LG{"Logado?"}
LG -- não --> LOGIN["Login com plano na URL"] --> CRT
LG -- sim --> CRT["Cria pagamento<br/>plano + ciclo + forma + cupom + revenda"]
CRT --> G{"Forma de pagamento"}
G -- "Cartão / Link / PayPal / carteira" --> HOST["Checkout hospedado<br/>(Stripe, Paddle ou FastSpring,<br/>conforme configuração)"]
G -- "Cripto" --> INV["Página da fatura cripto<br/>/payment/crypto/{id}<br/>token, destinatário, valor"]
INV --> POLL["Status atualiza sozinho<br/>até confirmar na rede"]
HOST --> WH["Webhook do provedor"]
POLL --> WH2["Pagamento confirmado"]
WH & WH2 --> PROV["Plano liberado<br/>+ bots sincronizados<br/>+ e-mail + comissão de afiliado/revenda"]
PROV --> DASH["Dashboard com novos limites"]
DASH --> PORT["Portal de cobrança<br/>(cartão, faturas, cancelar)"]
DASH --> INST["Anual parcelado:<br/>status, pausar, retomar"]
DASH --> OVR["Excedente de volume:<br/>definir valor extra permitido"]
INV -. "expira sem renovar" .-> LAPSE["Plano volta ao anterior"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
class ORI,LG,LOGIN,DASH auth
class CRT,G,INV,POLL,PROV,PORT,INST,OVR,LAPSE paid
class HOST,WH,WH2 ext
```

## 06. Conectar corretora

```mermaid
flowchart TD
ST["Dashboard → Corretoras"] --> TY{"Tipo de corretora"}
TY -- "CEX: Binance, Bybit, OKX,<br/>KuCoin, Bitget, MEXC, Kraken, BloFin" --> DL["Botão Conectar abre a página<br/>de criação de API na exchange<br/>+ checklist de permissões e IP"]
DL --> PASTE["Cola API key, secret<br/>(e passphrase em OKX / Coinbase)"]
TY -- "Coinbase" --> CB["OAuth Coinbase"] --> SAVE
TY -- "Hyperliquid" --> HL["Conecta carteira e<br/>autoriza agent wallet"] --> SAVE
TY -- "On-chain: PancakeSwap,<br/>SushiSwap, GMX V2" --> W["Informa carteira e rede"] --> APR["Aprova allowance no contrato<br/>(link para o contrato no explorer)"] --> SAVE
PASTE --> SAVE["Chave salva criptografada"]
SAVE --> LIST["Lista de chaves"]
LIST --> ED["Editar: revela e rotaciona<br/>(mesmo ID, bots continuam ligados)"]
LIST --> RV["Revogar"]
SAVE --> LIM{"Limite de corretoras<br/>do plano"}
LIM -- "atingido" --> UP["Convite para upgrade"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class ST,TY,PASTE,SAVE,LIST,ED,RV,W auth
class DL,CB,HL,APR ext
class LIM,UP paid
```

## 07. Ciclo de vida do bot

```mermaid
flowchart TD
B0["Builder"] --> SRC{"Ponto de partida"}
SRC -- "Do zero" --> F["Formulário: corretora, símbolo,<br/>estratégia, tamanho de posição"]
SRC -- "Estratégia validada /<br/>quiz de iniciante" --> F
SRC -- "Preset / Marketplace" --> F
SRC -- "JSON do bot" --> F
F --> MODE{"Simulação ou ao vivo?"}
MODE --> CREATE["Criar bot"]
CREATE --> CAP{"Limite de bots<br/>do plano?"}
CAP -- "estourou" --> UPS["Upsell / upgrade"]
CAP -- ok --> CARD["Card do bot na lista"]
CARD --> RS["Pesquisa"]
RS --> R1["Backtest"]
RS --> R2["Monte Carlo"]
RS --> R3["Walk-forward"]
RS --> R4["Relatório de pesquisa completo<br/>APROVADO / REPROVADO / PRECISA DE MAIS DADOS"]
CARD --> START["Iniciar"]
START --> RUN["Rodando"]
RUN --> TABS["Abas do bot: Gráfico, Análises,<br/>Indicadores, Histórico, Pesquisa,<br/>ML, Trade manual, Config"]
RUN --> RISK["Limites de risco<br/>(perda diária, tamanho máx.)"]
RUN --> ALRT["Notificações de trade<br/>e de limites de PnL"]
RUN --> STOP["Parar"]
CARD --> PUB["Publicar no marketplace"]
CARD --> DEL["Excluir"]
TABS --> EXP["Relatório de trades<br/>JSON / CSV"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class B0,SRC,F,MODE,CREATE,CARD,START,RUN,TABS,RISK,ALRT,STOP,DEL,EXP,PUB auth
class CAP,UPS,RS,R1,R2,R3,R4 paid
```

## 08. Mapa do dashboard

```mermaid
flowchart LR
D["Dashboard"] --> W1["Builder"]
D --> W2["Markets"]
D --> W3["Corretoras"]
D --> W4["Automação"]
D --> W5["Opções"]
D --> W6["Operações"]
D --> W7["Marketplace"]
D --> W8["Blockchain"]
D --> W9["Admin"]
W1 --> W1a["Criar bot · lista de bots · abas por bot"]
W2 --> W2a["Painel de derivativos · Sentimento ·<br/>Ferramentas de mercado · Leitor de gráfico ·<br/>Notícias e tom · Tamanho de posição · Glossário"]
W3 --> W3a["Adicionar · editar · rotacionar · revogar chaves"]
W4 --> W4a["Ordem limite · DCA · Copy trading ·<br/>Sniper · Portfólio"]
W5 --> W5a["Cadeia, VRP, risco, ordens,<br/>hedge, rolar e fechar posições"]
W6 --> W6a["Relatórios · Auditoria · Uso do plano ·<br/>Segurança · Ciclo de vida · Gestão de risco"]
W6 --> W6b["Risco da org · Organização"]
W7 --> W7a["Estratégias publicadas · comprar · copiar"]
W8 --> W8a["Painéis Solana e EVM"]
W9 --> W9a["Usuários · métricas de negócio · avisos"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class D,W1,W2,W3,W4,W5,W6,W7,W1a,W2a,W3a,W4a,W5a,W6a,W7a auth
class W8,W8a paid
class W6b,W9,W9a adm
```

## 09. Mercados, scanner, opções e análises

```mermaid
flowchart TD
NAV["Menu (logado)"] --> MK["/markets<br/>mesmo painel da aba Markets"]
NAV --> SC["/scanner"]
NAV --> OP["/options"]
NAV --> AU["/automation"]
NAV --> AN["/analytics"]
NAV --> AG["/agent (chat IA)"]
SC --> SC1["Escolhe regras: métrica, período,<br/>condição, valor, timeframe"] --> SC2["Mercados que batem<br/>+ padrões de gráfico concluídos"]
SC2 --> SC3{"Limite de mercados<br/>por varredura"}
OP --> OP1["Escolhe venue e subjacente"] --> OP2["Cadeia de opções, VRP, intenção, risco"]
OP2 --> OP3["Ordem simples ou multi-perna"] --> OP4["Posições: hedge, rolar, fechar"]
AN --> AN1["Performance da conta, PnL por bot,<br/>histórico de trades"]
AG --> AG1["Pergunta livre ou sugestões:<br/>configurar bot, backtest vs real, sizing"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class NAV,MK,SC,OP,AU,AN,AG,SC1,SC2,OP1,OP2,OP3,OP4,AN1,AG1 auth
class SC3 paid
```

## 10. Automação e alertas

```mermaid
flowchart TD
A["/automation"] --> T["Gatilhos por evento"]
A --> WH["Alertas TradingView / webhook"]
A --> VO["Excedente de volume"]
A --> TRL["Status / ativar teste grátis"]
T --> T1["Define condição"] --> T2{"Ação"}
T2 -- "notificar" --> N["Notificação"]
T2 -- "executar trade (Pro+)" --> BOT["Ordem no bot escolhido"]
WH --> WH1["Gera URL secreta do webhook<br/>para um bot"] --> WH2["TradingView envia alerta"] --> BOT
VO --> VO1["Define valor extra em USD<br/>para operar além do limite"]
N --> CH{"Canal"}
CH --> C1["E-mail"]
CH --> C2["Telegram (chat ID)"]
CH --> C3["Discord (webhook)"]
CH --> C4["Sino no site"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
class A,T,T1,T2,N,CH,C4,TRL auth
class WH,WH1,BOT,VO,VO1 paid
class WH2,C1,C2,C3 ext
```

## 11. Marketplace, presets e copy trading

```mermaid
flowchart TD
M["/marketplace"] --> BR["Navega estratégias:<br/>preço, cópias, licença, avaliações"]
BR --> BUY{"Grátis ou paga?"}
BUY -- "grátis" --> CP["Copiar para minha conta"]
BUY -- "paga" --> PAY["Comprar"] --> CP
CP --> BOT["Vira um bot no Builder"]
BR --> RT["Avaliar estratégia"]
MY["Meu bot no dashboard"] --> PUBF["Publicar: título, descrição,<br/>tipo, risco, preço, config"] --> M
PRE["/trading-presets"] --> PS["Fontes de presets testados<br/>em backtest"] --> APPLY["Aplicar com um clique"] --> BOT
CT["/copy-trading"] -. "redireciona" .-> PRE
FEAT["Dashboard: líderes em destaque"] --> FOL{"Seguir em simulação<br/>ou ao vivo?"} --> BOT
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class M,BR,BUY,CP,BOT,RT,MY,PUBF,PRE,PS,APPLY,CT,FEAT auth
class PAY,FOL paid
```

## 12. On-chain: Solana e EVM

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
  S5 & S6 & S7 & S8 --> S9["Assina no Phantom / Backpack / Solflare"]
end
subgraph EVM["EVM"]
  E1["Conecta MetaMask, Rabby,<br/>Coinbase Wallet ou Brave"] --> E2["Escolhe rede e tokens"]
  E2 --> E3["Cotação: rota + taxa"]
  E3 --> E4{"Allowance suficiente?"}
  E4 -- não --> E5["Assina aprovação"] --> E6
  E4 -- sim --> E6["Assina swap"]
  E6 --> E7["Status e histórico de swaps"]
end
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
class S1,S2,S3,S4,S5,S6,S7,S8,E1,E2,E3,E4,E7 paid
class S9,E5,E6 ext
```

## 13. Perfil e conta

```mermaid
flowchart TD
P["/profile"] --> ID["Dados: usuário, e-mail,<br/>status do e-mail, plano"]
P --> SEC["Segurança"]
SEC --> TOTP["Ativar 2FA: QR code →<br/>confirmar código"]
P --> NOT["Notificações"]
NOT --> N1["Canais: e-mail, Telegram, Discord"]
NOT --> N2["Limites de ganho / perda de PnL<br/>e alerta de drawdown"]
NOT --> N3["Relatório periódico de performance<br/>e boletim de mercado grátis"]
NOT --> N4["Alertas de preço:<br/>símbolo, acima/abaixo, preço"]
NOT --> N5["Enviar notificação de teste"]
P --> USE["Uso do plano: quanto falta de cada limite"]
P --> BILL["Cobrança: portal, anual parcelado,<br/>upgrade (cartão, anual, cripto)"]
P --> KEYS["Chaves de corretoras"]
P --> DEV["Chaves de API pessoais<br/>(agentes de IA)"]
P --> DATA["Exportar meus dados · Excluir conta"]
P --> AFF["Atalho: criar link de afiliado"]
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class P,ID,SEC,TOTP,NOT,N1,N2,N3,N4,N5,USE,KEYS,DATA,AFF auth
class BILL,DEV paid
```

## 14. Afiliado e revenda

```mermaid
flowchart TD
subgraph AF["Afiliado"]
  A1["/affiliate"] --> A2["Ranking público de afiliados"]
  A1 --> A3["Registrar como afiliado"] --> A4["Link com ?ref="]
  A4 --> A5["Indicado se cadastra e paga"] --> A6["Comissão em níveis"]
  A6 --> A7["/affiliate/earnings:<br/>árvore de indicados, análises,<br/>saldo, histórico, saque"]
end
subgraph RS["Revenda"]
  R1["/reseller"] --> R2["Registrar como revendedor"]
  R2 --> R3["Gera link de revenda"]
  R2 --> R4["Comprar licenças com desconto:<br/>cotação → checkout"]
  R3 --> R5["Cliente compra pelo link<br/>(token decodificado na home)"]
  R5 --> R6["Vendas registradas"]
  R6 --> R7["/reseller/earnings:<br/>análises, saldo, histórico, saque"]
end
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class A1,A2 pub
class A3,A4,A7,R1,R2,R3,R6,R7 auth
class A5,A6,R4,R5 paid
```

## 15. Empresas, organizações e gestores de fundos

```mermaid
flowchart TD
B["/business"] --> BR["/business/request:<br/>organização, contato, escopo,<br/>implantação, escala"] --> SALES["Vendas responde em até 1 dia útil"] --> ENT["Conta Enterprise"]
ENT --> ORG["Dashboard → Operações → Organização"]
ORG --> O1["Membros e papéis (RBAC)"]
ORG --> O2["SSO SAML"]
ORG --> O3["White-label: nome, logo, cores"]
ORG --> O4["Mesas de trading e limites de risco por mesa"]
ORG --> O5["Webhooks e chaves de API da org"]
ORG --> O6["Limites, retenção, SLA, governança"]
ORG --> O7["Auditoria e pesquisa da org"]
O2 --> LOGIN["Membros entram pelo botão SSO no /login"]
ENT --> F["/funds (nível 5+)"]
F --> F1["Criar fundo"]
F1 --> F2["Contas gerenciadas de clientes"]
F2 --> F3{"Cliente deu consentimento<br/>só para operar?"}
F3 -- não --> F4["Conta não pode ser ativada"]
F3 -- sim --> F5["Implantar estratégia validada<br/>(padrão: simulação)"]
F5 --> F6["Performance agregada"]
classDef pub fill:#3c6fd81f,stroke:#3c6fd8,stroke-width:1.5px
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
class B,BR pub
class SALES,ENT,ORG,O1,O2,O3,O4,O5,O6,O7,LOGIN,F,F1,F2,F3,F4,F5,F6 adm
```

## 16. Telegram e Discord

```mermaid
flowchart TD
U["Usuário abre o bot"] --> ST["/start · /help · /guide"]
ST --> PUB["Sem login: /public (preços, taxas,<br/>planos, gás, cotação) · /market · /agent"]
ST --> AC{"Tem conta?"}
AC -- não --> REG["/register email senha [usuário]<br/>(cria conta Free)"]
AC -- sim --> LOG["/login usuário senha"]
REG --> LOG
LOG --> SUB["/subscribe alerts | daily | weekly | all<br/>(alertas chegam no chat)"]
LOG --> CMD["Comandos com login"]
CMD --> C1["/bots · /trades · /brokers · /credentials"]
CMD --> C2["/backtests · /montecarlo · /risk"]
CMD --> C3["/limit · /dca · /copy · /sniper · /portfolio"]
CMD --> C4["/swaps (Solana e EVM) · /connectwallet"]
CMD --> C5["/marketplace · /orgs · /audit · /reports"]
CMD --> C6["/billing checkout | portal | crypto · /usage"]
CMD --> C7["/alerts · /notifications · /profile"]
CMD --> OUT["/logout (desliga entrega de alertas)"]
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
class U,ST,PUB,AC,REG ext
class LOG,SUB,CMD,C1,C2,C3,C5,C7,OUT auth
class C4,C6 paid
```

## 17. App Vision (Android)

```mermaid
flowchart LR
I["Instala APK"] --> RD["Tela Read:<br/>foto ou screenshot<br/>+ limites de preço opcionais"]
RD --> UP["Envia imagem para análise"]
UP --> RES["Tela Result:<br/>qualidade e avisos → plano de trade →<br/>estrutura, padrões, S/R, indicadores → barras"]
RES --> CSV["Exportar barras CSV"]
I --> MKT["Markets: 40+ ferramentas ao vivo"]
I --> NEWS["News: manchetes com tom"]
I --> LRN["Learn: glossário"]
I --> ACC["Account: idioma, watchlist,<br/>plano, privacidade, servidor"]
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
class I,RD,UP,RES,CSV,MKT,NEWS,LRN,ACC ext
```

## 18. Agentes de IA (API de produtos e MCP)

```mermaid
flowchart TD
P["Perfil → Chaves de API pessoais"] --> PL{"Plano pago?"}
PL -- não --> UP["Link para upgrade<br/>(lista e revogar continuam)"]
PL -- sim --> CR["Dá um nome → cria chave eqapi_live_…<br/>mostrada uma única vez"]
CR --> PR["Prompt pronto apontando o agente<br/>para /SKILL.md"]
PR --> HOW{"Como o agente conecta"}
HOW -- "REST" --> REST["/api/products/* com a chave"]
HOW -- "MCP" --> MCP["POST /mcp com a chave<br/>(rotas viram ferramentas)"]
REST & MCP --> LIM["Mesmos limites de plano<br/>e registro de uso do site"]
CR --> LIST["Lista: criada em, último uso"] --> REV["Revogar"]
classDef paid fill:#9b4dca1f,stroke:#9b4dca,stroke-width:1.5px
classDef ext fill:#6b72801f,stroke:#6b7280,stroke-width:1.5px
classDef auth fill:#0b7a5a1f,stroke:#0b7a5a,stroke-width:1.5px
class P,PL,LIST,REV auth
class UP,CR,PR,LIM paid
class HOW,REST,MCP ext
```

## 19. Admin interno

```mermaid
flowchart LR
L["Login de admin<br/>+ código por e-mail"] --> V["Painel admin"]
V --> V1["Usuários"]
V --> V2["Métricas de negócio"]
V --> V3["Credenciais, ordens, risco,<br/>auditoria, relatórios"]
V --> V4["Editar estratégias do marketplace"]
L --> D["Aba Admin no dashboard:<br/>avisos e broadcast"]
classDef adm fill:#c2410c1f,stroke:#c2410c,stroke-width:1.5px
class L,V,V1,V2,V3,V4,D adm
```
