# Yangi Savat

Django provides the REST API and database-backed store. The independent Vue and
React applications are in `frontends/vue` and `frontends/react`.

## Run the API

From the project root:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is available under `/api/`. It uses Django session authentication;
clients should first request `GET /api/csrf/` and send the returned
`csrftoken` cookie as `X-CSRFToken` on write requests.

Main routes: `GET /api/products/`, `/api/auth/{register,login,logout,me}/`,
`/api/cart/`, `/api/cart/items/<product_id>/`, `/api/orders/`,
`POST /api/orders/checkout/`, and staff-only `GET /api/admin/orders/`.

## Run a frontend

Start the API first. Each Vite app proxies `/api` requests to
`http://127.0.0.1:8000`.

React:

```powershell
cd frontends\react
npm install
npm run dev
```

Vue (use a different port if running both apps at once):

```powershell
cd frontends\vue
npm install
npm run dev -- --port 5174
```
