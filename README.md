# Markaplast

Sistema web de gestão de pedidos da **Markaplast**, fabricante de embalagens plásticas. Ele acompanha cada pedido do começo ao fim, da venda ao recebimento, passando por produção (PCP), logística, faturamento, financeiro e fiscal. Cada área tem o próprio acesso e enxerga só o que precisa.

Projeto desenvolvido como Trabalho de Conclusão de Curso (TCC).

![Área Comercial: cadastro e acompanhamento de pedidos](docs/imagens/tela-comercial.png)

## Funcionalidades

| Área | O que faz |
|---|---|
| **Inteligência** | Faturado no mês e no trimestre, pedidos prontos para faturar, pendências financeiras e acompanhamento de metas da empresa e de cada vendedor (diária, mensal e trimestral). |
| **Comercial** | Cadastro de pedidos com vários itens (modelo, cor, tampa, quantidade, valor da embalagem e da tampa), frete CIF ou FOB e tipo de faturamento (NF Markaplast ou ROM Gpack). Filtros por status, vendedor e período, e atalho para repetir o último pedido do cliente. |
| **Clientes** | Carteira de clientes com preenchimento do endereço pelo CEP e tabela de preços por cliente. |
| **Estoque** | Cadastro de produtos (SKUs), entradas, saídas e ajustes, com saldo atual, reservado, disponível e estoque mínimo. |
| **PCP** | Quadro de produção em que os pedidos são arrastados entre *A produzir*, *Em produção* e *Prontos*, com previsões, quantidade produzida e observações. |
| **Logística** | Separação entre retirada na fábrica (FOB) e entrega (CIF), com montagem de cargas por região, motorista e placa. |
| **Faturamento** | Emissão da nota com número obrigatório, consulta das notas emitidas por mês e faturamento por vendedor. |
| **Financeiro** | Situação de pagamento por cliente, com total pago e pendente. |
| **Fiscal** | Pré-NF-e gerada a partir do pedido e envio opcional para a Focus NFe em ambiente de homologação. |
| **Usuários** | Criação de acessos, troca de perfil, ativação e desativação e redefinição de senha (somente Administrador). |

Regras que o sistema aplica sozinho:

- **Estoque**: reserva os itens assim que o pedido é criado, dá baixa quando a nota é emitida e devolve a mercadoria se o pedido for cancelado.
- **Clientes**: o cliente é cadastrado ou atualizado automaticamente a partir do pedido.
- **Histórico**: toda mudança de etapa, quantidade, nota ou pagamento fica registrada com data e responsável.
- **Permissões**: cada ação é conferida no servidor de acordo com o perfil de quem está logado.

## Telas

> Prints com dados fictícios de demonstração.

| Quadro do PCP | Metas e faturamento (Inteligência) |
|---|---|
| ![Quadro do PCP](docs/imagens/tela-pcp.png) | ![Inteligência](docs/imagens/tela-inteligencia.png) |
| **Faturamento** | **Financeiro por cliente** |
| ![Faturamento](docs/imagens/tela-faturamento.png) | ![Financeiro](docs/imagens/tela-financeiro.png) |

## Fluxo do pedido

```mermaid
flowchart LR
    A["Novo pedido"] --> B["A produzir"] --> C["Em produção"] --> D["Prontos"]
    D -->|"FOB"| E["Pronto para retirada"]
    D -->|"CIF, em uma carga"| F["Pronto para o envio"]
    E --> G["Nota emitida"]
    F --> G
    G --> H["Pagamento registrado"]
```

1. O **Comercial** cadastra o pedido, e o estoque dos itens fica reservado.
2. O **PCP** move o pedido pelas etapas de produção até *Prontos*.
3. A **Logística** libera para retirada (FOB) ou monta uma carga de entrega (CIF).
4. O **Faturamento** emite a nota informando o número, e o estoque reservado recebe a baixa.
5. O **Financeiro** registra o pagamento.

O pedido pode ser cancelado em qualquer etapa; o histórico é mantido e o estoque, ajustado.

## Perfis de acesso

| Perfil | Usuário inicial | Acesso |
|---|---|---|
| Administrador | `admin` | Todas as áreas e gestão de usuários |
| Inteligência | `inteligencia` | Indicadores e metas |
| Comercial | `comercial` | Pedidos |
| Clientes | `clientes` | Carteira de clientes e tabela de preços |
| Estoque | `estoque` | Produtos e movimentação de estoque |
| PCP + Logística | `pcp` | Quadro de produção e logística, alternando entre as duas áreas |
| Faturamento | `faturamento` | Emissão de notas |
| Financeiro | `financeiro` | Pagamentos |
| Fiscal | `fiscal` | Pré-NF-e |
| Vendedor | criado pelo Administrador | Consulta de Inteligência, Comercial e Clientes, apenas com os próprios clientes e pedidos |

## Arquitetura

```mermaid
flowchart LR
    N["Navegador"] --> W["Frontend React"]
    W -->|"HTTP + JSON, com token de acesso"| A["API FastAPI"]
    A -->|"SQLAlchemy"| D[("PostgreSQL")]
    A --> C["ViaCEP / BrasilAPI"]
    A --> F["Focus NFe (homologação)"]
```

O frontend nunca fala direto com serviços externos: a consulta de CEP e a integração fiscal passam pela API, o que facilita trocar de fornecedor depois.

### Tecnologias

| Camada | Tecnologias |
|---|---|
| Frontend | React 19, Vite 6, Tailwind CSS 3, ícones Lucide, testes com Vitest |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic, Uvicorn, httpx, testes com pytest |
| Banco de dados | PostgreSQL 16 (SQLite para desenvolvimento rápido sem Docker) |
| Segurança | Senhas com PBKDF2-SHA256 e token assinado com HMAC-SHA256, com expiração |
| Infraestrutura | Docker Compose (local) e Render (publicação) |

### Estrutura de pastas

```
├── backend/
│   ├── app/
│   │   ├── api/        → rotas HTTP de cada área
│   │   ├── services/   → regras de negócio (estoque, fiscal, CEP, autenticação)
│   │   ├── models/     → tabelas do banco
│   │   ├── schemas/    → formatos de entrada e saída da API
│   │   ├── db/         → conexão e migrações automáticas
│   │   └── main.py     → inicialização da API
│   └── tests/          → testes automatizados do backend
├── frontend/
│   └── src/
│       ├── App.jsx     → telas de cada área
│       ├── components/ → componentes reutilizados
│       └── lib/        → chamadas à API e regras de cálculo
├── docs/               → guias, relatório de auditoria e imagens
├── docker-compose.yml
└── render.yaml
```

## Como executar

### Com Docker (recomendado)

```bash
docker compose up --build
```

| Endereço | O que é |
|---|---|
| http://localhost:5173 | Sistema (usuário `admin`, senha `Marka@2026`) |
| http://localhost:8000/docs | Documentação interativa da API |
| http://localhost:8000/health | Verificação da API e do banco |

A senha `Marka@2026` vale só para o ambiente local; não a reutilize em produção.

### Sem Docker

Requisitos: Python 3.12 ou mais novo e Node.js 22 ou mais novo.

**Backend**

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Linux/macOS: cp .env.example .env
uvicorn app.main:app --reload
```

O `.env.example` aponta para um PostgreSQL local. Se você não tiver o PostgreSQL instalado, apague a linha `DATABASE_URL` do `.env`: a API passa a usar um arquivo SQLite (`dev.db`). A senha inicial dos usuários é o valor de `AUTH_INITIAL_PASSWORD` no `.env`.

**Frontend** (em outro terminal)

```bash
cd frontend
npm install
copy .env.example .env          # Linux/macOS: cp .env.example .env
npm run dev
```

## Testes

```bash
cd backend && pytest       # 56 testes
cd frontend && npm test    # 18 testes
```

## Acessos iniciais

Na primeira inicialização, a API cria o usuário `admin` e um usuário para cada área (lista em [Perfis de acesso](#perfis-de-acesso)), todos com a senha definida em `AUTH_INITIAL_PASSWORD`. A variável precisa estar configurada antes do primeiro deploy e não altera senhas de usuários que já existam.

As sessões expiram conforme `AUTH_TOKEN_MINUTES` (12 horas por padrão), e `AUTH_SECRET` deve ser um valor longo e aleatório.

## Dados fictícios para demonstração

Para preencher uma base vazia com dados fictícios, configure `DEMO_DATA_ENABLED=true` no ambiente da API. A carga é idempotente: depois da primeira execução, reinicializações não duplicam os registros. A variável fica desativada por padrão.

A carga inclui clientes, produtos e saldos de estoque, pedidos em diferentes etapas, histórico, metas, preços por cliente, uma carga logística e rascunhos fiscais. Os dados são sintéticos; números de nota com prefixo `DEMO-` são apenas demonstrativos e não têm validade fiscal. A rotina recusa a carga e o reset se encontrar dados comerciais fora da base de demonstração. Ative-a somente em um banco vazio, sem migrar dados de produção.

Para executar manualmente, com o ambiente Python do backend e `DATABASE_URL` apontando para a base correta:

```bash
cd backend
python -m app.demo_seed
```

Para restaurar os dados de demonstração:

```bash
python -m app.demo_seed --reset
```

## Integrações

**CEP**: `GET /api/integracoes/cep/{cep}` consulta o ViaCEP e, se ele não responder, a BrasilAPI. Se os dois estiverem fora do ar, o sistema avisa e o endereço pode ser preenchido à mão.

**NF-e**: `POST /api/fiscal/pedidos/{pedido_id}/preparar-nfe` monta a pré-NF-e a partir do pedido. O envio para a Focus NFe fica desligado por padrão; para usar a homologação, configure:

```env
FISCAL_EMIT_ENABLED=true
FOCUS_NFE_TOKEN=token_da_focus
FOCUS_NFE_BASE_URL=https://api.focusnfe.com.br/v2
```

e use `POST /api/fiscal/notas/{nota_id}/enviar-homologacao`. Antes de emitir notas reais, valide com a contabilidade: certificado A1, dados do emitente, IE, regime tributário, NCM, CFOP, CST/CSOSN, PIS/COFINS e regras do estado.

## Publicação no Render

1. No Render, crie um **Blueprint** e selecione este repositório.
2. O Render lê o `render.yaml` e cria o banco `markaplast-db`, a API `markaplast-api` e o site `markaplast-web`.
3. Depois do primeiro deploy, confira:
   - `VITE_API_URL` no `markaplast-web` com o endereço público do `markaplast-api`;
   - `CORS_ORIGINS` no `markaplast-api` com o endereço público do `markaplast-web`;
   - `AUTH_INITIAL_PASSWORD` com uma senha segura.

Para usar um domínio próprio com Cloudflare, veja [docs/DEPLOY_RENDER_CLOUDFLARE.md](docs/DEPLOY_RENDER_CLOUDFLARE.md).

## Limitações e próximos passos

- **Painel de alertas**: estoque crítico, pedidos parados, rotas sem motorista e vendas por produto já são calculados pela API (`/api/dashboard`), mas ainda não têm tela.
- **Histórico do pedido**: é gravado e pode ser consultado pela API (`/api/historico`), mas ainda não tem tela.
- **Banco de dados**: as tabelas são criadas e ajustadas na inicialização; para produção, o próximo passo é adotar migrações versionadas com Alembic.
- **Contas**: falta troca de senha pelo próprio usuário e encerramento da sessão no servidor ao sair.
- **Vendedores**: a lista de vendedores está fixa no código; o ideal é um cadastro próprio.
- **Fiscal**: a emissão de notas reais depende do cadastro fiscal completo (emitente, NCM, CFOP e regras tributárias por produto).

## Documentação

- [Relatório de auditoria](docs/RELATORIO_AUDITORIA.md): revisão de português, codificação, funcionamento e segurança do sistema.
- [Publicação no Render com Cloudflare](docs/DEPLOY_RENDER_CLOUDFLARE.md)
- [Roadmap](docs/ROADMAP.md)
