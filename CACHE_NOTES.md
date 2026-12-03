# Cache notes

## What is cached today

Exactly one thing: the **anonymous** `GET /recipes` list.

- Key: `recipes:anonymous-list` (`ANON_LIST_CACHE_KEY` in `app/routes/recipes.py`).
- Stored value: a list of plain dicts (not ORM objects).
- Lifetime: `CACHE_DEFAULT_TIMEOUT` (60 s), or until a write clears it.
- Backend: `SimpleCache` in dev and prod (in-process memory, per worker);
  `NullCache` in tests so nothing carries over between tests.

A request is "anonymous" only when it has no `Authorization` header.

## Invalidation

A successful `POST /recipes`, `PATCH /recipes/<id>` or `DELETE /recipes/<id>`
deletes the key **after** the database commit. Rejected writes (400, 401, 403,
404, 409) do not touch the cache. The one that matters most is `PATCH` with
`is_public`: without invalidation, a recipe made private stayed visible to
anonymous visitors until the entry expired.

## Never cache these

| Endpoint | Why |
|---|---|
| `POST /register` | A write. Returns the new account. |
| `POST /login` | Returns a JWT. A cached response would hand one user's token to another. |
| `GET /me` | Per-user account data, and its answer depends on the user still existing. |
| `GET /recipes` **with** an `Authorization` header | Owners and admins also see private recipes, so the answer differs per viewer. A shared entry would leak private recipes. |
| `GET /recipes/<id>` | Visibility depends on who asks (a private recipe is a 404 for others). It is a primary-key lookup, so there is little to gain. |
| `POST /recipes`, `PATCH /recipes/<id>`, `DELETE /recipes/<id>` | Writes. Their job is to invalidate, not to be served from cache. |

Safe to cache if ever needed: `GET /` (static message).

## Rules for adding a cache entry later

1. If the response differs by viewer, either do not cache it or put the viewer
   in the key (and prove a private recipe cannot leak with a test).
2. Never cache anything containing a token, a password hash or other secret.
3. Every write that can change a cached answer must clear that key, after commit.
4. `SimpleCache` is per process. With several workers, move to a shared backend
   (for example Redis) before relying on invalidation.
