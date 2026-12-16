import asyncio
import json
from time import perf_counter
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from argon2 import PasswordHasher

from load import connect, counts, load


def expect(value, expected):
    if value != expected:
        raise AssertionError(f"{value!r} != {expected!r}")


def call(path, status=200, body=None, token=None, method=None, measure=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(
        "http://127.0.0.1:8000/api/v1" + path,
        None if body is None else json.dumps(body).encode(),
        headers,
        method=method,
    )
    start = perf_counter()
    try:
        response = urlopen(req, timeout=15)
    except HTTPError as exc:
        response = exc
    with response:
        data = response.read()
        if measure:
            print(measure, round(1000 * (perf_counter() - start), 1), "ms")
        if response.status != status:
            raise AssertionError((path, response.status, data[:300]))
        return json.loads(data) if data else None


def login(user):
    return call("/auth/login", body={"login": user, "password": "Boundary67!"})["access_token"]


async def folders(db):
    reader = login("reader67")
    author = login("author67")
    items = call("/folders", token=reader)["items"]
    ids = {item["name"]: item["id"] for item in items}
    expect(len(items), 50)
    call("/folders", 201, {"name": "Папка 50"}, reader)
    call("/folders", 422, {"name": "Папка 51"}, reader)
    call("/folders", 201, {"name": "Моя"}, author)
    expect(len(call("/folders", token=author)["items"]), 2)
    regular = "/folders/" + str(ids["Папка 1"])
    for name, limit in [("Папка 1", 100), ("Избранное", 1000)]:
        path = f"/folders/{ids[name]}/recipes"
        call(path + "/1000", 204, token=reader, method="POST")
        call(path + "/1001", 422, token=reader, method="POST")
        expect(call(path, token=reader)["total"], limit)
        actual = await db.fetch(
            "SELECT recipe_id FROM folder_recipes WHERE folder_id=$1", ids[name]
        )
        expect({row[0] for row in actual}, set(range(1, limit)) | {1000})
    expect((await counts(db))["folders"], 50)
    for n in (0, 1, 149, 150, 151):
        call(
            regular,
            200 if 1 <= n <= 150 else 422,
            {"name": "x" * n},
            reader,
            "PATCH",
            "NF_Perf_8" if n == 150 else None,
        )
    call(regular + "/recipes/1", 204, token=reader, method="DELETE", measure="NF_Perf_9")
    expect(call(regular + "/recipes", token=reader)["total"], 99)
    fav = f"/folders/{ids['Избранное']}/recipes"
    expect(call(fav, token=reader)["total"], 1000)
    call("/recipes/1", 204, token=author, method="DELETE")
    expect(call(fav, token=reader)["total"], 999)
    call("/recipes/1", 404)
    print("folders, independent membership, author deletion OK")


async def accounts(db):
    for n in (2, 3, 4, 31, 32, 33):
        call(
            "/auth/register",
            201 if 3 <= n <= 32 else 422,
            {"login": "a" * n, "password": "Boundary67!"},
        )
    for n in (7, 8, 9, 63, 64, 65):
        call(
            "/auth/register",
            201 if 8 <= n <= 64 else 422,
            {"login": f"user{n}", "password": "A1!" + "x" * (n - 3)},
        )
    for pwd in ("пароль123", "abc def1"):
        call("/auth/register", 422, {"login": "badpwd", "password": pwd})
    call("/auth/register", 409, {"login": "reader67", "password": "Boundary67!"})
    call("/auth/login", 401, {"login": "reader67", "password": "WrongPwd1!"})
    hashed = await db.fetchval("SELECT password_hash FROM users WHERE login='aaa'")
    expect(PasswordHasher().verify(hashed, "Boundary67!"), True)
    print("login, password, hash OK")


async def recipes(db):
    token = login("author67")

    async def ids(table):
        return [row[0] for row in await db.fetch(f"SELECT id FROM {table} ORDER BY id LIMIT 31")]

    ingredients = await ids("ingredients")
    tags = await ids("diet_tags")
    categories = await ids("dish_categories")
    expect((len(tags), len(categories), len(await ids("cuisines"))), (5, 6, 20))

    def steps(n):
        return [{"step_no": i + 1, "description": "mix"} for i in range(n)]

    base = dict(
        title="Суп",
        ingredients=ingredients[:1],
        cook_time_range_id=(await ids("cook_time_ranges"))[0],
        servings=1,
        recipe_steps=steps(1),
    )
    rid = call("/recipes", 201, base, token)["id"]
    path = f"/recipes/{rid}"
    expect(len(call("/users/me/recipes", token=token)["items"]), 3)
    call(path, 200, {**base, "title": "Обновлённый суп"}, token, "PUT")
    expect(call(path)["title"], "Обновлённый суп")
    for key in ["cuisine_id", "cook_time_range_id"]:
        call("/recipes", 422, {**base, key: 999999}, token)
    call("/recipes", 422, {**base, "diet_tags": [999999]}, token)
    call("/recipes", 422, {**base, "cook_time_range_id": [1, 2]}, token)
    for key, values, build, low, high in [
        ("title", [2, 3, 4, 149, 150, 151], lambda n: "Б" * n, 3, 150),
        ("ingredients", [0, 1, 2, 29, 30, 31], lambda n: ingredients[:n], 1, 30),
        ("recipe_steps", [0, 1, 2, 49, 50, 51], steps, 1, 50),
        (
            "recipe_steps",
            [0, 1, 2, 4999, 5000, 5001],
            lambda n: [{"step_no": 1, "description": "a" * n}],
            1,
            5000,
        ),
        ("servings", [0, 1, 2, 1.5, 999, 1000, 1001], int, 1, 1000),
        ("dish_categories", [1, 2, 3], lambda n: categories[:n], 0, 2),
        ("diet_tags", [4, 5, 6], lambda n: (tags + [max(tags) + 1])[:n], 0, 5),
    ]:
        for n in values:
            valid = low <= n <= high and isinstance(n, int)
            body = {**base, key: build(n) if isinstance(n, int) else n}
            call(path, 200 if valid else 422, body, token, "PUT")
            result = call("/recipes", 201 if valid else 422, body, token)
            if valid:
                call("/recipes/" + str(result["id"]), 204, token=token, method="DELETE")
    for selected in [tags[:1], []]:
        call("/users/me/preferences", 200, {"diet_tags": selected}, token, "PUT")
        expect(call("/users/me", token=token)["diet_tags"], selected)
    print("recipe create/update, preferences OK")


async def catalog(db):
    for size in [9, 10, 11]:
        await load(f"feed{size}")
        page = call("/feed")
        items = page["items"]
        expect(len(items), min(size, 10))
        if size > 10:
            items += call("/feed?" + urlencode({"cursor": page["next_cursor"]}))["items"]
        expect(len({item["id"] for item in items}), size)
    await load("perf")

    def dictionary(name):
        return call("/dictionaries/" + name)["items"]

    cuisines = dictionary("cuisines")
    print("longest cuisine", max(cuisines, key=lambda x: len(x["name"]))["name"])
    for n in (2, 3, 4):
        call(
            "/recipes?" + urlencode([("cuisines", x["id"]) for x in cuisines[:n]]),
            422 if n == 4 else 200,
        )
    categories = dictionary("dish-categories")
    expect(
        call("/recipes?" + urlencode([("dish_categories", x["id"]) for x in categories]))["total"],
        10000,
    )
    reference = call("/dictionaries/ingredients?" + urlencode({"q": "томат"}))["items"]
    if not reference:
        raise AssertionError("Missing tomato seed")
    for term in ["томат", "ТОМАТ", "томаты"]:
        matches = call("/dictionaries/ingredients?" + urlencode({"q": term}))["items"]
        expect(matches, reference)
        print(term, len(matches))
    detail = call("/recipes/2")
    for key in ("meal_type_id", "cuisine_id", "cook_time_range_id", "dish_categories", "diet_tags"):
        if not detail[key]:
            raise AssertionError(key)
    expect(
        (
            len(detail["ingredients"]),
            len(detail["recipe_steps"]),
            len(detail["recipe_steps"][-1]["description"]),
        ),
        (30, 50, 5000),
    )
    expect(call("/recipes?" + urlencode({"q": "Суп-test 2!"}))["total"], 0)
    for term, total in [("неттакого", 0), ("Дубль", 2), ("Тройка", 3), ("Квартет", 4), ("", 10000)]:
        result = call("/recipes?" + urlencode({"q": term}))
        expect((result["total"], len(result["items"])), (total, min(total, 3)))
    expect(len(call("/recipes?" + urlencode({"q": "Квартет", "page": 2}))["items"]), 1)
    for n in (2, 3, 4, 149, 150, 151):
        call("/recipes?q=" + "q" * n, 200 if 3 <= n <= 150 else 422)
    for i, table in enumerate(
        ["ingredients", "cook_time_ranges", "cuisines", "diet_tags", "dish_categories"], 2
    ):
        key = "cook_time_range_id" if i == 3 else table
        first = await db.fetchval(f"SELECT min(id) FROM {table}")
        call(f"/recipes?{key}={first}", measure=f"NF_Perf_{i}")
    call("/dictionaries/ingredients", measure="NF_Perf_1")
    call("/recipes?" + urlencode({"q": "Блюдо"}), measure="NF_Perf_7")
    call("/recipes/2", measure="NF_Perf_10")
    print("feed, pagination, search OK")


async def main():
    db = await connect()
    try:
        await load("reset")
        await load("empty")
        expect(call("/recipes")["total"], 0)
        await catalog(db)
        await load("limits")
        await folders(db)
        await accounts(db)
        await recipes(db)
        await load("limits")
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())
