# add_data.py
from database.models import SessionLocal, Product, Category
from sqlalchemy.exc import IntegrityError

def add_test_data():
    db = SessionLocal()

    try:
        # Список категорий (name уникален)
        categories = [
            ("Вины и игристое", "Вина и игристые напитки"),
            ("Пиво", "Различные сорта пива"),
            ("Крепкий алкоголь", "Водка, коньяк, виски и другое"),
            ("Снеки", "Закуски к напиткам"),
            ("Безалкогольные напитки", "Соки, газировка, минералка"),
            ("Сигареты и стики", "Сигареты, электронные стики"),
            ("Энергетические напитки", "Энергетики и напитки для бодрости")
        ]

        # Добавляем категории, которых нет
        for name, desc in categories:
            exists = db.query(Category).filter(Category.name == name).first()
            if not exists:
                db.add(Category(name=name, description=desc))
                print(f"Добавляю категорию: {name}")

        db.commit()

        # Опционально: добавим пару примеров товаров для новых категорий (только если такие товары ещё не существуют)
        sample_products = [
            # (category_name, name, price, description, quantity)
            ("Безалкогольные напитки", "Кока-кола 0.5л", 120.0, "Классическая Coca-Cola, 0.5л", 100),
            ("Безалкогольные напитки", "Сок яблочный 1л", 150.0, "Натуральный сок, 1 литр", 50),
            ("Сигареты и стики", "Сигареты Example", 200.0, "Пачка сигарет Example", 80),
            ("Сигареты и стики", "Стики Example", 150.0, "Стики для нагревателя Example", 60),
            ("Энергетические напитки", "Red Bull 0.25л", 200.0, "Энергетический напиток Red Bull 0.25л", 70),
            ("Энергетические напитки", "Adrenaline Rush 0.5л", 180.0, "Энергетический напиток Adrenaline Rush", 50),
        ]

        for cat_name, name, price, desc, qty in sample_products:
            cat = db.query(Category).filter(Category.name == cat_name).first()
            if not cat:
                print(f"⚠️ Категория {cat_name} не найдена, пропускаю товар {name}")
                continue
            exists_prod = db.query(Product).filter(Product.name == name).first()
            if exists_prod:
                continue
            p = Product(
                category_id=cat.id,
                name=name,
                price=price,
                description=desc,
                quantity=qty,
                is_available=True
            )
            db.add(p)
            print(f"Добавляю товар: {name} в категорию {cat_name}")

        db.commit()
        print("✅ Тестовые данные добавлены/обновлены.")
    except IntegrityError as e:
        print("Ошибка целостности данных:", e)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    add_test_data()