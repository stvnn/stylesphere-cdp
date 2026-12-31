"""Categories, products and stores (reference data, no personal data)."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .util import cents, money

# category -> subcategory -> subsubcategory -> (product type, price low, price high)
TAXONOMY: dict[str, dict[str, dict[str, tuple[str, int, int]]]] = {
    "Women": {
        "Dresses": {"Casual Dresses": ("apparel", 49, 129), "Evening Dresses": ("apparel", 99, 289)},
        "Tops": {"T-Shirts": ("apparel", 19, 59), "Blouses": ("apparel", 39, 109), "Knitwear": ("apparel", 59, 159)},
        "Bottoms": {"Jeans": ("apparel", 59, 139), "Skirts": ("apparel", 39, 119), "Trousers": ("apparel", 59, 149)},
        "Outerwear": {"Coats": ("apparel", 149, 399), "Jackets": ("apparel", 99, 299)},
    },
    "Men": {
        "Tops": {"T-Shirts": ("apparel", 19, 59), "Shirts": ("apparel", 39, 119), "Knitwear": ("apparel", 59, 169)},
        "Bottoms": {"Jeans": ("apparel", 59, 149), "Trousers": ("apparel", 59, 159), "Shorts": ("apparel", 29, 79)},
        "Outerwear": {"Coats": ("apparel", 159, 429), "Jackets": ("apparel", 109, 319)},
    },
    "Shoes": {
        "Sneakers": {"Low-top Sneakers": ("footwear", 69, 169), "High-top Sneakers": ("footwear", 79, 189)},
        "Boots": {"Ankle Boots": ("footwear", 99, 249), "Winter Boots": ("footwear", 119, 279)},
        "Formal": {"Loafers": ("footwear", 99, 229), "Heels": ("footwear", 89, 219)},
    },
    "Accessories": {
        "Bags": {"Tote Bags": ("accessory", 49, 189), "Backpacks": ("accessory", 59, 179)},
        "Scarves and Belts": {"Scarves": ("accessory", 19, 79), "Belts": ("accessory", 25, 89)},
        "Jewelry": {"Necklaces": ("accessory", 29, 149), "Watches": ("accessory", 79, 299)},
    },
}

CATEGORIES = list(TAXONOMY)
COLORS = ["Black", "White", "Navy", "Beige", "Grey", "Olive", "Burgundy", "Camel", "Denim", "Sage"]
STYLES = ["Classic", "Slim", "Relaxed", "Essential", "Urban", "Heritage", "Modern", "Soft", "Studio", "Alpine"]

# city, canton, postal code, weight for customer residence
CITIES = [
    ("Geneve", "GE", "1201", 18), ("Lausanne", "VD", "1003", 12), ("Zurich", "ZH", "8001", 14),
    ("Bern", "BE", "3011", 8), ("Basel", "BS", "4051", 8), ("Fribourg", "FR", "1700", 5),
    ("Neuchatel", "NE", "2000", 4), ("Sion", "VS", "1950", 4), ("Lugano", "TI", "6900", 4),
    ("Lucerne", "LU", "6003", 5), ("Winterthur", "ZH", "8400", 4), ("Carouge", "GE", "1227", 4),
    ("Montreux", "VD", "1820", 3), ("Biel", "BE", "2502", 3),
]
CITY_ACCENTS = {"Geneve": "Genève", "Zurich": "Zürich", "Neuchatel": "Neuchâtel"}
STORE_CITIES = ["Geneve", "Lausanne", "Zurich", "Bern", "Basel", "Fribourg", "Neuchatel", "Lugano"]


SINGULAR = {
    "Dresses": "Dress", "Shirts": "Shirt", "T-Shirts": "T-Shirt", "Blouses": "Blouse", "Skirts": "Skirt",
    "Coats": "Coat", "Jackets": "Jacket", "Sneakers": "Sneaker", "Boots": "Boot", "Loafers": "Loafer",
    "Heels": "Heel", "Bags": "Bag", "Backpacks": "Backpack", "Scarves": "Scarf", "Belts": "Belt",
    "Necklaces": "Necklace", "Watches": "Watch",
}


def singular(leaf: str) -> str:
    head, _, last = leaf.rpartition(" ")
    return (head + " " if head else "") + SINGULAR.get(last, last)


def city_label(name: str) -> str:
    return CITY_ACCENTS.get(name, name)


@dataclass
class Product:
    product_id: str
    category: str
    normal_cents: int
    promo_cents: int | None


def build_categories() -> list[dict]:
    rows = []
    n = 0
    for cat, subs in TAXONOMY.items():
        for sub, leaves in subs.items():
            for leaf in leaves:
                n += 1
                rows.append(
                    {"category_id": f"CAT{n:03d}", "category": cat, "subcategory": sub, "subsubcategory": leaf}
                )
    return rows


def build_products(rng: random.Random, gen: dict) -> tuple[list[dict], list[Product]]:
    per_leaf = int(gen["catalog"]["products_per_leaf"])
    promo_share = float(gen["catalog"]["promo_share"])
    rows: list[dict] = []
    products: list[Product] = []
    n = 0
    for cat, subs in TAXONOMY.items():
        for sub, leaves in subs.items():
            for leaf, (ptype, lo, hi) in leaves.items():
                for _ in range(per_leaf):
                    n += 1
                    color = rng.choice(COLORS)
                    style = rng.choice(STYLES)
                    normal = cents(rng.randint(lo, hi) - 0.10)
                    promo = None
                    if rng.random() < promo_share:
                        promo = int(round(normal * rng.choice((0.7, 0.8, 0.9)) / 100.0)) * 100 - 10
                    pid = f"P{n:05d}"
                    rows.append(
                        {
                            "product_id": pid,
                            "sku": f"{cat[:3].upper()}-{leaf[:3].upper()}-{n:04d}-{color[:3].upper()}",
                            "product_name": f"{style} {singular(leaf)}",
                            "product_type": ptype,
                            "normal_price": money(normal),
                            "promo_price": money(promo) if promo else None,
                            "color": color,
                            "category": cat,
                            "subcategory": sub,
                            "subsubcategory": leaf,
                        }
                    )
                    products.append(Product(pid, cat, normal, promo))
    return rows, products


def build_stores(fake) -> list[dict]:
    rows = [
        {
            "store_id": "S00", "store_name": "StyleSphere Online", "store_type": "online",
            "address_line1": None, "address_line2": None, "city": None, "canton": None,
            "postal_code": None, "country": "CH",
        }
    ]
    by_city = {c[0]: c for c in CITIES}
    for i, city in enumerate(STORE_CITIES, start=1):
        _, canton, plz, _w = by_city[city]
        rows.append(
            {
                "store_id": f"S{i:02d}",
                "store_name": f"StyleSphere {city_label(city)}",
                "store_type": "physical",
                "address_line1": f"{fake.street_name()} {fake.building_number()}",
                "address_line2": "Rez-de-chaussee" if i % 3 == 0 else None,
                "city": city_label(city),
                "canton": canton,
                "postal_code": plz,
                "country": "CH",
            }
        )
    return rows
