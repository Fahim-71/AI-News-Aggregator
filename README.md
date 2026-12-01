# The AI Daily — AI News Aggregator

Full-stack project: **Django + PostgreSQL + React + Claude API**.

- RSS aggregation with images, refreshed hourly
- AI per article: summary, category, sentiment, topics
- "Ask the news": Q&A grounded in stored articles, with citations
- User accounts (register / login) and saved articles
- REST API, React frontend, tests, Docker

## Run locally
```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # set Postgres password and ANTHROPIC_API_KEY
python manage.py migrate
cd frontend; npm install; npm run build; cd ..
python manage.py runserver 8010
```
- React app: http://127.0.0.1:8010/app/
- Classic server-rendered pages: http://127.0.0.1:8010/
- Frontend dev with hot reload: `cd frontend; npm run dev` (http://localhost:5173, proxies `/api` to Django)

## Update news
`python manage.py update_news` (fetch + AI analysis). On Windows, `update_news.bat` is run hourly by a scheduled task.

## REST API
| Method | Path | Notes |
|---|---|---|
| GET | `/api/me/` | current user + CSRF token |
| POST | `/api/auth/register/`, `/login/`, `/logout/` | session auth |
| GET | `/api/articles/?q=&category=&sentiment=&bookmarked=1&limit=&offset=` | |
| POST | `/api/articles/<id>/bookmark/` | login required, toggles |
| POST | `/api/ask/` | `{question}` |
| POST | `/api/refresh/` | login required |

## Tests
`python manage.py test`

## Docker
```
copy .env.example .env
docker compose up --build
```
Open http://localhost:8000/app/ — runs Postgres, the web app (gunicorn) and an hourly update loop.
