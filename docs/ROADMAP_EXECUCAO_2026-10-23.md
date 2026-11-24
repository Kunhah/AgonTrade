# Roadmap de execução e prontidão comercial — AgonTrade

**Data:** 23 de outubro de 2026  
**Objetivo:** transformar a plataforma já construída em um produto comercial seguro, verificável e vendável, antes de ampliar escopo.

## 1. Resumo executivo

A AgonTrade já contém grande parte das superfícies de produto: bots, pesquisa, automação, dados de mercado, arbitragem, marketplace, mensageria, API, recursos empresariais e interfaces on-chain. O gargalo não é criar mais módulos. O gargalo é provar que os caminhos que movimentam dinheiro, credenciais e cobrança funcionam com segurança em produção.

### Decisão de foco

Até atingir a primeira meta comercial, a prioridade é:

1. **Segurança e correção de execução** — nenhuma ordem duplicada, perdida ou sem rastreabilidade.
2. **Cobrança e limites coerentes** — uma fonte única para preço, plano, capacidade e acesso.
3. **Jurídico e comunicação de risco** — condição de lançamento, não detalhe posterior.
4. **Lançamento controlado** — plano gratuito, paper trading, primeiras contas pagantes e suporte.
5. **Só então crescimento e funcionalidades de rede** — marketplace pago, copy trading mais amplo, white-label, novos países e novas chains.

> Não liberar operação real, marketplace pago, taxa de performance, gestão de fundos ou cofres on-chain enquanto os respectivos itens de segurança, jurídico e reconciliação não tiverem passado nos critérios desta página.

## 2. Como ler o estado atual

| Estado | Significado operacional |
|---|---|
| **Pronto para validar** | Código e interface existem, mas ainda exigem teste integrado e evidência de produção. |
| **Pronto para paper** | Pode ser usado com simulação/dados sem dinheiro real; não é permissão para cobrar ou executar ao vivo. |
| **Bloqueado para produção** | Há falha, dependência legal, stub, feature flag ou ausência de controle essencial. |
| **Planejado** | Está em documento ou fluxo, mas não deve ser apresentado como disponível. |
| **Fora de escopo intencional** | Não será construído por enquanto; não é backlog. |

### Alerta sobre a qualidade do inventário

Os documentos de estado não têm a mesma data. `COMMERCIAL_READINESS.md` foi atualizado em junho de 2026; `ROADMAP.md` em setembro; `PRODUCT.md` em outubro; e `MIGRATION_STATUS.md` descreve uma migração de 2025. Há contradições entre eles e entre preços/limites apresentados em documentos distintos.

Por isso, a primeira fase começa com uma **auditoria de verdade operacional**: cada funcionalidade deverá ser marcada por teste reproduzível, ambiente, responsável e evidência. Nenhuma frase de “pronto” em documentação substitui esse teste.

## 3. Inventário: o que existe, o que falta e o que bloqueia

### 3.1 Núcleo de bots e pesquisa

| Área | Estado | O que ainda precisa ser feito | Prioridade |
|---|---|---|---|
| Criação, edição, início/parada e histórico de bots | Pronto para validar | Teste de ponta a ponta em todas as corretoras e cenários de reinício; confirmação de idempotência e reconciliação de ordens. | P0 |
| Backtest, Monte Carlo e walk-forward | Pronto para validar | Medir fila, custo, limites, retenção e isolamento do compute de pesquisa do caminho de execução. | P1 |
| Gate de validação antes do modo real | Declarado como princípio | Teste de bypass por API, Telegram/Discord, importação de JSON, cópia de preset e alteração posterior do bot. | P0 |
| Drawdown Shield e Balanced Shield | Disponível no código, com ressalvas | Corrigir e revalidar bugs antes do modo real; publicar somente métricas reproduzíveis e disclaimer. | P0 |
| Signal por indicadores | Disponível | Não vender como edge: os testes documentam 0/400 sinais direcionais aprovados. Manter avisos no Builder e no relatório. | P1 |
| Grid e Donchian | Disponíveis/experimentais | Manter aviso por regime; bloquear marketing de retorno; usar paper por padrão enquanto não houver validação adicional. | P1 |
| Funding Fade | Paper somente | Concluir auditoria fiel à execução antes de permitir dinheiro real. | P0 |
| Cash-and-carry | Paper/validação | Validar execução das duas pernas, margem, fechamento e reconciliação; não vender como produto de rendimento. | P0 |
| Market making | Experimental/reprovado | Não promover e não liberar como estratégia comercial; só manter como pesquisa até haver mudança estrutural de microestrutura. | P2 |

### 3.2 Execução, corretoras e risco

| Área | Estado | Lacuna concreta | Prioridade |
|---|---|---|---|
| Proteção contra ordem duplicada no motor de kline | Corrigida no caminho principal | Validar sob failover e com Valkey indisponível; decidir se `EXECUTION_LEASE_STRICT` deve ser obrigatório em produção. | P0 |
| Workers de DCA, ordem limite e leaderboard de cópia | **Bloqueado em múltiplas réplicas** | Ainda não usam lease distribuído; podem duplicar trabalho/ordens se o serviço escalar. Adicionar lease ou manter explicitamente em instância única. | P0 |
| Reconciliação de ordens pendentes | Implementada | Exercitar com ordem parcialmente preenchida, timeout ambíguo, reinício de processo e indisponibilidade da corretora. | P0 |
| Fechamento de posições de arbitragem | Conhecido como incompleto | Corrigir bugs de fechamento antes de liberar arbitragem com dinheiro real. | P0 |
| Escopo de saque em API keys | Parcial | Hoje há verificações positivas para parte das exchanges. Implementar checagem por exchange quando possível e ligar `WITHDRAWAL_SCOPE_STRICT=true` no lançamento. | P0 |
| Cobertura de corretoras | Parcial | Kraken Futures não está implementada; Bitget não tem kline WebSocket; CoinEx e KuCoin não têm suporte de alavancagem. A UI deve refletir a capacidade real por corretora. | P1 |
| Chaves e criptografia | Forte, com pendências operacionais | Rotacionar segredos, configurar chave mestra no secret manager, testar recuperação e definir rotação de DEK/KEK. | P0 |
| P&L de CEX | Incompleto | O código declara que cost basis de CEX ainda não está completo. Não usar esse P&L para cobrança de performance, relatório fiscal ou promessa comercial até fechar. | P0 |

### 3.3 Cobrança, planos e monetização

| Área | Estado | Lacuna concreta | Prioridade |
|---|---|---|---|
| Stripe, cripto, cancelamento, disputa e expiração | Implementados segundo a revisão | Rodar smoke test com ambiente de homologação e depois valores reais mínimos; documentar reconciliação financeira diária. | P0 |
| Checkout e precificação visíveis no frontend | **Desativados** | Há comentários `PRICING-DISABLED` em páginas de preço, home, login, registro e revenda. Definir modelo de cobrança e reativar apenas com testes. | P0 |
| Fonte única de limites | Inconsistente | Há divergência entre tabela de planos, frontend e backend. Criar um catálogo versionado de planos/limites usado pelo backend, checkout e interface. | P0 |
| Fallback de e-mail em revogação Stripe | Incompleto | Assinaturas legadas/criadas no dashboard podem não ser rebaixadas se faltar metadado `user_email`. Implementar lookup por cliente/e-mail. | P0 |
| Créditos de computação | Desativados | A compra direta de créditos retorna erro; integrar concessão por checkout/webhook e ledger de crédito antes de vender recargas. | P1 |
| Marketplace pago | Parcial | A compra e a comissão ainda estão desligadas. Antes de ativar: pagamento, licença, reembolso, imposto, moderação, disputa e verificação de resultados. | P2 |
| Taxa de performance | Desativada | Manter desligada até parecer jurídico, P&L/cost basis correto, high-water mark auditável e processo de contestação. | P0 |
| Pix/localização Brasil | Planejado | Escolher e homologar dLocal, EBANX ou alternativa; definir NFS-e, câmbio, reembolso e suporte. | P1 |

### 3.4 Produtos de dados, IA e interfaces públicas

| Área | Estado | Lacuna concreta | Prioridade |
|---|---|---|---|
| Ferramentas de mercado | Implementadas, não publicadas | Implantar `live_collector`, diretório de dados e cache; sem coletor, dados observados de liquidação devem aparecer como `no_data`, não como zero. | P1 |
| Vision | Pronto para validar, não publicado | Build final dos APKs, política de privacidade, analytics/crash reporting, testes em aparelhos e publicação nas lojas. | P2 |
| API de produtos / MCP | Disponível com limitações | Alguns endpoints de quote/swap retornam valores/status sintéticos; documentar e bloquear para produção até integração real. | P1 |
| GraphQL | Parcial | Não cobre todo o REST. Não prometer paridade; decidir se completa cobertura é necessária ou se REST/BFF é padrão. | P2 |
| Agente de IA sobre mercado | Fora de escopo intencional | Não construir chat que responda previsão de preço. Manter sinais e caveats estruturados. | — |
| Tracking de baleias por endereço | Fora de escopo intencional | Só considerar com indexador e base de endereços rotulados; não adicionar como item de curto prazo. | — |
| Ferramentas de desenho em gráfico | Fora de escopo intencional | Vision é ferramenta de medição, não um TradingView. | — |

### 3.5 Marketplace, copy trading, organizações e on-chain

| Área | Estado | Lacuna concreta | Prioridade |
|---|---|---|---|
| Marketplace e presets | Parcial | Completar pagamento/licenciamento/moderação; exigir métricas calculadas pelo motor, não declaradas pelo criador. | P2 |
| Copy trading | Parcial | Confirmar o comportamento por venue: a documentação de roadmap diz “cópia de configuração”, enquanto a UI descreve espelhamento ao vivo em OKX e simulação em Bitget. Fazer teste e corrigir a comunicação. | P1 |
| Organização, fundos e white-label | Superfície existe; go-live bloqueado | Exige jurídico, consentimento verificável, RBAC/SSO testado, trilha de auditoria e modelo de suporte/SLA. | P2 |
| Swaps EVM/Solana | Parcial | Alguns endpoints de quote/execução são scaffolded ou sintéticos. Não comercializar como execução real até integrar cotação, broadcast e confirmação reais. | P1 |
| Cofres Solana/AUDD | Bloqueado para divulgação ampla | Exige auditoria externa de smart contract, threat model, operação de incidentes e jurídico. | P0 |
| Starknet e Stellar | Planejado | Não iniciar sem demanda de cliente ou grant que cubra custo e auditoria. | P3 |

### 3.6 Plataforma, operações e qualidade

| Área | Estado | Lacuna concreta | Prioridade |
|---|---|---|---|
| CI | Ausente | Criar pipeline para format, lint, testes, build de imagens, scan de dependências e publicação controlada. | P0 |
| Build/deploy | Funciona localmente segundo docs | Criar promoção dev → staging → produção, rollback documentado e aprovações para mudanças de dinheiro real. | P0 |
| Observabilidade | Componentes implementados | Configurar Sentry, alert webhook, dashboards e alertas com valores reais; testar alerta e runbook. | P0 |
| Backups e restauração | Requisito definido | Executar e registrar teste de restauração de Postgres, Cassandra e Valkey; validar RPO/RTO. | P0 |
| Migração Cassandra | Documento antigo indica incompleta | Decidir, após auditoria, se é uma migração ainda necessária. Não iniciar migração ampla sem teste de carga e plano de reversão. | P2 |
| Segurança de dependências | Necessita revisão contínua | Rodar auditoria de dependências no CI, triagem de vulnerabilidades e política de atualização. | P1 |
| Documentação | Ampla, mas inconsistente | Consolidar catálogo de capacidades, corretores suportados, planos e status; revisar a cada release. | P1 |

## 4. Roadmap por fases e portões

As fases são guiadas por critérios de saída. Data sem critério não é lançamento.

### Fase 0 — Auditoria de verdade operacional

**Objetivo:** transformar documentação contraditória em uma lista única de fatos verificáveis.

**Entregáveis:**

1. Catálogo de funcionalidades com: rota/tela, responsável, ambiente, estado, teste automatizado/manual e evidência.
2. Matriz de corretoras por capacidade: criar bot, dados, spot, futuros, alavancagem, WebSocket, fechamento, simulação e live.
3. Matriz de planos: preço, moeda, bots, pesquisa, corretoras, API, volume, plano de downgrade e origem do dado.
4. Inventário de feature flags e switches de segurança, incluindo cobrança, execução ao vivo, arbitragem, performance fee e on-chain.
5. Execução dos smoke tests de cadastro, login, conexão de credencial, bot paper, backtest, cobrança de teste e cancelamento.
6. Decisão registrada sobre a migração Cassandra: necessária agora, posterior, ou encerrada.

**Critério de saída:** não restar nenhum item “pronto” sem evidência, nem funcionalidade anunciada cujo caminho principal esteja ausente, mockado ou desativado.

### Fase 1 — Go-live seguro para plano gratuito e paper trading

**Objetivo:** colocar o produto nas mãos de usuários sem expor dinheiro real ou criar obrigações de cobrança prematuras.

**Escopo:**

- Corrigir as rotas/telas quebradas encontradas na Fase 0.
- Ligar observabilidade, backup e alertas; fazer um exercício de restauração.
- Configurar produção com TLS de banco, secret manager, chave mestra e política estrita de API keys.
- Implantar ferramentas de mercado com seu coletor e sinalização correta de cobertura.
- Publicar termos provisórios e aviso de risco apenas após revisão jurídica mínima para coleta de dados e paper trading.
- Lançar conta gratuita, backtest, walk-forward, scanner/dados com atraso e bots em simulação.
- Medir funil: cadastro, primeiro backtest, primeiro bot paper, retorno em 7 dias e suporte.

**Fora do escopo desta fase:** cobrança, execução real, copy trading ao vivo, marketplace pago, taxa de performance, fundos e cofres on-chain públicos.

**Critério de saída:**

- 30 dias de operação estável em paper;
- monitoramento e restauração testados;
- nenhuma falha P0 de credencial, autorização ou criação de bot;
- baseline de ativação e feedback de usuários reais documentado.

### Fase 2 — Piloto de cobrança e execução real controlada

**Objetivo:** validar disposição a pagar e execução real com exposição limitada.

**Escopo técnico obrigatório:**

1. Reativar preços e checkout somente após unificar planos/limites.
2. Homologar Stripe e cripto: compra, webhook repetido, cancelamento, reembolso, disputa, falha de renovação e expiração.
3. Implementar fallback de vínculo de assinante Stripe.
4. Resolver lease distribuído de DCA, ordens limite e copy workers ou fixar arquitetura em uma única réplica para eles.
5. Concluir testes de reconciliação, posições parciais e reinício durante ordem.
6. Corrigir fechamento de arbitragem; manter o módulo bloqueado até passar em paper e em piloto restrito.
7. Concluir parecer jurídico: termos, privacidade/LGPD, aviso de risco, política de marketing, modelo de cobrança e jurisdição-alvo.
8. Adicionar suporte operacional: fila de incidentes, SLA interno, playbook de cancelamento, reembolso e revogação de chaves.

**Escopo comercial:**

- Cobrança manual/convite para um grupo pequeno de usuários qualificados;
- Apenas estratégias e corretoras com matriz de capacidade aprovada;
- Limites de notional conservadores, kill switch global e revisão diária de ordens/reconciliação;
- Comunicação explícita de que histórico não prevê retorno.

**Critério de saída:**

- 20 clientes pagantes piloto sem incidente financeiro material;
- 30 dias de reconciliação diária sem posição órfã;
- checkout e downgrade conciliados com o provedor de pagamento;
- parecer jurídico aprovado para o escopo efetivamente vendido.

### Fase 3 — Lançamento comercial Brasil

**Objetivo:** alcançar os primeiros 100 clientes pagantes com produto focado e suporte sustentável.

**Produto liberado:**

- Terminal de Bots com validação, paper e live nos fluxos aprovados;
- Dados de mercado, scanner e ferramentas gratuitas como aquisição;
- Bots Telegram/Discord como canal complementar, após teste de permissões;
- Stripe/cripto e, se homologado, Pix por parceiro local;
- Estratégias e telas com vereditos honestos e comparação com buy-and-hold.

**Trabalho de negócio:**

- Vídeo principal e calendário de conteúdo;
- Instrumentação de funil e cohort de churn;
- Base de conhecimento, suporte e página pública de status;
- Métricas semanais de ativação, conversão, MRR, churn, tickets e incidentes;
- Revisão mensal de preço a partir de conversão e custo de pesquisa.

**Não liberar automaticamente:** marketplace pago, performance fee, fund manager, cofre Solana e arbitragem live ampla. Cada um continua sujeito ao seu próprio portão.

**Critério de saída:** 100 pagantes, churn mensal sob o teto definido pela empresa, operação de suporte sustentável e nenhum risco P0 aberto.

### Fase 4 — Produtos adjacentes com evidência

**Objetivo:** ativar os módulos que dependem de usuários, operação madura ou controle jurídico adicional.

**Ordem recomendada:**

1. **Recarga de créditos** — só depois de ledger, checkout e reconciliação robustos.
2. **Marketplace pago** — licença, repasse, moderação, disputa, impostos e estratégias verificadas pelo motor.
3. **Copy trading ao vivo** — por venue testada, com latência/comportamento divulgados e controles de risco do seguidor.
4. **Vision em lojas** — após privacidade, crash reporting e suporte.
5. **White-label/API comercial** — depois de estabilidade, versão de API e SLA.
6. **Organizações e fundos** — apenas após parecer jurídico, auditoria, consentimento e governança comprovados.
7. **Cofres Solana e outras chains** — só com auditoria de contrato, demanda e operação de incidentes.

**Critério de saída:** cada módulo tem dono de produto, requisito legal, runbook, testes, observabilidade e métrica de adoção antes de ser ofertado.

### Fase 5 — Escala LatAm e Enterprise

**Objetivo:** escalar apenas aquilo que provou retenção no Brasil.

**Pré-requisitos:**

- Produto e suporte em espanhol;
- pagamentos locais e política tributária por país;
- auditoria externa de segurança publicada;
- CI/CD e infraestrutura escalável comprovados sob carga;
- SSO, RBAC, auditoria e SLA prontos para contrato empresarial;
- capacidade de suporte, incidentes e compliance proporcional ao mercado.

## 5. Backlog priorizado

### P0 — bloqueia dinheiro real, cobrança ou dados sensíveis

- [ ] Executar a auditoria de verdade operacional e publicar a matriz de capacidades.
- [ ] Unificar preço, tier e limites em uma fonte versionada.
- [ ] Reativar pricing/checkout apenas depois de testes completos de ciclo de cobrança.
- [ ] Implementar/validar lease de workers que podem gerar ordem duplicada.
- [ ] Corrigir e testar fechamento de posições de arbitragem.
- [ ] Encerrar ou testar os bugs que bloqueiam Drawdown Shield em live.
- [ ] Validar em produção restrita reconciliação de ordem, reinício e posições parciais.
- [ ] Configurar `DATABASE_SSLMODE=verify-full`, secret manager, chaves mestras e modo estrito de API key.
- [ ] Concluir termos, risco, privacidade/LGPD, jurisdição e parecer sobre cobrança/executar por API.
- [ ] Criar CI obrigatório e executar teste de restauração de backup.
- [ ] Manter Funding Fade, cash-and-carry, arbitragem, performance fee, fundos e cofres em paper/desligados até seus portões específicos.

### P1 — necessário para produto público confiável e crescimento inicial

- [ ] Implantar `live_collector`, cache e cobertura correta para analytics de mercado.
- [ ] Substituir endpoints de quote/swap sintéticos por integrações reais ou removê-los da oferta.
- [ ] Implementar fallback de Stripe para assinatura sem metadado de e-mail.
- [ ] Resolver compra e ledger de créditos antes de anunciar recargas.
- [ ] Publicar matriz de suporte por corretora e esconder capacidades indisponíveis.
- [ ] Auditar dependências continuamente e corrigir vulnerabilidades relevantes.
- [ ] Criar painéis de negócio e operação: ativação, conversão, MRR, churn, falha de ordem e backlog de reconciliação.
- [ ] Definir processo de suporte, status page e incident response.
- [ ] Reconciliar todas as referências de marca, preço e funcionalidade em documentação e interface.

### P2 — liberar apenas após validação comercial

- [ ] Marketplace pago e repasse ao criador.
- [ ] Copy trading ao vivo por venue e com controles do seguidor.
- [ ] Vision em lojas Android.
- [ ] White-label, organizações e API comercial com SLA.
- [ ] Migração Cassandra, caso a auditoria prove que é necessária para a carga real.
- [ ] Cobertura maior de GraphQL, caso haja demanda de integradores.
- [ ] Verificação de retirada por mais exchanges e rotação de DEK automatizada.

### P3 — adiar até existir demanda comprovada

- [ ] Starknet e Stellar.
- [ ] Endereço de baleias e indexador próprio.
- [ ] Ferramentas de desenho de gráfico.
- [ ] Chat preditivo de IA sobre mercado.
- [ ] Market making comercial.

## 6. Critérios mínimos de go/no-go

### Go para plano gratuito e paper

- Cadastro, login, recuperação de senha, 2FA e exclusão/exportação de dados testados.
- API keys cifradas e sem retorno de segredo ao cliente.
- Todos os recursos de trading configurados em simulação, sem possibilidade de bypass para live.
- Observabilidade, backup e restauração testados.
- Avisos de risco e política de privacidade publicados para o escopo do lançamento.

### Go para cobrança

- Um catálogo único de planos governa frontend, backend, checkout e limites.
- Compra, cancelamento, reembolso, disputa e expiração passam em homologação.
- Reconciliação financeira diária e proprietário operacional definidos.
- Termos, privacidade, risco e regime tributário aprovados para o mercado-alvo.
- Nenhuma promessa de retorno em pricing, marketplace, e-mails ou publicidade.

### Go para dinheiro real

- Cada corretora/estratégia liberada passou em matriz de testes de criação, execução, partial fill, cancelamento, reinício, reconciliação e encerramento.
- Sem duplicação de ordem sob failover ou múltiplas réplicas.
- Kill switch global, limites por usuário/bot/símbolo e alertas de incidente testados.
- Chaves verificadas como trade-only ou rejeitadas no modo estrito.
- Janela de piloto em paper e depois em live limitado concluída sem incidente material.

## 7. Métricas de acompanhamento

| Área | Métrica semanal | Por que medir |
|---|---|---|
| Ativação | % que conclui primeiro backtest e cria bot paper em 7 dias | Mostra se o valor do produto é compreendido. |
| Conversão | % de usuários ativos que se tornam pagantes | Valida preço e proposta de valor. |
| Retenção | churn de logo e receita por coorte | Evita escalar aquisição de um produto que não retém. |
| Segurança | chaves rejeitadas por escopo, sessões revogadas, eventos de acesso | Mede exposição e qualidade dos controles. |
| Execução | ordens tentadas, preenchidas, desconhecidas, reconciliadas e duplicadas | É a métrica mais importante para dinheiro real. |
| Pesquisa | fila, tempo de backtest, custo por execução e taxa de conclusão | Evita que pesquisa degrade trading. |
| Suporte | tickets, tempo de primeira resposta, causas recorrentes | Revela onde o produto não é autoexplicativo. |
| Receita | MRR, reembolso, disputa, custo de pagamento e inadimplência | Mostra saúde comercial real. |

## 8. Cadência de gestão

- **Diária no piloto live:** reconciliação de ordens, posições abertas, erros de corretora e cobrança.
- **Semanal:** revisão de P0/P1, métricas de funil, falhas de produto e incidentes.
- **Mensal:** decisão de liberar/segurar módulos, revisão de preço e auditoria de marketing contra o posicionamento honesto.
- **A cada release:** atualizar a matriz de capacidade, executar regressão financeira e registrar rollback.

## 9. Fontes usadas neste diagnóstico

- `PRODUCT.md`
- `docs/ROADMAP.md`
- `docs/COMMERCIAL_READINESS.md`
- `docs/REQUIREMENTS.md`
- `docs/AI_AGENT_API_IMPLEMENTATION_GUIDE.md`
- `docs/COMPETITIVE_PARITY.md`
- `AgonTrade_Bot/MIGRATION_STATUS.md`
- `AgonTrade_Bot/src/models/trading_bot.rs`
- `AgonTrade_Bot/src/api/product_api.rs`
- `AgonTrade_Frontend/frontend/src/pages/pricing.rs`

## 10. Decisão recomendada para hoje

Congelar novas funcionalidades de trading, novas chains e melhorias cosméticas. Abrir uma sprint de auditoria operacional e P0, com uma lista única de fatos testados. O primeiro lançamento deve ser gratuito e paper-first; cobrança e dinheiro real entram somente depois dos portões de segurança, jurídico e reconciliação.
