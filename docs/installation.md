# Installation guide

## Environment setup

1. Install Python 3.11 or later.
2. Install Node.js 20+ and npm.
3. Create a project virtual environment.
4. Install Python and Node dependencies.

## Local development run

```powershell
cd "C:\Users\USER\Desktop\my data\BEFORE"
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
flask --app app bootstrap-admin
flask --app app run
```

## Supabase setup

For local development, review the workspace-root `.env.example` and set `SECRET_KEY` in the existing workspace-root `.env`. SQLite is used unless `DATABASE_URL` is set. Revoke and rotate any Supabase secret previously shared in chat, remove it from both environment files, and do not copy it into other files.

Production settings still require:

- `DATABASE_URL`
- `SUPABASE_URL`
- `SUPABASE_SECRET_KEY`
- `SECRET_KEY`

The current build does not include PostgreSQL migrations or RLS policies and must not be pointed at production data. Rebuild Tailwind from the `BEFORE` directory with `npm install` and `npm run build` if needed.
