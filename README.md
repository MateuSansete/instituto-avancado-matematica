# Instituto Avançado de Matemática (IAM)

Aplicação full-stack demonstrativa para o Instituto Avançado de Matemática: site institucional público e sistema administrativo interno para gestão acadêmica, financeira e de frequência.

## Arquitetura

- **Frontend:** React, TypeScript e Vite; o site público consome a API para catálogo e pré-matrículas, e a área `/admin` oferece os fluxos internos.
- **Backend:** FastAPI, SQLAlchemy 2 síncrono, PostgreSQL 16 e Alembic.
- **Organização:** monólito modular enxuto, com fluxo `Router -> Service -> Models`.
- **Autenticação e autorização:** JWT e RBAC. `ADMIN` acessa os módulos administrativos; `TEACHER` acessa turmas e frequência com escopo limitado às próprias turmas.
- **Inadimplência:** `OVERDUE` é calculado dinamicamente nas respostas de mensalidades quando uma cobrança pendente vence; não depende de workers.
- **Conversão de pré-matrículas:** cria os registros acadêmicos relacionados em transação atômica.
- **Entrega:** Docker Compose orquestra PostgreSQL, API e frontend servido pelo Nginx. Na inicialização, a API aplica as migrations e executa o seed idempotente.

## Modelagem de dados

```mermaid
erDiagram
    USERS ||--o{ CLASSES : teaches
    COURSES ||--o{ CLASSES : offers
    CLASSES ||--o{ CLASS_SCHEDULES : schedules
    COURSES ||--o{ PRE_ENROLLMENTS : receives
    CLASSES o|--o{ PRE_ENROLLMENTS : selected_for
    GUARDIANS o|--o{ STUDENTS : responsible_for
    STUDENTS ||--o{ ENROLLMENTS : has
    CLASSES ||--o{ ENROLLMENTS : contains
    ENROLLMENTS ||--o{ INVOICES : billed_by
    INVOICES ||--o{ PAYMENTS : settled_by
    CLASSES ||--o{ LESSONS : has
    LESSONS ||--o{ ATTENDANCES : records
    ENROLLMENTS ||--o{ ATTENDANCES : attendance_for

    USERS {
        int id PK
        string full_name
        string email UK
        string role
        boolean is_active
    }
    GUARDIANS {
        int id PK
        string full_name
        string cpf
        string phone
    }
    STUDENTS {
        int id PK
        int guardian_id FK
        string full_name
        date birth_date
    }
    COURSES {
        int id PK
        string name
        string modality
    }
    CLASSES {
        int id PK
        int course_id FK
        int teacher_id FK
        string name
        int max_students
    }
    CLASS_SCHEDULES {
        int id PK
        int class_id FK
        string day_of_week
    }
    PRE_ENROLLMENTS {
        int id PK
        int course_id FK
        int class_id FK
        string status
    }
    ENROLLMENTS {
        int id PK
        int student_id FK
        int class_id FK
        string status
        decimal monthly_fee
    }
    INVOICES {
        int id PK
        int enrollment_id FK
        string reference_month
        decimal amount
        string status
    }
    PAYMENTS {
        int id PK
        int invoice_id FK
        decimal paid_amount
        date payment_date
    }
    LESSONS {
        int id PK
        int class_id FK
        date lesson_date
        string topic
    }
    ATTENDANCES {
        int id PK
        int lesson_id FK
        int enrollment_id FK
        boolean present
    }
```

## Módulos e endpoints principais

Todas as rotas abaixo, exceto `/health`, usam o prefixo `/api/v1`.

| Módulo | Endpoints principais | Acesso |
|---|---|---|
| Saúde | `GET /health` | Público |
| Autenticação | `POST /auth/login`, `GET /auth/me` | Login público; perfil autenticado |
| Catálogo público | `GET /public/courses`, `POST /public/pre-enrollments` | Público |
| Pré-matrículas | `GET /pre-enrollments`, `PATCH /pre-enrollments/{id}`, `POST /pre-enrollments/{id}/convert` | ADMIN |
| Cursos e turmas | `/courses`, `/classes`, `/classes/{id}/schedules` | ADMIN; TEACHER consulta turmas autorizadas |
| Alunos e matrículas | `/guardians`, `/students`, `/enrollments` | ADMIN |
| Financeiro | `POST /invoices/generate`, `GET /invoices`, `PATCH /invoices/{id}/cancel`, `POST /invoices/{id}/payments`, `GET /payments` | ADMIN |
| Frequência | `POST /classes/{id}/lessons`, `GET /classes/{id}/lessons`, `GET /lessons/{id}`, `PUT /lessons/{id}/attendances`, `GET /classes/{id}/attendance-summary` | ADMIN; TEACHER nas próprias turmas |
| Dashboard | `GET /dashboard/summary` | ADMIN |
| Usuários | `POST /users`, `GET /users`, `PATCH /users/{id}` | ADMIN |

## Executar com Docker Compose

Requer Docker Engine e Docker Compose; GNU Make é opcional. Na raiz do projeto:

```sh
make up
```

O alvo `make up` constrói as imagens e inicia a aplicação em segundo plano; migrations e seed são executados na inicialização da API. Para quem não tem `make`, use diretamente `docker compose up --build`. `make down` encerra os serviços e `make logs` acompanha os logs.

Copie `.env.example` para `.env` se quiser personalizar portas e configurações. Acesse:

- Site: <http://localhost:8080>
- Login administrativo: <http://localhost:8080/admin/login>
- Documentação interativa da API: <http://localhost:8000/docs>

Portas padrão: web `8080`, API `8000` e PostgreSQL `5432`. Se alguma estiver ocupada, defina `WEB_PORT`, `API_PORT` ou `POSTGRES_PORT` no `.env` antes de iniciar. Por exemplo, a URL da API no build do frontend acompanha `API_PORT`. A chave `SECRET_KEY` do exemplo é apenas demonstrativa; substitua-a antes de qualquer implantação real.

## Desenvolvimento local

Requer GNU Make, Python 3.12, Node.js 20+, npm e Docker para executar o PostgreSQL. Na raiz, use terminais separados:

```sh
make backend
```

`make backend` cria `backend/.env` e `backend/.venv` apenas se necessário, inicia o PostgreSQL, instala as dependências, aplica migrations, executa o seed e inicia a API com reload. Para não conflitar com serviços locais, o desenvolvimento usa PostgreSQL `5433`, API `8002` e Vite `5175`; personalize com `make backend POSTGRES_PORT=... DEV_API_PORT=...` e `make frontend DEV_API_PORT=... DEV_WEB_PORT=...` se necessário.

Em outro terminal:

```sh
make frontend
```

`make frontend` instala as dependências npm, aponta o site para a API local e inicia o Vite.

O `make test` usa o banco de testes em `localhost:5433`; ajuste `POSTGRES_PORT` ao usar outra porta.

## Testes e build

```sh
make test
```

`make test` executa `pytest -q` usando `backend/.venv`; rode `make backend` ao menos uma vez para preparar esse ambiente. Para o frontend, use:

```sh
cd frontend
npm ci
npm run build
npx tsc --noEmit
```

Para validar a configuração e construir as imagens:

```sh
docker compose config -q
docker compose build
```

## Deploy de demonstração (Vercel + Render + Neon)

Esta configuração publica o frontend na Vercel, a API no Render e usa PostgreSQL hospedado no Neon. Os comandos abaixo são para uma implantação demonstrativa; não use dados reais de alunos, responsáveis ou pagamentos.

### 1. Banco de dados no Neon

Crie um projeto PostgreSQL e copie a connection string. No Render, configure `DATABASE_URL` com a URL do Neon usando o driver psycopg: troque o prefixo `postgresql://` por `postgresql+psycopg://` e mantenha os parâmetros SSL fornecidos pelo Neon, como `sslmode=require`.

### 2. API no Render

Crie um **Web Service** conectado ao repositório, com **Root Directory** `backend` e runtime Python 3.12. Configure:

- **Build Command:** `pip install .`
- **Start Command:** `alembic upgrade head && python -m scripts.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Environment Variables:** `DATABASE_URL` com a URL do Neon; `SECRET_KEY` com um segredo aleatório forte; `CORS_ORIGINS` com uma lista JSON contendo a origem pública da Vercel, por exemplo `["https://seu-projeto.vercel.app"]`.

Use a URL exata de produção da Vercel em `CORS_ORIGINS`; não deixe `["*"]` em produção, pois a API permite credenciais. O seed cria os usuários de demonstração listados abaixo com senhas conhecidas: mantenha apenas dados fictícios e não use essas contas em um ambiente com dados reais.

### 3. Frontend na Vercel

Importe o mesmo repositório e defina **Root Directory** como `frontend`. Configure a variável de ambiente de build:

```text
VITE_API_BASE_URL=https://sua-api.onrender.com/api/v1
```

Substitua pelo domínio efetivo do Web Service no Render e publique. O arquivo `frontend/vercel.json` encaminha as rotas do React Router para `index.html`. Se configurar um domínio próprio ou mudar o domínio Vercel, atualize também `CORS_ORIGINS` no Render e faça novo deploy da API.

### 4. Inicialização em plano gratuito

Os serviços gratuitos podem suspender ou hibernar quando ociosos; a primeira requisição depois disso pode demorar. Opcionalmente, configure um monitor HTTP no UptimeRobot para consultar `https://sua-api.onrender.com/health` a cada 10 minutos. Isso pode reduzir a espera, mas não garante disponibilidade nem elimina as limitações do plano.

## Credenciais demonstrativas

| Papel | E-mail | Senha |
|---|---|---|
| ADMIN | `admin@iam.edu.br` | `admin123` |
| TEACHER | `victor@iam.edu.br` | `professor123` |

As credenciais e dados seed são exclusivamente para demonstração e não devem ser usados em produção.
