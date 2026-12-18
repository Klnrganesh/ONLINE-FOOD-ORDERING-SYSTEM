# FoodieHub

FoodieHub is a responsive Django ordering demo showcasing regional Andhra Pradesh and Telangana dishes, sample neighbourhood restaurants, a server-priced cart, coupons, customer accounts, staff tools and order tracking.

The restaurant listings, ratings, menu prices and delivery estimates are sample data—not live businesses or guarantees. Dish photography is stored locally in the project. The biryani, haleem and Double Ka Meetha photos are matched to the named dishes; other photos are illustrative examples of the dish type.

## Run on Windows

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000. Customers can register at `/accounts/signup/`. Staff can sign in at `/admin/`, manage restaurants, dishes, orders and coupons, and use `/staff/reports/` for sales summaries. The top navigation includes a Home link from every page.

SQLite is the default. To use MySQL, create `foodiehub` and set `DB_ENGINE=mysql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT` in `.env`. PyMySQL is included.

## Demo checkout

- **Cash on delivery** creates an unpaid order.
- **Online payment · demo** immediately records a clearly labelled simulated payment. It does not open a gateway, contact a bank, store card details or charge money.
- In demo mode, the order history advances demo orders through preparation, delivery and delivered after approximately 20, 55 and 90 seconds. It refreshes while an order is in progress. Turn this simulation off with `FOODIEHUB_DEMO_ORDER_FLOW=False` outside a demo.
- Seeded codes: `TASTY20` (20% off up to ₹100 on ₹299+), `WELCOME50` (₹50 off ₹399+) and `FREESHIP` (free delivery on ₹199+). The server rechecks coupons and recalculates all prices at checkout.

## Project checks

```powershell
python manage.py check
python manage.py test
```

## Deploy on Render

1. Create a PostgreSQL database and a Web Service for this repository on Render.
2. Set the Web Service build command to `bash build.sh` and its start command to `gunicorn foodiehub.wsgi:application`.
3. Add these environment variables to the Web Service:
   - `DATABASE_URL`: the Render PostgreSQL connection string.
   - `DJANGO_SECRET_KEY`: a long, randomly generated secret.
   - `DJANGO_DEBUG`: `False`.
   - `DJANGO_ALLOWED_HOSTS`: `.onrender.com` (or your exact Render hostname and custom domain).
   - `DJANGO_CSRF_TRUSTED_ORIGINS`: `https://<your-render-hostname>` (and your HTTPS custom domain, if used).

The build script migrates the database and runs the idempotent `seed_demo` command, so the sample restaurants, dishes and coupons appear on a fresh Render database. The database URL overrides the existing SQLite/MySQL configuration; without it, local database behavior is unchanged. WhiteNoise serves collected static assets. Run `python manage.py check` locally before deployment. Render's filesystem is ephemeral, so configure persistent/object storage before relying on uploaded media in production.

## Production considerations

This is a full local demo, not a production-ready food-delivery operation. It intentionally has no real payment processing, restaurant onboarding, dispatch service, email/SMS, or payment webhooks. Before a production launch, integrate a payment provider with webhook reconciliation, run the order lifecycle from trusted restaurant/dispatch events rather than the demo timer, configure production secrets/HTTPS/hosts and secure cookie settings, review privacy and retention requirements, and deploy with a managed database and monitored application server.

## Photo sources

The original illustrative photos are stored locally in `static/images/menu/` and sourced from Unsplash. Source photo pages can be opened by replacing each ID below in `https://unsplash.com/photos/<id>` where available:

- `photo-1589302168068-964664d93dc0`, `photo-1603894584373-5ac82b2ae398`
- `photo-1585937421612-70a008356fbe`, `photo-1565557623262-b51c2513a641`
- `photo-1601050690597-df0568f70950`, `photo-1589301760014-d929f3979dbc`
- `photo-1555939594-58d7cb561ad1`, `photo-1600891964599-f61ba0e24092`
- `photo-1578985545062-69928b1d9587`, `photo-1568901346375-23c9450c58cd`
- `photo-1512621776951-a57141f2eefd`, `photo-1569718212165-3a8278d5f624`
- `photo-1546069901-ba9599a7e63c`

The corrected dish-specific photos are from Wikimedia Commons:

- `hyderabadi-chicken-biryani.jpg` — Dheerajk88, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), [source](https://commons.wikimedia.org/wiki/File:Chicken_Hyderabadi_Biryani.JPG)
- `hyderabadi-vegetable-biryani.jpg` — Nish1892, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), [source](https://commons.wikimedia.org/wiki/File:Hyderabadi_Vegetable_Biryani.jpg)
- `hyderabadi-haleem.jpg` — Chandu7299, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), [source](https://commons.wikimedia.org/wiki/File:Haleem_hyderabadi.jpg)
- `double-ka-meetha.jpg` — Miansari66, [CC0](https://creativecommons.org/publicdomain/zero/1.0/), [source](https://commons.wikimedia.org/wiki/File:Double_Ka_Meetha.JPG)
