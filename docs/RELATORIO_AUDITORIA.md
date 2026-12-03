# Relatório de auditoria — Markaplast

Auditoria completa do sistema Markaplast, desenvolvido no TCC: português e acentuação, codificação, estrutura, funcionamento e padronização. Todas as correções foram feitas diretamente nos arquivos originais, preservando a estrutura, as tecnologias, as regras de negócio e a identidade visual.

O projeto entregue para auditoria também continha um segundo sistema, de planejamento da produção de outra empresa do grupo. A pedido do autor, para manter o foco do TCC na Markaplast, esse sistema foi removido do projeto ao final da auditoria (seção 8).

## 1. Resumo

| Item | Resultado |
|---|---|
| Arquivos da Markaplast analisados | 92 (91 de texto e o `package-lock.json`, que só teve a codificação verificada) |
| Arquivos com problemas de acentuação ou texto | 18 |
| Textos corrigidos | cerca de 80 |
| Problemas de codificação UTF-8 | nenhum (detalhes na seção 4) |
| Problemas funcionais encontrados | 10 corrigidos, 12 documentados como pendentes |
| Arquivos alterados | 33, mais 4 novos (2 de teste, 1 utilitário de mensagens de erro e este relatório) |
| Testes automatizados | backend 42 → 56 (todos passando); frontend 15 → 18 (todos passando) |
| Build de produção | compilando sem erros |

A causa do apontamento da professora não era codificação: os arquivos já estavam em UTF-8 válido. O problema eram palavras **digitadas sem acento**, concentradas nas mensagens que a API devolve para a tela, em alguns rótulos de formulário do PCP e do cadastro de pedidos e em textos gravados no banco (histórico e movimentos de estoque).

## 2. Como a auditoria foi feita

1. Leitura de todo o código do backend e do frontend.
2. Varredura automática de acentuação em **apenas textos** (strings, textos de tela, atributos como `placeholder`/`label`, comentários e documentação), usando os analisadores reais de Python (`tokenize`) e de JavaScript/JSX (`@babel/parser`). Assim, nomes de variáveis, campos de banco e rotas (`numero`, `observacoes`, `/api/integracoes`) não foram confundidos com erros.
3. Duas listas cruzadas: um dicionário de cerca de 450 formas sem acento conhecidas (ex.: `nao`, `producao`, `invalido`) e um corretor ortográfico de português com 416 mil palavras, que aponta palavras que só existem com acento.
4. Revisão manual dos cerca de 530 textos visíveis do frontend, para gramática, concordância e tom.
5. Testes de ponta a ponta no navegador (Playwright), antes e depois das correções: login, todos os módulos, o fluxo completo do pedido (cliente → pedido → PCP → Logística → Faturamento → Financeiro → Fiscal), cada perfil de acesso, e telas em largura de celular (390 px).
6. Execução dos testes automatizados e do build de produção ao final, e de novo depois de cada ajuste pedido pelo autor.
7. Validação das migrações automáticas num PostgreSQL 16 real: um banco criado e preenchido pela versão original do sistema foi aberto pela versão corrigida, e os dados antigos foram convertidos corretamente, sem erros e sem alteração numa segunda inicialização.

## 3. Correções de português e acentuação

### 3.1 Arquivos que tinham problemas

**Backend (mensagens exibidas na tela e textos gravados no banco)**
`api/cargas.py`, `api/clientes.py`, `api/dashboard.py`, `api/fiscal.py`, `api/metas.py`, `api/pedidos.py`, `api/precos.py`, `api/produtos.py`, `services/cep.py`, `services/estoque.py`, `services/fiscal.py`, `services/regras.py`, `services/metas.py`

**Frontend**
`src/App.jsx`, `src/components/ValueModules.jsx`, `src/lib/domain.js`

**Documentação**
`README.md`, `docs/DEPLOY_RENDER_CLOUDFLARE.md`

### 3.2 Principais textos corrigidos

**Telas**

| Onde | Antes | Depois |
|---|---|---|
| Comercial › Novo pedido | Endereco | Endereço |
| Comercial › Novo pedido | Numero | Número |
| Comercial › Novo pedido | Separação entrega | Tipo de entrega |
| Cartão do pedido | Endereco nao informado | Endereço não informado |
| PCP › Detalhes | Previsao de ficar pronto | Previsão de ficar pronto |
| PCP › Detalhes | Observacao PCP | Observação PCP |
| PCP › Detalhes (exemplo) | Ex: 29/05 pela manha | Ex.: 29/05 pela manhã |
| PCP › Detalhes (exemplo) | Ex: 30/05 ate 16h | Ex.: 30/05 até 16h |
| PCP › Detalhes (exemplo) | Detalhes de producao, atraso, materia-prima… | Detalhes de produção, atraso, matéria-prima… |
| Clientes | Cancelar edicao | Cancelar edição |
| Estoque › Movimentar | Saida | Saída |
| Fiscal | Ambiente homologacao | Ambiente Homologação |
| Filtros | Todos status / Todos vendedores / Todos pagamentos | Todos os status / Todos os vendedores / Todos os pagamentos |
| Usuários (aviso) | Não achei Fulano na lista de vendedores… | Fulano não está na lista de vendedores… |

**Mensagens da API (aparecem no aviso vermelho da tela)**

| Antes | Depois |
|---|---|
| Cliente/Produto/Pedido nao encontrado | … não encontrado |
| Nota fiscal nao encontrada / Meta nao encontrada / Preco nao encontrado | … não encontrada / Preço não encontrado |
| Destino de carga invalido / Escopo invalido / Periodo invalido / Status financeiro invalido | … inválido / Período inválido |
| Pedidos com etapa invalida para esta carga | … inválida … |
| Pedido em etapa invalida para emissao | Pedido em etapa inválida para emissão |
| Transicao de status invalida: A -> B | Transição de status inválida: de "A" para "B" |
| Itens do pedido nao podem ser alterados nesta etapa | Os itens do pedido não podem ser alterados nesta etapa |
| Vendedor obrigatorio para meta por vendedor | Informe o vendedor para cadastrar uma meta por vendedor |
| CEP deve conter 8 digitos / CEP nao encontrado | O CEP deve conter 8 dígitos / CEP não encontrado |
| …para usar homologacao | …para usar a homologação |
| Token Focus NFe nao configurado | Token da Focus NFe não configurado |

**Alertas do painel (`/api/dashboard`)**: "Estoque critico" → "Estoque crítico"; "Disponivel … minimo" → "Disponível: … mínimo:"; "esta aguardando faturamento ha" → "está aguardando faturamento há"; "parado na producao" → "parado na produção"; "Nao informado" → "Não informado".

**Textos gravados no banco**

| Tabela | Antes | Depois |
|---|---|---|
| Histórico do pedido (tipo) | Criacao / Edicao | Criação / Edição |
| Histórico do pedido | Pre-NF-e preparada para provedor fiscal. | Pré-NF-e preparada para o provedor fiscal. |
| Histórico do pedido | …no modulo fiscal. / Nota excluida | …no módulo fiscal. / Nota excluída |
| Histórico do pedido | Pedido vinculado a carga | Pedido vinculado à carga |
| Movimentos de estoque | Reserva automatica / Liberacao de reserva | Reserva automática / Liberação de reserva |
| Movimentos de estoque | Devolucao ao estoque por exclusao / Estorno… por exclusao | Devolução ao estoque por exclusão / Estorno… por exclusão |
| Notas fiscais (status) | Enviada para homologacao | Enviada para homologação |

Os registros novos já são gravados com acento. Para os registros **já existentes** no banco, foi criada uma correção automática e idempotente em `backend/app/db/migrations.py` (`_corrigir_textos_legados`), executada no início da API como as demais migrações do projeto: ela só troca esses textos e pode rodar várias vezes sem efeito colateral.

### 3.3 O que ficou sem acento de propósito

Alguns valores são **códigos internos** usados pelas regras de negócio e gravados no banco. Trocá-los exigiria alterar regras e migrar dados, o que as regras da auditoria pedem para evitar. Eles continuam iguais, mas **na tela sempre aparecem com o texto correto**:

| Código interno | Onde | Exibido como |
|---|---|---|
| `nao` / `sim` | alça do produto | Sem alça / Com alça |
| `Saida`, `Liberacao` | tipo do movimento de estoque | Saída (o tipo "Liberação" não aparece na tela) |
| `homologacao` | ambiente da nota fiscal (padrão da Focus NFe) | Homologação |
| `diaria`, `mensal`, `trimestral` | período das metas | Diária, Mensal, Trimestral |

Também ficaram sem alteração nomes de rotas da API (`/api/integracoes`, `/enviar-homologacao`) e nomes de usuário (`inteligencia`), porque são identificadores técnicos, não texto em português.

## 4. Codificação (UTF-8)

- Todos os arquivos do projeto são **UTF-8 válido**, sem BOM e com quebra de linha LF.
- Nenhuma ocorrência de caracteres corrompidos (`Ã£`, `Ã§`, `Ã©`, `â€`, `�`) foi encontrada.
- O `index.html` declara `<meta charset="UTF-8">` e `lang="pt-BR"`.
- O backend lê o `.env` em UTF-8 e a API devolve JSON em UTF-8; os acentos chegam corretos à tela (conferido no navegador).
- Todos os arquivos alterados ou criados nesta auditoria foram verificados de novo ao final: UTF-8, sem BOM.

## 5. Estrutura do projeto

### 5.1 Tecnologias

| Parte | Tecnologias |
|---|---|
| Frontend (`frontend/`) | React 19, Vite 6, Tailwind CSS 3, ícones lucide-react, testes com Vitest |
| Backend (`backend/`) | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic Settings, Uvicorn, httpx, testes com pytest |
| Banco de dados | PostgreSQL 16 (Docker e produção); SQLite no desenvolvimento sem Docker |
| Integrações | ViaCEP e BrasilAPI (CEP), Focus NFe (NF-e em homologação, desligada por padrão) |
| Implantação | Docker Compose (local), Render Blueprint (`render.yaml`), guia de domínio com Cloudflare |

### 5.2 Organização das pastas

```
markaplast/
├── backend/
│   ├── app/
│   │   ├── main.py          → cria a API, registra as rotas e roda migrações e dados iniciais
│   │   ├── core/config.py   → configurações lidas do ambiente (.env)
│   │   ├── db/              → conexão (session.py) e migrações automáticas (migrations.py)
│   │   ├── models/          → tabelas do banco (SQLAlchemy)
│   │   ├── schemas/         → formatos de entrada e saída da API (Pydantic)
│   │   ├── api/             → rotas HTTP por área
│   │   └── services/        → regras de negócio (estoque, fiscal, CEP, autenticação, escopo do vendedor…)
│   └── tests/               → 56 testes automatizados
├── frontend/                → aplicação web (src/App.jsx concentra os módulos; components/ e lib/)
├── docs/                    → guia de implantação, roadmap e este relatório
├── docker-compose.yml       → sobe banco, API e frontend
└── render.yaml              → implantação no Render
```

### 5.3 Rotas da API (prefixo `/api`)

| Grupo | Rotas principais | Perfis |
|---|---|---|
| `auth` | login, me, logout, usuários (listar, criar, alterar, redefinir senha) | todos / Administrador |
| `pedidos` | listar, resumo, criar, consultar, alterar, mudar status, financeiro, excluir nota, cancelar | conforme a área |
| `cargas` | listar, criar, excluir | Logística |
| `clientes` | listar, criar, alterar, excluir | Comercial, Clientes, Vendedor (consulta) |
| `produtos` | listar, criar, alterar, movimentar estoque, histórico de movimentos | Estoque (listar também Comercial e Clientes) |
| `precos` | tabela de preço por cliente | Comercial, Clientes |
| `metas` | listar, salvar, excluir | Inteligência, Vendedor (consulta) |
| `dashboard` | resumo, alertas, vendas por vendedor e produto, estoque crítico | Inteligência, Vendedor |
| `fiscal` | pré-NF-e, marcar emitida, excluir, enviar para homologação | Fiscal |
| `historico` | histórico recente e por pedido | Inteligência |
| `integracoes` | consulta de CEP | Comercial, Clientes |

Além disso: `GET /health` (verificação da API e do banco) e a documentação automática em `/docs`.

### 5.4 Telas

Aplicação de página única, sem roteador: o módulo exibido depende do perfil. O Administrador alterna entre Inteligência, Comercial, Clientes, Estoque, PCP, Logística, Faturamento, Financeiro, Fiscal e Usuários; o perfil PCP + Logística alterna entre as duas áreas; o Vendedor consulta Inteligência, Comercial e Clientes, só com os próprios dados; os demais perfis veem apenas a própria área.

### 5.5 Autenticação e controle de acesso

- Senhas guardadas com PBKDF2-SHA256 (210 mil iterações e sal aleatório).
- Token próprio assinado com HMAC-SHA256, com expiração (12 horas por padrão, configurável em `AUTH_TOKEN_MINUTES`).
- Cada rota declara os perfis permitidos (`require_profiles`). O Administrador acessa tudo. O Vendedor tem um escopo extra: só vê os clientes de que é responsável e os pedidos desses clientes.
- No navegador, o token fica no `localStorage`; uma resposta 401 encerra a sessão e volta ao login.

### 5.6 Modelos de dados

Usuario, Cliente, Produto, MovimentoEstoque, Pedido, PedidoItem, PedidoHistorico, Carga (ligada a pedidos em N:N), NotaFiscalDraft (pré-NF-e), PrecoCliente e Meta.

### 5.7 Como as partes se comunicam

1. O navegador carrega o frontend (arquivos estáticos gerados pelo Vite).
2. O frontend chama a API por `fetch`, em JSON, enviando o token no cabeçalho `Authorization: Bearer`. O endereço da API vem de `VITE_API_URL`.
3. A API (FastAPI) confere o token e o perfil, aplica as regras de `services/` e lê/grava no PostgreSQL pelo SQLAlchemy. O CORS libera apenas os endereços configurados em `CORS_ORIGINS`.
4. Quando necessário, a API consulta serviços externos: ViaCEP/BrasilAPI para endereço e Focus NFe para nota fiscal. O frontend nunca chama esses serviços diretamente.
5. Ao iniciar, a API cria as tabelas, aplica as migrações automáticas e cadastra os produtos e acessos iniciais.

**Fluxo do pedido**: Novo pedido → A produzir → Em produção → Prontos → Pronto para retirada (FOB) ou Pronto para o envio (carga CIF) → Nota emitida (número da NF obrigatório; baixa do estoque reservado) → Pago no financeiro. O pedido pode ser cancelado em qualquer etapa, com o histórico preservado e o estoque ajustado.

## 6. Auditoria funcional

### 6.1 Problemas encontrados e corrigidos

Todos foram reproduzidos no navegador antes da correção e conferidos de novo depois.

| # | Problema | Efeito para o usuário | Correção |
|---|---|---|---|
| 1 | Erros de validação da API apareciam como **"[object Object]"** | Ao criar um usuário com espaço ou acento no login, o aviso era ilegível | Novo tratamento de erros (`frontend/src/lib/erros.js`): "Dados inválidos. Verifique: usuário." |
| 2 | Falha de rede mostrava o texto em inglês do navegador ("Failed to fetch") | Mensagem incompreensível | "Não foi possível conectar ao servidor. Verifique sua conexão e tente novamente." |
| 3 | **Busca de CEP** com o ViaCEP/BrasilAPI fora do ar ou lento gerava erro 500 | O botão não fazia nada, sem aviso; erro no console | A API tenta os dois serviços e responde 503 com a mensagem "Serviço de consulta de CEP indisponível no momento. Preencha o endereço manualmente."; a tela mostra o aviso |
| 4 | **SKU com nome repetido** gerava erro 500 no banco | Nada acontecia na tela; erro no console | A API responde 409 "Já existe um produto cadastrado com este nome" e a tela avisa (vale também ao renomear) |
| 5 | Clientes, Estoque, Metas e Tabela de preços não tratavam erros da API | Falhas passavam em silêncio, sem aviso | Todas essas ações agora mostram o motivo da falha |
| 6 | **Quadro do PCP**: o cartão do pedido era recriado a cada atualização da tela | Ao digitar na busca do PCP, o editor de detalhes aberto fechava e **o que foi digitado era perdido**; no início do arraste o cartão saía da página, o que pode interromper o arrastar em outros navegadores | Cartão movido para fora do componente do quadro (`PedidoPcpCard`), recebendo os dados por propriedades; o editor passa a recarregar os dados salvos ao abrir |
| 7 | Mesmo problema no cartão da Logística | A edição de quantidades aberta fechava ao selecionar um pedido para a carga | Mesma correção (`PedidoLogisticaCard`) |
| 8 | **Estoque**: os cartões marcavam como crítico todo produto com saldo menor ou igual ao mínimo, mesmo sem mínimo definido | Os 18 produtos iniciais apareciam destacados como críticos enquanto o contador "Críticos" mostrava 0 | Destaque usa o mesmo critério do contador e do painel: só há crítico quando existe estoque mínimo |
| 9 | **Permissão**: qualquer usuário logado podia cancelar qualquer pedido chamando a API diretamente, inclusive o Vendedor (perfil só de consulta), Estoque e Clientes | Falha de segurança | Cancelamento restrito aos perfis que têm o botão na tela: Comercial, PCP, Logística, Faturamento, Financeiro e Fiscal (e Administrador) |
| 10 | README desatualizado: dizia que o sistema cria o usuário `logistica`, que foi substituído pelo `pcp` | Instrução errada para quem for rodar o sistema | Texto corrigido |

### 6.2 Verificado e funcionando

- Login com senha errada (mensagem correta), login e saída.
- Todos os 10 módulos abrem sem erro de página para o Administrador.
- Cada perfil (Inteligência, Comercial, Clientes, Estoque, PCP + Logística, Faturamento, Financeiro, Fiscal e Vendedor) entra e carrega suas telas sem nenhuma resposta de erro da API.
- Fluxo completo: cadastro de cliente, dois pedidos (CIF e FOB), arrastar no PCP para Em produção e Prontos, detalhes do PCP, montagem de carga, pronto para retirada, emissão da nota com número, pagamento no financeiro, pré-NF-e no fiscal e meta na Inteligência.
- Celular (390 px): nenhuma tela tem rolagem horizontal da página. O quadro do PCP rola lateralmente dentro do próprio contêiner, como foi projetado.
- Console do navegador: nenhum erro de JavaScript; as únicas mensagens são as respostas de erro provocadas de propósito pelos testes.

### 6.3 Testes automatizados adicionados

- `backend/tests/test_auditoria.py` (14 testes): SKU duplicado (409), perfis que não podem cancelar pedido (403), perfis que continuam podendo (204), CEP indisponível (503 em português), CEP com dígitos inválidos, a correção idempotente dos textos antigos no banco, a conversão dos pedidos com nota fiscal de outra empresa para "NF Markaplast" (seção 8), o nome do sistema na API e na pré-NF-e e a atualização da origem das pré-NF-e antigas (seção 9).
- `frontend/src/lib/erros.test.js` (3 testes): conversão dos erros de validação em texto legível e garantia de que "[object Object]" não aparece mais.

## 7. Pendências (documentadas, não alteradas)

Estes pontos não foram corrigidos porque exigiriam criar funcionalidades, mudar regras de negócio ou alterar dados, o que as regras da auditoria pedem para não fazer sem necessidade.

1. **Painel e histórico sem tela.** A API calcula alertas, vendas por vendedor e por produto e estoque crítico (`/api/dashboard`) e guarda o histórico de cada pedido (`/api/historico`), mas a tela de Inteligência usa só dois números do resumo e não há tela de histórico. O README antigo citava os dois recursos como entregues; o README atual os lista em "Limitações e próximos passos". Se a banca pedir para vê-los, hoje só aparecem pela documentação da API (`/docs`).
2. **Lista de vendedores fixa no código** (`frontend/src/lib/constants.js`). Contém "Fabio" sem acento. Como esse nome já fica gravado nos pedidos, metas e clientes, trocar para "Fábio" separaria os dados antigos dos novos. Se o vendedor se chama Fábio, é preciso trocar na lista e atualizar os registros existentes juntos.
3. **Movimento de estoque sem validação de tipo no backend**: a API aceita qualquer texto como tipo, e uma "Saída" maior que o saldo deixa o estoque negativo.
4. **Estoque ligado ao pedido pelo nome do produto**, não pelo código. Renomear um produto que tem pedidos em aberto faz a reserva deixar de ser encontrada.
5. **Excluir meta não pede confirmação**, enquanto excluir cliente, carga, pedido e nota pedem.
6. O cartão **"Críticos"** do Estoque usa a cor verde. Não foi alterado para não mudar a identidade visual, mas a cor âmbar seria mais coerente.
7. **Sair não invalida o token no servidor**: a rota de logout não faz nada e o token continua válido até expirar. O token fica no `localStorage`.
8. As **migrações de banco** são feitas no início da API, sem Alembic (o próprio README já aponta isso como próxima etapa).
9. A API exige `AUTH_INITIAL_PASSWORD` para criar os acessos iniciais; sem o `.env` configurado, ela não sobe.
10. A documentação automática da API (`/docs`) e as mensagens internas de validação continuam em inglês (padrão do FastAPI). Na tela, elas agora aparecem em português.
11. Avisos de depreciação nos testes: `@app.on_event` (o FastAPI recomenda `lifespan`) e o cliente de testes do Starlette.
12. `render.yaml` traz domínios de exemplo em `CORS_ORIGINS` e `VITE_API_URL`; precisam ser trocados antes da implantação.

## 8. Foco exclusivo na Markaplast

O projeto também hospedava um segundo sistema, de planejamento da produção de outra empresa do grupo, com banco lógico, login, rotas e frontend próprios. Por ser isolado, foi possível retirá-lo sem alterar nada no funcionamento da Markaplast. Junto com ele, saíram a opção de faturamento em nome dessa empresa e o IPI ligado a ela (detalhes ao final desta seção). O nome dessa empresa não aparece mais em nenhum arquivo do projeto.

**Removido (39 arquivos)**
- a pasta do frontend do segundo sistema (aplicação web, página de apresentação e modo demonstração);
- o módulo dele no backend (rotas, modelos, banco próprio, indicadores e login);
- os 6 arquivos de teste dele (43 testes);
- o documento de apresentação dele, que ficava em `docs/`.

**Ajustado para não referenciar mais o segundo sistema**
- `backend/app/main.py`: sem a inicialização do banco e sem as rotas dele;
- `backend/app/core/config.py` e `backend/.env.example`: sem as variáveis de configuração dele e sem a porta 5174 no CORS;
- `docker-compose.yml`: sem o serviço web dele;
- `render.yaml`: sem o serviço web, sem as variáveis e sem o domínio dele no CORS;
- `.gitignore` e `README.md`.

**Faturamento em nome da outra empresa e IPI**: o cadastro de pedidos tinha uma terceira opção de faturamento, uma nota fiscal em nome da outra empresa do grupo, a única com IPI (9,75% sobre o valor da embalagem). A pedido do autor, essa opção e o cálculo de IPI foram retirados do sistema:
- o campo Faturamento passa a oferecer apenas **NF Markaplast** e **ROM Gpack**;
- o valor de pedidos, notas, cargas, metas e indicadores passa a ser sempre a soma de embalagem e tampa, sem IPI;
- os pedidos já gravados com essa opção são convertidos automaticamente para "NF Markaplast" quando a API inicia (`_migrar_faturamento_legado`, em `backend/app/db/migrations.py`). A conversão troca qualquer nota fiscal gravada como "NF ..." diferente de "NF Markaplast", sem precisar citar o nome antigo no código; "ROM Gpack" e o campo vazio não são tocados. Ela é idempotente. Como esses pedidos deixaram de ter IPI, o valor total deles fica menor (sem os 9,75% da embalagem);
- arquivos ajustados: `frontend/src/lib/constants.js`, `frontend/src/lib/domain.js`, `frontend/src/App.jsx`, `frontend/src/components/ValueModules.jsx`, `frontend/src/components/FluxoPedidos.jsx` e o teste `frontend/src/lib/domain.test.js`, que agora confere o valor sem IPI.

**Observação para quem já publicou o sistema**: se o projeto já tiver sido implantado no Render, o serviço web e o banco do segundo sistema podem continuar existindo lá; devem ser removidos pelo painel do Render, se não forem mais usados. O banco da Markaplast não é afetado.

Depois da remoção, todos os testes do backend e do frontend passam, o build compila, a API sobe sem erros e o teste de ponta a ponta completo da Markaplast passou em todas as verificações.

## 9. Nome do sistema

O sistema passou a se chamar apenas **Markaplast** em todos os pontos do projeto; o nome anterior não aparece mais em nenhum arquivo, tela ou resposta da API.

| Onde | Agora |
|---|---|
| Título da aba do navegador, tela de login e cabeçalho | Markaplast |
| Nome da API (resposta de `/` e documentação em `/docs`) | Markaplast API |
| Origem gravada na pré-NF-e | `pre_nfe_markaplast` |
| Chave da sessão no navegador | `markaplast.accessToken` (quem estava logado precisa entrar de novo uma vez) |
| Nome do pacote do frontend | `markaplast-frontend` |
| Banco de dados no Docker (banco, usuário e senha) | `markaplast` |
| Serviços no Render | `markaplast-db`, `markaplast-api` e `markaplast-web` |

**Atenção ao banco local do Docker**: o PostgreSQL só cria o usuário e o banco na primeira vez que o volume de dados é iniciado. Por isso o volume também foi renomeado (`markaplast_postgres_data`): ao rodar `docker compose up --build`, o sistema sobe com um banco novo, já com os acessos iniciais. Os dados de um banco local criado antes da troca continuam guardados no volume antigo, mas não são usados. No Render, se o sistema já tiver sido publicado, os serviços novos são criados com os novos nomes e os antigos precisam ser removidos pelo painel.

Pré-NF-e geradas antes da troca, que guardavam a origem anterior dentro do conteúdo técnico da nota, passam a ter a origem `pre_nfe_markaplast` automaticamente quando a API inicia (`_atualizar_origem_pre_nfe`, em `backend/app/db/migrations.py`). A conversão troca qualquer origem de pré-NF-e (`pre_nfe_...`) diferente da atual, sem precisar citar o nome antigo no código; o restante do conteúdo da nota não é alterado. Ela é idempotente e foi validada no PostgreSQL com uma nota gerada pela versão original do sistema.

## 10. Recomendações

1. Criar a tela do painel de alertas e do histórico do pedido, que já têm a API pronta.
2. Levar a lista de vendedores para o banco (cadastro de vendedores), em vez de deixá-la fixa no código.
3. Validar no backend o tipo do movimento de estoque e impedir saldo negativo.
4. Relacionar pedido e estoque pelo código do produto.
5. Adotar Alembic para as migrações e trocar `on_event` por `lifespan`.
6. Implementar troca de senha pelo próprio usuário e revogação de token no logout.
7. Padronizar confirmações de exclusão (incluindo metas) e uma notificação de sucesso para ações como "Salvar preço".
8. Manter a varredura de acentuação como parte da revisão antes de cada entrega.

## 11. Arquivos alterados

**Backend**: `app/main.py`; `app/core/config.py`; `app/api/cargas.py`, `clientes.py`, `dashboard.py`, `fiscal.py`, `integracoes.py`, `metas.py`, `pedidos.py`, `precos.py`, `produtos.py`; `app/services/cep.py`, `estoque.py`, `fiscal.py`, `metas.py`, `regras.py`; `app/db/migrations.py`; `.env.example`; novo `tests/test_auditoria.py`.

**Frontend**: `index.html`, `package.json`, `package-lock.json`, `src/App.jsx`, `src/components/ValueModules.jsx`, `src/components/FluxoPedidos.jsx`, `src/lib/api.js`, `src/lib/constants.js`, `src/lib/domain.js`, `src/lib/domain.test.js`; novos `src/lib/erros.js` e `src/lib/erros.test.js`.

**Projeto e documentação**: `README.md`, `docker-compose.yml`, `render.yaml`, `.gitignore`, `docs/DEPLOY_RENDER_CLOUDFLARE.md` e este relatório.

## 12. Como rodar o projeto

Com Docker:

```bash
docker compose up --build
```

- Sistema: http://localhost:5173 (usuário `admin`, senha `Marka@2026` no ambiente local)
- API: http://localhost:8000 · documentação em http://localhost:8000/docs

Testes:

```bash
cd backend && pytest          # 56 testes
cd frontend && npm test       # 18 testes
```
