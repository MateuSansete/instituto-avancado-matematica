# Contexto do projeto — status final

Bloco 1 implementado. Frontend React 18 + TypeScript, Vite 6, Tailwind CSS 3, React Router 6 e Lucide React. Inter hospedada localmente. Compatível com Node 18 instalado.

- frontend/src/components contém layout, contato, superfície SVG e estrutura de páginas.
- frontend/src/pages contém início, catálogo pesquisável, detalhes, turmas filtráveis e pré-matrícula.
- frontend/src/data centraliza o catálogo demonstrativo e os dados oficiais do IAM: escola particular, R. das Paineiras e WhatsApp (61) 99921-0179.
- frontend/src/services/api.ts centraliza fetch tipado, erros da API e suporte futuro a Bearer; configure `VITE_API_BASE_URL` (padrão `http://localhost:8000/api/v1`, exemplo em `frontend/.env.example`).
- O site público carrega cursos, turmas, horários e vagas de `GET /api/v1/public/courses` e envia pré-matrículas para `POST /api/v1/public/pre-enrollments`; leads não são mais armazenados em localStorage.
- O painel em `/admin` usa JWT com token somente em `sessionStorage`, valida o usuário via `/auth/me`, protege rotas e aplica RBAC: ADMIN acessa dashboard, pré-matrículas, acadêmico, alunos e financeiro; TEACHER acessa acadêmico e frequência.
- O painel inclui KPIs e ocupação, conversão de pré-matrículas, cadastro acadêmico e de alunos, mensalidades/pagamentos e diário de classe; layout responsivo com navegação lateral retrátil no mobile.
- backend: FastAPI síncrono, SQLAlchemy 2, PostgreSQL, Alembic e Pytest.
- backend/app/core contém configurações, banco, segurança e dependências; backend/app/modules/auth contém usuários, autenticação e RBAC.
- backend/app/modules/students gerencia alunos e responsáveis; academic gerencia cursos, turmas e horários; enrollments gerencia pré-matrículas, matrículas e conversão transacional.
- backend/app/modules/finance gerencia mensalidades e pagamentos, com inadimplência calculada na resposta; attendance registra aulas e chamadas; dashboard agrega KPIs administrativos e alertas de baixa frequência.
- backend/alembic versiona autenticação, cadastros acadêmicos, matrículas, financeiro e frequência; backend/scripts/seed.py cria usuários, cursos, turmas, alunos, mensalidades e chamadas demonstrativas de forma idempotente.
- API em /api/v1; rotas públicas de cursos e pré-matrícula, rotas administrativas protegidas por JWT/RBAC e escopo das turmas para professores.
- Executar backend com `cd backend && docker compose up -d --build`, depois `docker compose exec api alembic upgrade head` e `docker compose exec api python -m scripts.seed`. Testes: `pip install -e '.[dev]'` e `pytest`.
- Imagens locais derivadas da referência e do logo fornecidos. Interface reconstruída com componentes e CSS.
- O site público destaca reforço de Matemática no Fundamental I/II e Ensino Médio, preparação para PAS/ENEM/vestibulares, quatro etapas de acompanhamento e atendimento presencial/remoto/online ao vivo.
- CTAs de pré-matrícula e WhatsApp aparecem no hero, catálogo de cursos, contato, página de pré-matrícula e banner de fechamento. A mensagem do WhatsApp pode ser personalizada no contato.
- O catálogo público e o seed usam três trilhas demonstrativas; os slugs existentes são preservados e as turmas cobrem presencial na R. das Paineiras e online ao vivo.
- Validação do refinamento público: `npm run build`, `npx tsc --noEmit` e `cd backend && .venv/bin/pytest -q` aprovados; seed executado duas vezes e `GET /api/v1/public/courses` retornou as três trilhas e modalidades.

- Bloco 7: frontend containerizado em multi-stage (Node 20 + Nginx), com fallback SPA e gzip; Compose na raiz orquestra PostgreSQL 16, migrations/seed automáticos na API e site.
- O Compose raiz configura CORS para `localhost:5173`, `localhost:5174` e a porta web configurada; portas padrão: API `8000`, web `8080`, PostgreSQL `5432`, personalizáveis no `.env`.
- `README.md` documenta arquitetura, modelo ER, endpoints, execução Docker/local, testes e credenciais demonstrativas.
- Execução full-stack: `docker compose up --build`; desenvolvimento local e validações estão descritos no README.
- Validação do Bloco 7: `docker compose config -q`, `docker compose build`, `npm run build` e `npx tsc --noEmit` concluídos com sucesso.
- `frontend/vercel.json` aplica fallback SPA para rotas diretas na Vercel; configure `VITE_API_BASE_URL` no projeto Vercel para a API hospedada.
- Login administrativo inclui atalhos para preencher credenciais de demonstração ADMIN e TEACHER; autenticação JWT permanece inalterada.

Executar o frontend localmente com `npm ci` e `VITE_API_BASE_URL=http://localhost:8000/api/v1 npm run dev`. Configure `VITE_API_BASE_URL` se a API usar outra porta. Build e verificação de tipos com `npm run build` e `npx tsc --noEmit`.
