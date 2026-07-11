from database.models import SessionLocal, Cart, Product
from config import ADMIN_ID

db = SessionLocal()

# Проверяем товары
print("=== ТОВАРЫ В БД ===")
products = db.query(Product).all()
print(f"Всего товаров: {len(products)}")
for p in products:
    print(f"ID: {p.id}, Название: {p.name}, Цена: {p.price}")

# Проверяем корзину
print("\n=== КОРЗИНА ===")
cart_items = db.query(Cart).all()
print(f"Всего товаров в корзине: {len(cart_items)}")
for item in cart_items:
    print(f"User ID: {item.user_id}, Product ID: {item.product_id}, Qty: {item.quantity}")

db.close()
print("\n✅ Проверка завершена!")