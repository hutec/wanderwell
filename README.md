# Wanderwell

Wanderwell is a tool for exploring your spatial activities. The name is inspired
by [Aloha Wanderwell](https://en.wikipedia.org/wiki/Aloha_Wanderwell), a
Canadian explorer, author, filmmaker, and aviator.

This repository is the consolidation of a bunch of tools that I have written in
the past with similar intents.

## Environment Variables

The backend accepts the following environment variables. Docker Compose supplies
`DATABASE_PATH`, `SERVER_PORT`, and `TILE_CACHE_URL` automatically; see the
local and production sections below for the URL settings. `RASTER_TILE_TOKEN`
is used by the Compose style-bundle job rather than the backend.

| Variable | Required | Description |
|---|---|---|
| `STRAVA_CLIENT_ID` | Yes | Strava API client ID |
| `STRAVA_CLIENT_SECRET` | Yes | Strava API client secret |
| `REDIRECT_URI` | Yes | OAuth redirect URI |
| `WEBHOOK_URI` | Yes | Strava webhook callback URL |
| `VERIFY_TOKEN` | Yes | Token for webhook verification |
| `DATABASE_PATH` | Yes | PostgreSQL connection string |
| `SERVER_PORT` | Yes | Backend listen address (e.g., `:3000`) |
| `FRONTEND_URL` | Yes | Frontend URL for CORS |
| `SESSION_SECRET` | Yes | Secret used to sign session cookies |
| `TILE_CACHE_URL` | No | URL of the tile cache proxy for invalidation |
| `ADMIN_USER_ID` | No | Strava user ID for admin access (required for `/update` endpoint) |
| `RASTER_TILE_TOKEN` | Yes, when using raster explorer tiles | Existing database-backed user token used by `RequireTokenAuth` for the style-bundle job |

## Production deployment

Set `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, `VERIFY_TOKEN`,
`POSTGRES_PASSWORD`, `SESSION_SECRET`, and `RASTER_TILE_TOKEN` in the root
`.env` file. Set `ADMIN_USER_ID` as well if admin access is needed. Also set:

| Variable | Description |
|---|---|
| `PUBLIC_HOST` | Public hostname without a scheme or path, e.g. `wanderwell.example.com` |
| `ACME_EMAIL` | Email address for the Let's Encrypt account |

The production Compose override derives `FRONTEND_URL`, `REDIRECT_URI`, and
`WEBHOOK_URI` from `PUBLIC_HOST`, and builds the frontend with the same-origin
paths `/api` and `/vector`. These production values take precedence over the
corresponding local URL settings. Register the resulting OAuth callback with
Strava and rebuild the frontend if its build settings change.

From the repository root, start the production stack with:

```sh
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

## Local Compose deployment

The base Compose file defaults to these URLs, which can be overridden in `.env`
for a different local setup:

| Variable | Default |
|---|---|
| `FRONTEND_URL` | `http://localhost:8080` |
| `REDIRECT_URI` | `http://localhost:3000/user_token_exchange` |
| `WEBHOOK_URI` | `http://localhost:3000/webhook` |
| `PUBLIC_API_URL` | `http://localhost:3000` |
| `PUBLIC_TILE_SERVER_URL` | `http://localhost:3001/vector` |

The frontend URLs are build-time settings; rebuild the frontend after changing
them. A Strava webhook needs a publicly reachable callback, so the localhost
default is not suitable for registering or receiving webhook events. The local
stack exposes services directly and does not provide production's Traefik tile
authentication.


## Setup

### Setup Strava Callback

Wanderwell uses Strava webhook subscriptions to get notified of new or updated
activities. You can see it as a "push" version of the Strava API. More details
in the [Strava API documentation](https://developers.strava.com/docs/webhooks/).

To register a callback, you can use the following `curl` command. Make sure to
use the same client ID, secret, and verification token as the backend. For
production, the callback is derived from `PUBLIC_HOST`. For local testing,
use a publicly reachable callback instead of the localhost default:

> [!NOTE]
> The backend server must be running and accessible at the specified
> `callback_url` for the registration to succeed. The Strava API will send a
> verification request to the `callback_url` during the registration process, and
> it must respond correctly to confirm the subscription.

> [!NOTE]
> Only one callback can be registered at a time.

```sh
set -o allexport
source .env
set +o allexport

curl -X POST https://www.strava.com/api/v3/push_subscriptions \
   -F client_id=$STRAVA_CLIENT_ID \
   -F client_secret=$STRAVA_CLIENT_SECRET \
   -F callback_url="https://${PUBLIC_HOST}/api/webhook" \
   -F verify_token=$VERIFY_TOKEN
```

To view the registered callback, you can use the following `curl` command:

```sh
set -o allexport
source .env
set +o allexport

curl -G https://www.strava.com/api/v3/push_subscriptions \
  -d client_id=$STRAVA_CLIENT_ID \
  -d client_secret=$STRAVA_CLIENT_SECRET
```

## Raster TileServer GL styles

TileServer GL loads styles from files at startup. The `tileserver-style-bundle`
Compose job fetches an internally-authenticated, generated bundle from the
backend and writes it to the `tileserver-data` volume before
`raster-tileserver` starts. The backend generates `explorer-<athlete-id>` and
`routes-<athlete-id>` styles for every athlete currently in the database.

Set `RASTER_TILE_TOKEN` in `.env` to a valid `user_token.token` value. The
bundle job authenticates with the existing `RequireTokenAuth` middleware. To
include athletes added since the last startup, recreate the one-shot bundle job
and raster server:

```sh
docker compose up --force-recreate tileserver-style-bundle raster-tileserver
```

The resulting raster endpoints are:

```text
/styles/explorer-<athlete-id>/512/{z}/{x}/{y}.png
/styles/routes-<athlete-id>/512/{z}/{x}/{y}.png
```

## Dev

### Connect to the database

```sh
docker compose exec postgis psql -U postgres -d wanderwell
```
