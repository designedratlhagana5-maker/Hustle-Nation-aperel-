# Hustle Nation Apparel — single-domain Flask store

A responsive, one-domain Flask storefront inspired by modern athletic-brand e-commerce layouts, using the supplied Hustle Nation logo and the product names/prices visible in the supplied price-list image.

## Included
- One Flask app and one Render web service/domain; all pages are routes in the same app.
- 5-second animated logo intro.
- Responsive storefront, collections, product grid, shopping bag, quantity controls and checkout request creation.
- SQLite locally; PostgreSQL on Render through `DATABASE_URL`.
- Admin dashboard: add/edit/hide/delete products, upload product images, set specials and discounts, upload/link video adverts, change logo, view orders, set order status and Paxi tracking code.
- Separate creator dashboard: maintenance mode, coming-soon mode and editable terms.
- Customer WhatsApp-number sign-in with one-time PIN using Twilio Verify when configured.
- Development-only PIN fallback when Twilio is not configured (PIN is logged in server logs and displayed on the verification page). Do not launch publicly with this fallback.
- Paxi preferred-store request field and tracking-code/status page. This is **not** a live Paxi API connection; Paxi must provide approved integration access for live store lookup, label booking and carrier tracking.
- WhatsApp contact links and draft terms and conditions.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux/Android Pydroid terminal: source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file (or set environment variables):

```env
SECRET_KEY=replace-with-a-long-random-secret
ADMIN_USERNAME=admin
ADMIN_PASSWORD=use-a-strong-unique-password
CREATOR_USERNAME=creator
CREATOR_PASSWORD=use-a-different-strong-password
WHATSAPP_HELP_NUMBER=27698881104
WHATSAPP_SUPPORT_NUMBER=27798462966
```

For local-only PIN testing without Twilio, set `FLASK_DEBUG=1` before running. The development PIN will appear on screen and in the server log. With `FLASK_DEBUG` off, the app fails closed until Twilio is configured. Run `python app.py`, then open `http://127.0.0.1:5000`.

## WhatsApp PIN verification
Create a Twilio Verify service with WhatsApp enabled and set:

```env
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_VERIFY_SERVICE_SID=VA...
```

Phone numbers should be entered in international format, e.g. `+27791234567`. Test with approved sender/recipient configuration first. If these values are absent, the app uses a local development PIN; that is not real WhatsApp delivery.

## Deploy to Render
1. Push this folder to a new GitHub repository.
2. In Render, choose **New → Blueprint** and connect the repository, or create one Python web service and one PostgreSQL database using the settings below.
3. The `render.yaml` blueprint creates a single public web service and a PostgreSQL database. It does not create a second public domain or separate storefront service.
4. Set `ADMIN_PASSWORD` and `CREATOR_PASSWORD` as secret environment variables in Render. Add Twilio Verify credentials for real WhatsApp PINs.
5. Deploy. The health endpoint is `/health`.

If Render's Blueprint validator rejects a database plan for your account/region, create the PostgreSQL database from the Render dashboard and attach its internal connection string as `DATABASE_URL`; keep the single web service.

## Paxi integration still required
The Paxi page currently collects a requested store name and shows order status/tracking code entered by staff. For live Paxi point search, parcel booking, rates and carrier events, obtain the official Paxi merchant/API integration documentation and credentials and implement against that supported API. Do not advertise live tracking until this is connected.

## Before launch
- Change all credentials and set a strong `SECRET_KEY`.
- Configure Twilio Verify and remove/disable the development PIN fallback for production.
- Confirm product availability, sizes, colours, actual product photos and delivery fees.
- Have the terms, returns/refunds, POPIA privacy notice and consumer disclosures reviewed for your business.
- Configure backups for the PostgreSQL database and uploaded media. The Render Blueprint attaches a 1 GB persistent disk for uploaded media; this means the web service runs as a single instance. Increase disk capacity or move media to object storage as the store grows.
- This starter records an order request; it does not process card payments. Confirm payment securely with the customer outside the app until a payment provider is integrated.
