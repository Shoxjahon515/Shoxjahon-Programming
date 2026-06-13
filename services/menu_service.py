# services/menu_service.py — Returns only dishes with sufficient stock
from database import get_inventory_db

async def get_available_menu():
    """
    Returns meals from inventory.db whose ALL ingredients are sufficiently stocked.
    """
    db = await get_inventory_db()

    cursor = await db.execute("SELECT id, name, price FROM meals")
    meals = [dict(row) for row in await cursor.fetchall()]

    cursor = await db.execute("SELECT meal_id, ingredient_keyword, quantity_needed FROM recipes")
    recipe_rows = await cursor.fetchall()

    # Group requirements by meal_id
    requirements: dict[int, list] = {}
    for r in recipe_rows:
        mid = r["meal_id"]
        if mid not in requirements:
            requirements[mid] = []
        requirements[mid].append((r["ingredient_keyword"], r["quantity_needed"]))

    cursor = await db.execute("SELECT item_keyword, quantity FROM stock")
    stock = {row["item_keyword"]: row["quantity"] for row in await cursor.fetchall()}

    available = []
    for meal in meals:
        mid = meal["id"]
        if mid in requirements:
            if all(stock.get(ing, 0) >= needed for ing, needed in requirements[mid]):
                available.append(meal)
        else:
            available.append(meal)   # no recipe → always available

    await db.close()
    return available
