from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MenuItem


DEFAULT_MENU = [
    {"name": "Regular Chai", "category": "Chai", "price": 20, "aliases": "chai,regular tea"},
    {"name": "Ginger Chai", "category": "Chai", "price": 25, "aliases": "ginger chai,adrak chai"},
    {"name": "Masala Chai", "category": "Chai", "price": 30, "aliases": "masala chai"},
    {"name": "Elaichi Chai", "category": "Chai", "price": 25, "aliases": "elaichi chai"},
    {"name": "Plain Maggi", "category": "Maggi", "price": 50, "aliases": "maggi,plain maggi"},
    {"name": "Cheese Maggi", "category": "Maggi", "price": 60, "aliases": "cheese maggi"},
    {"name": "Vegetable Maggi", "category": "Maggi", "price": 70, "aliases": "veg maggi,vegetable maggi"},
    {"name": "Bun Omelette", "category": "Bun Omelette", "price": 60, "aliases": "bun omelette,bun omlet,bun omelet"},
    {"name": "Cheese Bun Omelette", "category": "Bun Omelette", "price": 80, "aliases": "cheese bun omelette"},
    {"name": "Orange Juice", "category": "Juices", "price": 70, "aliases": "orange juice"},
    {"name": "Watermelon Juice", "category": "Juices", "price": 70, "aliases": "watermelon juice"},
    {"name": "Mixed Fruit Juice", "category": "Juices", "price": 90, "aliases": "mixed fruit juice,mix fruit juice"},
    {"name": "Aloo Paratha", "category": "Parathas", "price": 80, "aliases": "aloo paratha"},
    {"name": "Paneer Paratha", "category": "Parathas", "price": 100, "aliases": "paneer paratha"},
    {"name": "Cheese Paratha", "category": "Parathas", "price": 100, "aliases": "cheese paratha"},
]


def seed_menu(db: Session) -> None:
    existing_items = {item.name: item for item in db.scalars(select(MenuItem))}

    for item in existing_items.values():
        item.is_available = False

    for idx, item in enumerate(DEFAULT_MENU, start=1):
        menu_item = existing_items.get(item["name"])
        if menu_item:
            menu_item.category = item["category"]
            menu_item.price = item["price"]
            menu_item.aliases = item["aliases"]
            menu_item.display_order = idx
            menu_item.is_available = True
        else:
            db.add(
                MenuItem(
                    name=item["name"],
                    category=item["category"],
                    price=item["price"],
                    aliases=item["aliases"],
                    display_order=idx,
                    is_available=True,
                )
            )

    db.commit()
