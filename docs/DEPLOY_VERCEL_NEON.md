# Publicação na Vercel com Neon

O Markaplast usa dois projetos na Vercel, conectados ao mesmo repositório:

| Projeto | Pasta do projeto | Endereço de produção |
|---|---|---|
| `markaplast-frontend` | `frontend/` | https://markaplast.vercel.app |
| `markaplast-api` | `backend/` | https://markaplast-api.vercel.app |

O banco PostgreSQL de produção fica no Neon. O Docker Compose continua disponível para desenvolvimento local.

## Variáveis de ambiente

Configure as variáveis nas configurações de cada projeto na Vercel. Não salve credenciais ou valores secretos no repositório.

No projeto `markaplast-frontend`:

```env
VITE_API_URL=https://markaplast-api.vercel.app
```

No projeto `markaplast-api`:

```env
DATABASE_URL=<connection string do PostgreSQL no Neon>
ENVIRONMENT=production
CORS_ORIGINS=https://markaplast.vercel.app
AUTH_SECRET=<valor longo e aleatório>
AUTH_INITIAL_PASSWORD=<senha inicial dos acessos>
AUTH_TOKEN_MINUTES=720
FISCAL_EMIT_ENABLED=false
FOCUS_NFE_BASE_URL=https://api.focusnfe.com.br/v2
```

`AUTH_INITIAL_PASSWORD` é usada somente para criar usuários que ainda não existem. Configure-a antes da primeira inicialização da API e guarde-a em local seguro.

## Conferência após o deploy

Abra https://markaplast-api.vercel.app/health. Uma resposta com `status` e `database` como `ok` confirma que a API está acessível e conectada ao banco.

Para detalhes dos projetos já publicados, use as configurações de cada projeto na Vercel. Não crie um arquivo de configuração de deploy sem antes conferir as configurações atuais dos projetos.
