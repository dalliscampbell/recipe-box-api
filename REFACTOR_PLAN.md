## Acceptance list

- POST /register with new username + password → 201, JSON {id, username, role: "user"}
- POST /register with existing username → 409, JSON {"error": "username already exists"} (from code)
- POST /login with valid username + password → 200, JSON {id, username, role, token}
- POST /login with wrong password OR unknown username → 401, same JSON {"error": "invalid credentials"} for both
- PATCH /recipes/<id> with no token → 401, {"error": "missing or invalid authorization header"}
- PATCH /recipes/<id> with a valid token for a non-owner → 403, {"error": "you do not have permission to modify this recipe"}
- PATCH /recipes/<id> with a valid token for the owner, or for an admin → 200, JSON of the updated recipe
- DELETE /recipes/<id> with the owner's or admin's token → 204, empty body (from code)
- GET / → 200, JSON {"message": "Recipe Box API", "recipes": "/recipes"}
- GET /recipes with no token → 200, JSON list of recipes (current behavior includes private ones: known bug, see Known issues)
- GET /recipes/<id> for an existing recipe → 200, JSON of that recipe (id, title, ingredients, instructions, is_public)
- GET /recipes/<id> for an unknown id → 404, JSON {"error": "recipe not found"}
- POST /recipes with no token → 401, JSON {"error": "missing or invalid authorization header"}
- POST /recipes with a valid token and title + ingredients → 201, JSON of the new recipe (owned by the token's user)
- POST /recipes with a valid token but missing title or ingredients → 400, JSON {"error": "title and ingredients are required"}
- POST /recipes with a valid token and a title that already exists → 409, JSON {"error": "a recipe with that title already exists"}
## Target package layout (conceptual)

app/
  __init__.py   (creates the Flask app and registers the pieces below)
  auth/
  recipes/
  db/
  config/

### auth/
- /register and /login routes, plus JWT creation and the token-checking decorator (`token_required`)
- Password hashing and verification (`hash_password`, `verify_password`), once they are actually used

### recipes/
- All /recipes routes (list, get, create, update, delete) and the serializer (`recipe_to_dict`)
- The ownership/admin check, written once and shared by update and delete

### db/
- Opening the SQLite connection per request and closing it on teardown (`get_db`, `close_db`)
- Schema and seed scripts (`init_db.py`)

### config/
- Loading `.env`, reading `JWT_SECRET`, and the `DATABASE` path
- Debug and environment settings, so `debug=True` is controlled in one place


Total responsibilities in app.py: 10
Total acceptance-list items: 16