"""Seed database with sample categories, products, and test users.

Usage:
    cd web-app/backend
    python -m seed.seed_data

Or from project root:
    python web-app/seed/seed_data.py
"""

import asyncio
import random
import sys
import uuid
from decimal import Decimal
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory, engine
from app.core.security import hash_password
from app.models.product import Category, Product
from app.models.user import User

CATEGORIES = [
    {"name": "Electronics", "slug": "electronics", "children": [
        {"name": "Smartphones", "slug": "smartphones"},
        {"name": "Laptops", "slug": "laptops"},
        {"name": "Audio", "slug": "audio"},
        {"name": "Tablets", "slug": "tablets"},
    ]},
    {"name": "Clothing", "slug": "clothing", "children": [
        {"name": "Men's Fashion", "slug": "mens-fashion"},
        {"name": "Women's Fashion", "slug": "womens-fashion"},
        {"name": "Shoes", "slug": "shoes"},
    ]},
    {"name": "Home & Kitchen", "slug": "home-kitchen", "children": [
        {"name": "Furniture", "slug": "furniture"},
        {"name": "Kitchen Appliances", "slug": "kitchen-appliances"},
    ]},
    {"name": "Books", "slug": "books"},
    {"name": "Sports & Outdoors", "slug": "sports-outdoors"},
]

PRODUCTS_BY_CATEGORY = {
    "smartphones": [
        ("iPhone 15 Pro Max 256GB", "Latest Apple flagship with A17 Pro chip, titanium design", 1199.00),
        ("Samsung Galaxy S24 Ultra", "Premium Android with S Pen, 200MP camera, Snapdragon 8 Gen 3", 1099.00),
        ("Google Pixel 8 Pro", "Best camera phone with Tensor G3, 7 years of updates", 899.00),
        ("OnePlus 12", "Flagship killer with Snapdragon 8 Gen 3, 100W charging", 699.00),
        ("Xiaomi 14 Pro", "Premium camera system co-engineered with Leica", 599.00),
    ],
    "laptops": [
        ("MacBook Pro 14 M3 Pro", "Apple Silicon powerhouse for professionals", 1999.00),
        ("ThinkPad X1 Carbon Gen 11", "Ultra-light business laptop, 14-inch 2.8K OLED", 1449.00),
        ("Dell XPS 15", "Stunning InfinityEdge display, Intel Core i7-13700H", 1299.00),
        ("ASUS ROG Zephyrus G14", "Compact gaming laptop with RTX 4060, AMD Ryzen 9", 1399.00),
        ("HP Spectre x360 16", "Convertible 2-in-1 with OLED touchscreen", 1249.00),
    ],
    "audio": [
        ("Sony WH-1000XM5", "Industry-leading noise cancelling headphones", 349.00),
        ("AirPods Pro 2nd Gen", "Active noise cancelling with USB-C, spatial audio", 249.00),
        ("Bose QuietComfort Ultra", "Premium wireless noise cancelling earbuds", 299.00),
        ("JBL Charge 5", "Portable Bluetooth speaker with 20-hour battery", 149.00),
        ("Sennheiser HD 660S2", "Open-back audiophile headphones", 499.00),
    ],
    "tablets": [
        ("iPad Air M2", "Versatile tablet with M2 chip, 11-inch Liquid Retina", 599.00),
        ("Samsung Galaxy Tab S9", "Premium Android tablet with AMOLED display", 799.00),
        ("iPad Mini 6th Gen", "Compact tablet with A15 Bionic chip", 499.00),
    ],
    "mens-fashion": [
        ("Classic Fit Oxford Shirt", "100% cotton, button-down collar, timeless style", 49.00),
        ("Slim Fit Chino Pants", "Stretch cotton blend, versatile everyday wear", 59.00),
        ("Leather Bomber Jacket", "Genuine leather, quilted lining, zip closure", 199.00),
        ("Merino Wool Sweater", "Fine gauge knit, crew neck, machine washable", 89.00),
        ("Tailored Suit - Navy", "Two-button, notch lapel, Italian wool blend", 399.00),
    ],
    "womens-fashion": [
        ("Silk Wrap Dress", "Elegant midi length, adjustable waist tie", 129.00),
        ("High-Waist Wide Leg Jeans", "Premium denim, flattering silhouette", 79.00),
        ("Cashmere Turtleneck", "Luxury cashmere, relaxed fit, multiple colors", 149.00),
        ("Trench Coat - Beige", "Double-breasted, water-resistant, belted waist", 189.00),
        ("Athletic Leggings", "High-waist, moisture-wicking, squat-proof", 65.00),
    ],
    "shoes": [
        ("Nike Air Max 90", "Iconic design, visible Air unit, everyday comfort", 129.00),
        ("Adidas Ultraboost 23", "Responsive Boost midsole, Primeknit upper", 189.00),
        ("Dr. Martens 1460 Boots", "Classic 8-eye boots, air-cushion sole", 169.00),
        ("New Balance 550", "Retro basketball style, leather upper", 109.00),
        ("Birkenstock Arizona", "Classic two-strap sandal, contoured cork footbed", 99.00),
    ],
    "furniture": [
        ("Ergonomic Office Chair", "Adjustable lumbar support, mesh back, armrests", 449.00),
        ("Standing Desk - Electric", "Dual motor, memory presets, 60x30 inch top", 549.00),
        ("Mid-Century Modern Sofa", "Tufted cushions, solid wood legs, linen fabric", 899.00),
        ("Bookshelf - 5 Tier", "Industrial style, solid wood shelves, metal frame", 199.00),
        ("Queen Platform Bed Frame", "Upholstered headboard, no box spring needed", 349.00),
    ],
    "kitchen-appliances": [
        ("Ninja Foodi Air Fryer", "6-in-1 functionality, 8-quart capacity", 149.00),
        ("KitchenAid Stand Mixer", "5-quart, 10 speeds, tilt-head design", 349.00),
        ("Breville Barista Express", "Built-in grinder, steam wand, espresso machine", 699.00),
        ("Instant Pot Duo Plus", "9-in-1 pressure cooker, 6-quart", 89.00),
        ("Vitamix Professional Blender", "Variable speed, 64oz container, self-cleaning", 449.00),
    ],
    "books": [
        ("Designing Data-Intensive Applications", "Martin Kleppmann — essential for data engineers", 39.00),
        ("The Data Warehouse Toolkit", "Ralph Kimball — dimensional modeling bible", 49.00),
        ("Fundamentals of Data Engineering", "Joe Reis & Matt Housley — modern DE foundations", 45.00),
        ("Python for Data Analysis", "Wes McKinney — pandas, NumPy, Jupyter", 42.00),
        ("Clean Code", "Robert C. Martin — writing maintainable software", 35.00),
        ("System Design Interview", "Alex Xu — scalable system design patterns", 36.00),
        ("Streaming Systems", "Tyler Akidau — real-time data processing", 44.00),
        ("The Phoenix Project", "Gene Kim — DevOps novel", 25.00),
    ],
    "sports-outdoors": [
        ("Yoga Mat - Premium", "6mm thick, non-slip surface, carrying strap", 39.00),
        ("Resistance Bands Set", "5 bands with different resistance levels, door anchor", 29.00),
        ("Running Watch - GPS", "Heart rate monitor, GPS tracking, 7-day battery", 199.00),
        ("Camping Tent - 4 Person", "Waterproof, easy setup, ventilation windows", 149.00),
        ("Hiking Backpack 50L", "Water-resistant, multiple compartments, rain cover", 89.00),
        ("Dumbbell Set - Adjustable", "5-52.5 lbs per dumbbell, space-saving design", 299.00),
    ],
}

TEST_USERS = [
    {"email": "admin@test.com", "name": "Admin User", "password": "admin12345"},
    {"email": "alice@test.com", "name": "Alice Nguyen", "password": "password123"},
    {"email": "bob@test.com", "name": "Bob Tran", "password": "password123"},
    {"email": "carol@test.com", "name": "Carol Le", "password": "password123"},
    {"email": "david@test.com", "name": "David Pham", "password": "password123"},
    {"email": "eva@test.com", "name": "Eva Hoang", "password": "password123"},
    {"email": "frank@test.com", "name": "Frank Vo", "password": "password123"},
    {"email": "grace@test.com", "name": "Grace Do", "password": "password123"},
    {"email": "henry@test.com", "name": "Henry Bui", "password": "password123"},
    {"email": "iris@test.com", "name": "Iris Dang", "password": "password123"},
]


async def seed():
    async with async_session_factory() as db:
        # Check if data already exists
        result = await db.execute(text("SELECT count(*) FROM products"))
        count = result.scalar()
        if count and count > 0:
            print(f"Database already has {count} products. Skipping seed.")
            return

        print("Seeding categories...")
        category_map: dict[str, uuid.UUID] = {}

        for cat_data in CATEGORIES:
            parent = Category(name=cat_data["name"], slug=cat_data["slug"])
            db.add(parent)
            await db.flush()
            category_map[cat_data["slug"]] = parent.id

            for child_data in cat_data.get("children", []):
                child = Category(
                    name=child_data["name"],
                    slug=child_data["slug"],
                    parent_id=parent.id,
                )
                db.add(child)
                await db.flush()
                category_map[child_data["slug"]] = child.id

        print(f"  Created {len(category_map)} categories")

        print("Seeding products...")
        product_count = 0
        for slug, products in PRODUCTS_BY_CATEGORY.items():
            cat_id = category_map.get(slug)
            for name, description, price in products:
                product = Product(
                    name=name,
                    description=description,
                    price=Decimal(str(price)),
                    category_id=cat_id,
                    stock=random.randint(10, 200),
                    image_url=f"https://picsum.photos/seed/{uuid.uuid4().hex[:8]}/400/400",
                )
                db.add(product)
                product_count += 1

        print(f"  Created {product_count} products")

        print("Seeding test users...")
        for user_data in TEST_USERS:
            user = User(
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
                name=user_data["name"],
                phone=f"+84{random.randint(100000000, 999999999)}",
                address={
                    "street": f"{random.randint(1, 999)} Nguyen Hue",
                    "city": "Ho Chi Minh City",
                    "state": "HCM",
                    "zip": "70000",
                    "country": "VN",
                },
            )
            db.add(user)

        print(f"  Created {len(TEST_USERS)} test users")

        await db.commit()
        print("\nSeed completed successfully!")
        print(f"  Categories: {len(category_map)}")
        print(f"  Products: {product_count}")
        print(f"  Users: {len(TEST_USERS)}")
        print("\nTest login: admin@test.com / admin12345")


async def main():
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
