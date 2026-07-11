from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.fsm.context import FSMContext
from database.models import SessionLocal, Product, Cart, Order, OrderItem, Category
from keyboards.user_kb import main_menu_kb, categories_kb, product_kb, cart_kb, cart_kb_with_items
from states.states import UserStates
from config import ADMIN_ID, ADMIN_USERNAME, BOT_TOKEN
from aiogram import Bot

router = Router()

user_product_index = {}
user_current_products = {}  # хранит list of product_id
user_last_message = {}
async def display_product_message(callback: CallbackQuery, product, has_prev: bool, has_next: bool):
    """
    Отображает продукт: если есть product.photo_url — пытается отредактировать текущее сообщение в media (фото + подпись).
    Если это невозможно, удаляет старое сообщение и отправляет новое с фото.
    Если фото отсутствует — использует edit_text для показа текста.
    """
    caption = (
        f"🏷️ <b>{product.name}</b>\n\n"
        f"💰 Цена: {product.price} ₽\n\n"
        f"📝 Описание: {product.description}\n\n"
        f"📦 На складе: {product.quantity if product.is_available else '❌ Нет в наличии'}\n\n"
        f"📄 <b>1/1</b>"
    )

    kb = product_kb(product.id, has_prev, has_next)

    # Если есть фото — попробуем показать фото
    if product.photo_url:
        try:
            # Попытка изменить сообщение на media (работает, если сообщение изначально было media или Telegram позволяет)
            media = InputMediaPhoto(media=product.photo_url, caption=(
                f"🏷️ <b>{product.name}</b>\n\n"
                f"💰 Цена: {product.price} ₽\n\n"
                f"📝 Описание: {product.description}\n\n"
                f"📦 На складе: {product.quantity if product.is_available else '❌ Нет в наличии'}\n\n"
                f"📄 <b>{'?'}</b>"
            ), parse_mode="HTML")
            try:
                await callback.message.edit_media(media=media, reply_markup=kb)
                return
            except Exception:
                # редактирование медиаконтента не удалось (например, исходное сообщение было текстовым) — fallback ниже
                pass

            # fallback: удаляем старое сообщение и отправляем новое с фото и инлайн-клавиатурой
            try:
                await callback.message.delete()
            except Exception:
                pass

            await callback.message.answer_photo(photo=product.photo_url, caption=caption, parse_mode="HTML", reply_markup=kb)
            return

        except Exception as e:
            # Всякая неожиданная ошибка — в лог и fallback на текст
            print(f"⚠️ Ошибка при показе фото товара: {e}")

    # Если фото нет или показ фото не удался — показываем текст
    try:
        # Обновляем подпись с корректным индексом (если нужно, замените '1/1' на реальный индекс перед вызовом)
        text = (
            f"🏷️ <b>{product.name}</b>\n\n"
            f"💰 Цена: {product.price} ₽\n\n"
            f"📝 Описание: {product.description}\n\n"
            f"📦 На складе: {product.quantity if product.is_available else '❌ Нет в наличии'}\n\n"
        )
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
    except Exception:
        # Если редактирование не прошло — отправим новое сообщение
        try:
            await callback.message.answer(text, parse_mode="HTML", reply_markup=kb)
        except Exception as e:
            print(f"⚠️ Не удалось показать текстовую карточку товара: {e}")

@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    
    if message.from_user.id in user_last_message:
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=user_last_message[message.from_user.id]
            )
        except:
            pass
    
    msg = await message.answer(
        "👋 Добро пожаловать! Это DrinkLove Delivery, Служба доставки по городу Воронеж\n\n"
        "Выберите действие:",
        reply_markup=main_menu_kb()
    )
    user_last_message[message.from_user.id] = msg.message_id

@router.message(F.text == "📋 Меню")
async def show_menu(message: Message, state: FSMContext):
    await state.clear()
    
    if message.from_user.id in user_last_message:
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=user_last_message[message.from_user.id]
            )
        except:
            pass
    
    msg = await message.answer(
        "📋 Выберите категорию:",
        reply_markup=categories_kb()
    )
    user_last_message[message.from_user.id] = msg.message_id

@router.callback_query(F.data.startswith("cat_"))
async def show_category(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    cat_id = int(callback.data.split("_")[1])
    db = SessionLocal()

    try:
        products = db.query(Product).filter(Product.category_id == cat_id).all()
    finally:
        db.close()

    if not products:
        await callback.message.answer("❌ Товаров в этой категории нет")
        return

    product_ids = [p.id for p in products]
    user_product_index[callback.from_user.id] = 0
    user_current_products[callback.from_user.id] = product_ids

    await state.update_data(current_category=cat_id)

    first_product_id = product_ids[0]
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == first_product_id).first()
    finally:
        db.close()

    has_next = len(product_ids) > 1
    has_prev = False

    # Показываем карточку (в функции обработаем фото/text)
    await display_product_message(callback, product, has_prev, has_next)
    await state.set_state(UserStates.product_detail)

@router.callback_query(F.data == "next_product")
async def next_product(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    user_id = callback.from_user.id
    if user_id not in user_product_index:
        return

    product_ids = user_current_products.get(user_id, [])
    current_index = user_product_index[user_id]

    if current_index < len(product_ids) - 1:
        current_index += 1
        user_product_index[user_id] = current_index

        product_id = product_ids[current_index]
        db = SessionLocal()
        try:
            product = db.query(Product).filter(Product.id == product_id).first()
        finally:
            db.close()

        has_next = current_index < len(product_ids) - 1
        has_prev = current_index > 0

        await display_product_message(callback, product, has_prev, has_next)
    else:
        await callback.answer("Это последний товар в категории", show_alert=True)

@router.callback_query(F.data == "prev_product")
async def prev_product(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    user_id = callback.from_user.id
    if user_id not in user_product_index:
        return

    product_ids = user_current_products.get(user_id, [])
    current_index = user_product_index[user_id]

    if current_index > 0:
        current_index -= 1
        user_product_index[user_id] = current_index

        product_id = product_ids[current_index]
        db = SessionLocal()
        try:
            product = db.query(Product).filter(Product.id == product_id).first()
        finally:
            db.close()

        has_next = current_index < len(product_ids) - 1
        has_prev = current_index > 0

        await display_product_message(callback, product, has_prev, has_next)
    else:
        await callback.answer("Это первый товар в категории", show_alert=True)

@router.callback_query(F.data.startswith("add_cart_"))
async def add_to_cart(callback: CallbackQuery):
    try:
        product_id = int(callback.data.split("_")[2])
    except Exception as e:
        print(f"❌ Ошибка парсинга: {e}")
        await callback.answer("❌ Ошибка при добавлении товара!", show_alert=True)
        return

    user_id = callback.from_user.id
    db = SessionLocal()

    try:
        product = db.query(Product).filter(Product.id == product_id).first()

        if not product:
            await callback.answer("❌ Товар не найден!", show_alert=True)
            return

        if not product.is_available or product.quantity == 0:
            await callback.answer("❌ Товар недоступен!", show_alert=True)
            return

        cart_item = db.query(Cart).filter(
            Cart.user_id == user_id,
            Cart.product_id == product_id
        ).first()

        if cart_item:
            cart_item.quantity += 1
            print(f"✅ Обновлено: User {user_id}, Product {product_id}, Qty: {cart_item.quantity}")
        else:
            new_cart_item = Cart(user_id=user_id, product_id=product_id, quantity=1)
            db.add(new_cart_item)
            db.flush()
            print(f"✅ Добавлено: User {user_id}, Product {product_id}, Qty: 1")

        db.commit()

        # Единственный вызов callback.answer с текстом — это вызовет "toast" (show_alert=False) на большинстве клиентов
        await callback.answer(f"✅ {product.name} добавлен в корзину!", show_alert=False)

    except Exception as e:
        print(f"❌ Ошибка в add_to_cart: {e}")
        try:
            db.rollback()
        except:
            pass
        await callback.answer("❌ Ошибка при добавлении!", show_alert=True)
    finally:
        db.close()

@router.message(F.text == "🛒 Корзина")
async def show_cart(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    if user_id in user_last_message:
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=user_last_message[user_id]
            )
        except:
            pass
    
    db = SessionLocal()
    
    try:
        cart_items = db.query(Cart).filter(Cart.user_id == user_id).all()
        print(f"🔍 Проверка корзины для пользователя {user_id}: найдено {len(cart_items)} товаров")
        
        if not cart_items:
            msg = await message.answer(
                "🛒 Ваша корзина пуста!",
                reply_markup=main_menu_kb()
            )
            user_last_message[user_id] = msg.message_id
            return
        
        text = "🛒 <b>Ваша корзина:</b>\n\n"
        total_price = 0
        cart_items_data = []
        
        for item in cart_items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                item_total = product.price * item.quantity
                total_price += item_total
                cart_items_data.append((item.product_id, item.quantity))
                
                text += f"🔹 <b>{product.name}</b>\n"
                text += f"   💰 Цена: {product.price} ₽\n"
                text += f"   📦 Кол-во: {item.quantity} шт.\n"
                text += f"   💵 Сумма: {item_total} ₽\n\n"
        
        text += "━━━━━━━━━━━━━━━━━━━\n"
        text += f"💰 <b>Итого: {total_price} ₽</b>\n"
        text += "━━━━━━━━━━━━━━━━━━━"
        
        msg = await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=cart_kb_with_items(cart_items_data)
        )
        user_last_message[user_id] = msg.message_id
        await state.set_state(UserStates.checkout)
        
    finally:
        db.close()

@router.callback_query(F.data.startswith("cart_plus_"))
async def cart_plus(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    product_id = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    
    db = SessionLocal()
    
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        cart_item = db.query(Cart).filter(
            Cart.user_id == user_id,
            Cart.product_id == product_id
        ).first()
        
        if cart_item and product and product.quantity > cart_item.quantity:
            cart_item.quantity += 1
            db.commit()
            print(f"✅ Плюс: User {user_id}, Product {product_id}, Qty: {cart_item.quantity}")
        
    finally:
        db.close()
    
    await show_cart_updated(callback, state)

@router.callback_query(F.data.startswith("cart_minus_"))
async def cart_minus(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    product_id = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    
    db = SessionLocal()
    
    try:
        cart_item = db.query(Cart).filter(
            Cart.user_id == user_id,
            Cart.product_id == product_id
        ).first()
        
        if cart_item:
            if cart_item.quantity > 1:
                cart_item.quantity -= 1
                db.commit()
                print(f"✅ Минус: User {user_id}, Product {product_id}, Qty: {cart_item.quantity}")
            else:
                db.delete(cart_item)
                db.commit()
                print(f"✅ Удалено: User {user_id}, Product {product_id}")
        
    finally:
        db.close()
    
    await show_cart_updated(callback, state)

@router.callback_query(F.data.startswith("cart_delete_"))
async def cart_delete(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    product_id = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    
    db = SessionLocal()
    
    try:
        cart_item = db.query(Cart).filter(
            Cart.user_id == user_id,
            Cart.product_id == product_id
        ).first()
        
        if cart_item:
            db.delete(cart_item)
            db.commit()
            print(f"✅ Удалено из корзины: User {user_id}, Product {product_id}")
        
    finally:
        db.close()
    
    await show_cart_updated(callback, state)

async def show_cart_updated(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    
    db = SessionLocal()
    
    try:
        cart_items = db.query(Cart).filter(Cart.user_id == user_id).all()
        
        if not cart_items:
            await callback.message.edit_text(
                "🛒 Ваша корзина пуста!",
                reply_markup=cart_kb()
            )
            return
        
        text = "🛒 <b>Ваша корзина:</b>\n\n"
        total_price = 0
        cart_items_data = []
        
        for item in cart_items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                item_total = product.price * item.quantity
                total_price += item_total
                cart_items_data.append((item.product_id, item.quantity))
                
                text += f"🔹 <b>{product.name}</b>\n"
                text += f"   💰 Цена: {product.price} ₽\n"
                text += f"   📦 Кол-во: {item.quantity} шт.\n"
                text += f"   💵 Сумма: {item_total} ₽\n\n"
        
        text += "━━━━━━━━━━━━━━━━━━━\n"
        text += f"💰 <b>Итого: {total_price} ₽</b>\n"
        text += "━━━━━━━━━━━━━━━━━━━"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=cart_kb_with_items(cart_items_data)
        )
        
    finally:
        db.close()

@router.callback_query(F.data == "continue_shopping")
async def continue_shopping(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_text(
        "📋 Выберите категорию:",
        reply_markup=categories_kb()
    )
    await state.set_state(UserStates.categories)

@router.callback_query(F.data == "clear_cart")
async def clear_cart(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    user_id = callback.from_user.id
    db = SessionLocal()
    
    try:
        cart_items = db.query(Cart).filter(Cart.user_id == user_id).all()
        for item in cart_items:
            db.delete(item)
        
        db.commit()
        print(f"✅ Корзина очищена для пользователя {user_id}")
        
    finally:
        db.close()
    
    await callback.message.edit_text(
        "🛒 Корзина очищена!",
        reply_markup=cart_kb()
    )

@router.callback_query(F.data == "checkout")
async def checkout(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(
        "📞 Укажите ваш номер телефона в формате: <b>8XXXXXXXXXX</b>\n\nНапример: 89991234567",
        parse_mode="HTML"
    )
    await state.set_state(UserStates.enter_phone)

@router.message(UserStates.enter_phone)
async def get_phone(message: Message, state: FSMContext):
    phone = message.text.strip()
    
    if not phone.startswith("8") or len(phone) != 11 or not phone.isdigit():
        await message.answer("❌ Неверный формат! Используйте: 8XXXXXXXXXX")
        return
    
    await state.update_data(phone=phone)
    await message.answer("📍 Теперь укажите адрес доставки с подъездом и номером квартиры\n\nНапример: ул. Пушкина, 10, подъезд 2, кв. 45")
    await state.set_state(UserStates.enter_address)

@router.message(UserStates.enter_address)
async def get_address(message: Message, state: FSMContext):
    address = message.text
    data = await state.get_data()
    phone = data.get("phone")
    user_id = message.from_user.id
    
    db = SessionLocal()
    
    try:
        cart_items = db.query(Cart).filter(Cart.user_id == user_id).all()
        
        if not cart_items:
            await message.answer("❌ Корзина пуста!")
            return
        
        total_price = 0
        order_text = "📦 <b>Новый заказ:</b>\n\n"
        order_text += f"👤 ID пользователя: {user_id}\n"
        order_text += f"📞 Телефон: {phone}\n"
        order_text += f"📍 Адрес: {address}\n\n"
        order_text += "<b>Товары:</b>\n"
        
        for item in cart_items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                item_total = product.price * item.quantity
                total_price += item_total
                order_text += f"• {product.name} x{item.quantity} = {item_total} ₽\n"
        
        order_text += f"\n💰 <b>Итого: {total_price} ₽</b>"
        
        new_order = Order(
            user_id=user_id,
            phone=phone,
            address=address,
            total_price=total_price,
            status="pending"
        )
        db.add(new_order)
        db.commit()
        
        order_id = new_order.id
        
        for item in cart_items:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            order_item = OrderItem(
                order_id=order_id,
                product_id=item.product_id,
                quantity=item.quantity,
                price=product.price
            )
            db.add(order_item)
        
        for item in cart_items:
            db.delete(item)
        
        db.commit()
        
        bot = Bot(token=BOT_TOKEN)
        await bot.send_message(ADMIN_ID, f"{order_text}\n\n📌 Номер заказа: #{order_id}", parse_mode="HTML")
        
        await message.answer(
            f"✅ <b>Заказ оформлен!</b>\n\n{order_text}\n\n📌 <b>Номер заказа: #{order_id}</b>\n\n"
            f"Вы можете проверить статус заказа в меню 'Статус заказа'",
            parse_mode="HTML",
            reply_markup=main_menu_kb()
        )
        await state.clear()
        
    finally:
        db.close()

@router.message(F.text == "📦 Статус заказа")
async def order_status(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    if user_id in user_last_message:
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=user_last_message[user_id]
            )
        except:
            pass
    
    db = SessionLocal()
    
    try:
        orders = db.query(Order).filter(Order.user_id == user_id).order_by(Order.created_at.desc()).all()
        
        if not orders:
            msg = await message.answer(
                "📭 У вас нет заказов!",
                reply_markup=main_menu_kb()
            )
            user_last_message[user_id] = msg.message_id
            return
        
        text = "📦 <b>Ваши заказы:</b>\n\n"
        
        status_emoji = {
            "pending": "⏳ Заказ оформлен",
            "in_transit": "🚚 Заказ в пути",
            "cancelled": "❌ Заказ отменён",
            "delivered": "✅ Заказ доставлен"
        }
        
        for order in orders:
            status_text = status_emoji.get(order.status, order.status)
            text += f"<b>Заказ #{order.id}</b>\n"
            text += f"Статус: {status_text}\n"
            text += f"💰 Сумма: {order.total_price} ₽\n"
            text += f"📅 Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}\n"
            
            if order.status == "cancelled" and order.cancel_reason:
                text += f"📝 Причина: {order.cancel_reason}\n"
            
            text += "━━━━━━━━━━━━━━\n\n"
        
        msg = await message.answer(
            text,
            parse_mode="HTML",
            reply_markup=main_menu_kb()
        )
        user_last_message[user_id] = msg.message_id
        
    finally:
        db.close()

@router.message(F.text == "💬 Поддержка")
async def support(message: Message, state: FSMContext):
    if message.from_user.id in user_last_message:
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=user_last_message[message.from_user.id]
            )
        except:
            pass
    
    msg = await message.answer(
        f"💬 <b>Служба поддержки AlcoMarket</b>\n\n"
        f"Свяжитесь с нами: @{ADMIN_USERNAME}\n\n"
        f"Мы ответим вам в ближайшее время! 👍",
        parse_mode="HTML",
        reply_markup=main_menu_kb()
    )
    user_last_message[message.from_user.id] = msg.message_id

@router.callback_query(F.data == "back_to_main_menu")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    try:
        await callback.message.edit_text(
            "👋 Добро пожаловать! Это AlcoMarket_Bot Delivery\n\n"
            "Выберите действие:",
            reply_markup=main_menu_kb()
        )
    except:
        await callback.message.delete()
        msg = await callback.message.answer(
            "👋 Добро пожаловать! Это AlcoMarket_Bot Delivery\n\n"
            "Выберите действие:",
            reply_markup=main_menu_kb()
        )
    await state.clear()

@router.callback_query(F.data == "back_to_categories")
async def back_to_categories(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    try:
        await callback.message.edit_text(
            "📋 Выберите категорию:",
            reply_markup=categories_kb()
        )
    except:
        await callback.message.delete()
        msg = await callback.message.answer(
            "📋 Выберите категорию:",
            reply_markup=categories_kb()
        )
    await state.set_state(UserStates.categories)

@router.message()
async def default_handler(message: Message, state: FSMContext):
    await state.clear()
    
    if message.from_user.id in user_last_message:
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=user_last_message[message.from_user.id]
            )
        except:
            pass
    
    msg = await message.answer(
        "👋 Добро пожаловать! Это AlcoMarket_Bot Delivery\n\n"
        "Выберите действие:",
        reply_markup=main_menu_kb()
    )
    user_last_message[message.from_user.id] = msg.message_id