# Dicionário de Libras: expansão com variações regionais e curadoria

Protótipo do trabalho final de **Análise e Modelagem de Sistemas** (UDESC/CCT, 2026).
O sistema expande o [Dicionário de Libras do INES](https://dicionario.ines.gov.br/) com quatro recursos:

- **Edição completa dos verbetes** pelo curador, com histórico (quem alterou, quando e o quê).
- **Variações**: cada verbete tem um ou mais sinais. Cada sinal tem região (UF ou Nacional), e um deles é o padrão.
- **Vídeo do sinal**, enviado com o termo de uso de imagem (LGPD) e convertido para MP4 em até 720p.
- **Fluxo de aprovação**: o colaborador propõe, e o curador aprova, pede ajustes ou rejeita.

| Parte | Tecnologias |
|---|---|
| Backend | Python 3.12+, FastAPI, SQLAlchemy 2, PostgreSQL, ffmpeg (pacote `imageio-ffmpeg`) |
| Frontend | React 18, TypeScript, Vite, React Router |

## Como rodar

### 1. Banco de dados (PostgreSQL na porta 5433)

O projeto espera um Postgres local na **porta 5433**, para não conflitar com outro banco na 5432.

- **Postgres instalado no Windows:** a porta é definida na instalação. Para mudar depois, edite `port = 5433` em
  `postgresql.conf` e reinicie o serviço.
- **Docker:** este comando sobe um Postgres já na porta 5433:

  ```powershell
  docker run -d --name libras-db -e POSTGRES_PASSWORD=postgres -p 5433:5432 postgres:16
  ```

Crie o banco:

```powershell
psql -h localhost -p 5433 -U postgres -c "CREATE DATABASE dicionario_libras"
```

### 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env      # ajuste usuário/senha do Postgres se forem diferentes
python -m app.seed          # cria as tabelas e os dados de exemplo
uvicorn app.main:app --reload
```

A API fica em http://localhost:8000. A documentação interativa (Swagger) está em http://localhost:8000/docs.

`python -m app.seed --recriar` apaga todas as tabelas e começa do zero.

### 3. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Abra http://localhost:5173. O Vite repassa `/api` e `/media` para o backend.

### Contas de teste (criadas pelo seed)

| E-mail | Senha | Papéis |
|---|---|---|
| `colaboradora@dicionario.test` | `colabora123` | colaborador |
| `curadora@dicionario.test` | `curadora123` | curador, colaborador |
| `curador@dicionario.test` | `curador123` | curador, colaborador |
| `admin@dicionario.test` | `admin12345` | administrador |

Qualquer pessoa também pode se cadastrar como colaborador pela tela "Quero colaborar".

> Os verbetes do seed são **ilustrativos**. As descrições dos sinais não foram revisadas por especialista em Libras
> e os sinais não têm vídeo. Para testar o fluxo, proponha um sinal com qualquer vídeo curto.

## Testes

```powershell
cd backend
.venv\Scripts\python -m pytest
```

São 17 testes de API. Por padrão eles usam SQLite em arquivo temporário e geram um vídeo de teste com o ffmpeg.
Para rodar contra o Postgres, aponte a variável `PG_TESTE` para um banco **descartável** (as tabelas são apagadas a
cada teste), nunca para o `dicionario_libras`:

```powershell
$env:PG_TESTE = "postgresql+psycopg://postgres:postgres@localhost:5433/dicionario_libras_teste"
.venv\Scripts\python -m pytest
```

Os testes cobrem:

- busca e filtros;
- homônimos e variações;
- o fluxo completo (rascunho → pendente → ajustes → reenvio → aprovação);
- rejeição com descarte do vídeo;
- consentimento de menor de idade;
- validação de vídeo;
- permissões, incluindo a regra de que o curador não avalia a própria proposta.

## Arquitetura

O backend usa uma arquitetura em camadas:

```
backend/app/
├── routers/      # camada HTTP: rotas, validação de entrada e checagem de papel
├── services/     # regras de negócio: estados da proposta, mídia, histórico, notificações
├── models.py     # entidades (diagrama de classes) mapeadas com SQLAlchemy
├── schemas.py    # formatos de entrada e saída da API (Pydantic)
└── seed.py       # cria as tabelas e os dados de exemplo
```

- **Regras no servidor:** as regras do domínio ficam em `services/` e não dependem do FastAPI. Os papéis são
  checados no servidor em toda escrita (RNF05).
- **Vídeo:** a conversão roda em segundo plano depois do upload. A interface acompanha o status (processando, pronto
  ou erro).
- **Descarte:** os vídeos com prazo de descarte vencido são apagados quando o servidor inicia.

### Estados da proposta

```
RASCUNHO ──enviar──▶ PENDENTE ──aprovar──▶ APROVADA (sinal publicado)
   │                   ├──pedir ajustes──▶ AJUSTES_SOLICITADOS ──enviar──▶ PENDENTE
   │                   └──rejeitar──▶ REJEITADA (vídeo apagado em 30 dias)
   └── RASCUNHO / AJUSTES_SOLICITADOS ──cancelar──▶ CANCELADA
```

### Requisitos atendidos pelo protótipo

| Requisito | Onde |
|---|---|
| RF01 busca por palavra, letra, assunto e mão | `GET /api/verbetes` · página inicial |
| RF02 verbete com todas as variações | `GET /api/verbetes/{id}` · página do verbete (abas por região) |
| RF03, RF04 e RF09 edição, sinal padrão e histórico | `PATCH /api/verbetes/{id}`, `/api/sinais/*` · "Editar verbete" |
| RF05, RF06 e RF11 proposta com vídeo e consentimento | `/api/propostas/*` · "Propor sinal" (3 etapas) |
| RF07 e RF17 fila e avaliação | `/api/propostas/pendentes`, `/avaliar` · "Curadoria" |
| RF08 notificações | `/api/notificacoes` · contador no menu (o e-mail é simulado no log) |
| RF10 autenticação por papel | JWT + `deps.py` |
| RF14 player com pausa, repetição e velocidade | componente `PlayerSinal` |
| RF15 e RF16 acompanhar e corrigir propostas | "Minhas propostas" |

Fora do protótipo por enquanto:

- telas de administração de papéis e listas auxiliares (RF13 e RF18). Esses dados vêm do seed;
- formulário público de revogação e remoção (RF12);
- migrações com Alembic. Hoje as tabelas são criadas pelo `seed.py`.

As decisões de modelagem estão em [docs/decisoes.md](docs/decisoes.md). A revisão do relatório está em
[docs/revisao-relatorio.md](docs/revisao-relatorio.md).
