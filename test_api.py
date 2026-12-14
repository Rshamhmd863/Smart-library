"""Quick end-to-end test of every endpoint the frontend calls."""
import os, tempfile
os.environ["DATABASE_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
from app import app

c = app.test_client()
def ok(r, code=200):
    assert r.status_code == code, (r.status_code, r.get_json())
    return r.get_json()

assert ok(c.get("/api/health"))["status"] == "ok"
assert len(ok(c.get("/api/books"))["books"]) == 20
assert len(ok(c.get("/api/books?category=ai"))["books"]) == 0
assert len(ok(c.get("/api/books?category=artificial-intelligence"))["books"]) == 3

# register / login
d = ok(c.post("/api/auth/register", json={"name": "Rasha", "email": "Rasha@Test.com", "password": "12345678"}), 201)
H = {"Authorization": "Bearer " + d["token"]}
ok(c.post("/api/auth/register", json={"name": "x", "email": "rasha@test.com", "password": "12345678"}), 409)
ok(c.post("/api/auth/register", json={"name": "x", "email": "a@b.com", "password": "123"}), 400)
ok(c.post("/api/auth/login", json={"email": "rasha@test.com", "password": "wrong"}), 401)
d2 = ok(c.post("/api/auth/login", json={"email": "rasha@test.com", "password": "12345678"}))
assert d2["user"]["email"] == "rasha@test.com"

# auth required
ok(c.get("/api/me"), 401)
ok(c.get("/api/me", headers={"Authorization": "Bearer junk"}), 401)

# account
assert ok(c.get("/api/me", headers=H))["user"]["name"] == "Rasha"
u = ok(c.put("/api/me", headers=H, json={"name": "Rasha A", "email": "rasha@test.com", "phone": "0100"}))["user"]
assert u["phone"] == "0100" and u["name"] == "Rasha A"

# my books + payments
assert ok(c.get("/api/me/books", headers=H))["books"] == []
ok(c.post("/api/me/books", headers=H, json={"book_id": 1}), 201)
ok(c.post("/api/me/books", headers=H, json={"book_id": 1}), 200)  # no duplicate / duplicate payment
ok(c.post("/api/me/books", headers=H, json={"book_id": 5}), 201)
ok(c.post("/api/me/books", headers=H, json={"book_id": 999}), 404)
assert len(ok(c.get("/api/me/books", headers=H))["books"]) == 2
p = ok(c.get("/api/me/payments", headers=H))["payments"]
assert len(p) == 2 and p[0]["status"] == "completed", p

# favorites
fav = ok(c.post("/api/me/favorites", headers=H, json={"book_id": 1}))["book"]
assert fav["id"] == 1
ok(c.post("/api/me/favorites", headers=H, json={"book_id": 1}))
assert len(ok(c.get("/api/me/favorites", headers=H))["books"]) == 1
ok(c.delete("/api/me/favorites/1", headers=H))
assert ok(c.get("/api/me/favorites", headers=H))["books"] == []
ok(c.delete("/api/me/books/1", headers=H))
assert len(ok(c.get("/api/me/books", headers=H))["books"]) == 1

# a second user can't see the first user's data
d3 = ok(c.post("/api/auth/register", json={"name": "B", "email": "b@test.com", "password": "12345678"}), 201)
H2 = {"Authorization": "Bearer " + d3["token"]}
assert ok(c.get("/api/me/books", headers=H2))["books"] == []
assert ok(c.get("/api/me/payments", headers=H2))["payments"] == []
r = c.options("/api/me", headers={"Origin": "http://localhost:5500"})
assert r.status_code in (200, 204) and "Authorization" in r.headers["Access-Control-Allow-Headers"]
print("ALL TESTS PASSED")
