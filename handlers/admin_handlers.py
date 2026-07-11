from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.models import SessionLocal, Product, Order, Category, OrderItem
from keyboards.admin_kb import admin_menu_kb, orders_kb, order_actions_kb
from states.states import AdminStates
from config import ADMIN_ID, BOT_TOKEN
from keyboards.admin_kb import admin_menu_kb, orders_kb, order_actions_kb, products_menu_kb, products_list_kb, categories_admin_kb, product_edit_menu_kb

router = Router()

@router.message(F.text == "/admin")
async def admin_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ У вас нет доступа!")
        return
    
    await state.clear()
    await message.answer(
        "🔐 Админ-панель AlcoMarket\n\nВыберите действие:",
        reply_markup=admin_menu_kb()
    )

@router.message(F.text == "📊 Заказы")
async def view_orders(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    print("\n" + "="*50)
    print("📊 Функция view_orders вызвана")
    print("="*50)
    
    db = SessionLocal()
    
    try:
        orders = db.query(Order).order_by(Order.created_at.desc()).all()
        print(f"✅ Загружено заказов: {len(orders)}")
        
        if not orders:
            await message.answer("📭 Нет заказов")
            return
        
        text = "📊 <b>Все заказы:</b>\n\n"
        
        status_emoji = {
            "pending": "⏳ Оформлен",
            "in_transit": "🚚 В пути",
            "cancelled": "❌ Отменён",
            "delivered": "✅ Доставлен"
        }
        
        for order in orders:
            status_text = status_emoji.get(order.status, order.status)
            text += f"<b>Заказ #{order.id}</b>\n"
            text += f"👤 User ID: {order.user_id}\n"
            text += f"📞 Телефон: {order.phone}\n"
            text += f"📍 Адрес: {order.address}\n"
            text += f"Статус: {status_text}\n"
            text += f"💰 Сумма: {order.total_price} ₽\n"
            text += f"📅 Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}\n"
            text += "━━━━━━━━━━━━━━\n\n"
            print(f"  Заказ #{order.id}: статус={order.status}, пользователь={order.user_id}")
        
        await message.answer(text, parse_mode="HTML", reply_markup=orders_kb(orders))
        print("✅ Сообщение с заказами отправлено")
        
    except Exception as e:
        print(f"❌ Ошибка в view_orders: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

@router.callback_query(F.data.startswith("order_") & ~F.data.startswith("order_change_") & ~F.data.startswith("order_delete_"))
async def select_order(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    print("\n" + "="*50)
    print(f"📋 select_order вызвана, data={callback.data}")
    print("="*50)
    
    await callback.answer()
    
    try:
        order_id = int(callback.data.split("_")[1])
        print(f"✅ Распарсили order_id={order_id}")
    except Exception as e:
        print(f"❌ Ошибка парсинга: {callback.data}, {e}")
        return
    
    db = SessionLocal()
    
    try:
        order = db.query(Order).filter(Order.id == order_id).first()
        print(f"🔍 Поиск заказа #{order_id} в БД...")
        
        if not order:
            print(f"❌ Заказ {order_id} не найден!")
            await callback.answer("❌ Заказ не найден!", show_alert=True)
            return
        
        print(f"✅ Найден заказ #{order_id}, статус={order.status}")
        
        status_emoji = {
            "pending": "⏳ Оформлен",
            "in_transit": "🚚 В пути",
            "cancelled": "❌ Отменён",
            "delivered": "✅ Доставлен"
        }
        
        status_text = status_emoji.get(order.status, order.status)
        
        text = f"<b>Заказ #{order.id}</b>\n\n"
        text += f"👤 User ID: {order.user_id}\n"
        text += f"📞 Телефон: {order.phone}\n"
        text += f"📍 Адрес: {order.address}\n"
        text += f"Статус: {status_text}\n"
        text += f"💰 Сумма: {order.total_price} ₽\n"
        text += f"📅 Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        
        if order.status == "cancelled" and order.cancel_reason:
            text += f"📝 Причина отмены: {order.cancel_reason}\n\n"
        
        text += "<b>Что вы хотите сделать?</b>"
        
        kb = order_actions_kb(order_id, order.status)
        print(f"✅ Создана клавиатура для заказа #{order_id}")
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=kb
        )
        await state.update_data(current_order_id=order_id)
        print(f"✅ Сообщение с деталями заказа отправлено")
        
    except Exception as e:
        print(f"❌ Ошибка в select_order: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

@router.callback_query(F.data.startswith("order_change_"))
async def change_order_status(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    print("\n" + "="*50)
    print(f"🔄 change_order_status вызвана, data={callback.data}")
    print("="*50)
    
    await callback.answer()
    
    try:
        # Парсим: order_change_СТАТУС_ID
        # Убираем префикс "order_change_"
        data = callback.data.replace("order_change_", "")
        print(f"🔍 После удаления префикса: '{data}'")
        
        # Ищем последний underscore (разделитель между статусом и ID)
        last_underscore = data.rfind("_")
        print(f"🔍 Позиция последнего underscore: {last_underscore}")
        
        if last_underscore == -1:
            raise ValueError("Не найден underscore для разделения статуса и ID")
        
        status = data[:last_underscore]
        order_id_str = data[last_underscore + 1:]
        order_id = int(order_id_str)
        
        print(f"✅ Распарсили успешно:")
        print(f"   status = '{status}'")
        print(f"   order_id = {order_id}")
        
    except Exception as e:
        print(f"❌ ОШИБКА парсинга: {type(e).__name__}: {e}")
        await callback.answer("❌ Ошибка при обработке!", show_alert=True)
        return
    
    db = SessionLocal()
    
    try:
        print(f"🔍 Поиск заказа #{order_id} в БД...")
        order = db.query(Order).filter(Order.id == order_id).first()
        
        if not order:
            print(f"❌ Заказ {order_id} не найден в БД!")
            await callback.answer("❌ Заказ не найден!", show_alert=True)
            return
        
        print(f"✅ Найден заказ #{order_id}")
        print(f"   Текущий статус: {order.status}")
        print(f"   Новый статус: {status}")
        
        if status == "cancelled":
            print(f"⏳ Статус 'cancelled' - ожидаем причину отмены")
            await callback.message.answer("📝 Введите причину отмены заказа:")
            await state.update_data(current_order_id=order_id)
            await state.set_state(AdminStates.enter_cancel_reason)
            print(f"✅ Перешли в состояние enter_cancel_reason")
            return
        
        # Меняем статус в БД
        old_status = order.status
        order.status = status
        db.commit()
        print(f"✅ Статус в БД изменён: {old_status} → {status}")
        
        # Словарь для красивого вывода
        status_emoji = {
            "pending": "⏳ Оформлен",
            "in_transit": "🚚 В пути",
            "cancelled": "❌ Отменён",
            "delivered": "✅ Доставлен"
        }
        
        status_text = status_emoji.get(status, status)
        print(f"✅ Текст статуса: {status_text}")
        
        # Отправляем уведомление пользователю
        user_message = f"📦 <b>Статус вашего заказа #{order_id} изменился:</b>\n\n"
        user_message += f"Новый статус: {status_text}\n"
        user_message += f"💰 Сумма: {order.total_price} ₽\n"
        user_message += f"📍 Адрес доставки: {order.address}\n"
        
        try:
            print(f"📨 Отправляем сообщение пользователю {order.user_id}")
            print(f"   Сообщение: {user_message[:50]}...")
            
            bot = Bot(token=BOT_TOKEN)
            await bot.send_message(order.user_id, user_message, parse_mode="HTML")
            print(f"✅ Сообщение успешно отправлено пользователю {order.user_id}")
        except Exception as e:
            print(f"⚠️ ОШИБКА при отправке сообщения: {type(e).__name__}: {e}")
        
        # Отправляем подтверждение админу
        await callback.message.edit_text(
            f"✅ Статус заказа #{order_id} изменён на: {status_text}\n\n"
            f"✉️ Пользователю отправлено уведомление",
            parse_mode="HTML"
        )
        print(f"✅ Подтверждение отправлено админу")
        await state.clear()
        
    except Exception as e:
        print(f"❌ КРИТИЧЕСКАЯ ОШИБКА в change_order_status: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        await callback.answer("❌ Ошибка при изменении статуса!", show_alert=True)
    finally:
        db.close()
        print("="*50 + "\n")

@router.message(AdminStates.enter_cancel_reason)
async def get_cancel_reason(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    print("\n" + "="*50)
    print(f"📝 get_cancel_reason вызвана")
    print("="*50)
    
    reason = message.text
    data = await state.get_data()
    order_id = data.get("current_order_id")
    
    print(f"📝 Причина отмены: {reason}")
    print(f"🔍 Order ID: {order_id}")
    
    db = SessionLocal()
    
    try:
        print(f"🔍 Поиск заказа #{order_id}...")
        order = db.query(Order).filter(Order.id == order_id).first()
        
        if not order:
            print(f"❌ Заказ {order_id} не найден!")
            await message.answer("❌ Заказ не найден!")
            return
        
        print(f"✅ Найден заказ #{order_id}")
        
        order.status = "cancelled"
        order.cancel_reason = reason
        db.commit()
        print(f"✅ Заказ #{order_id} отменён с причиной: {reason}")
        
        # Отправляем уведомление пользователю
        user_message = f"📦 <b>Ваш заказ #{order_id} отменён</b>\n\n"
        user_message += f"❌ Статус: Отменён\n"
        user_message += f"📝 Причина: {reason}\n"
        user_message += f"💰 Сумма: {order.total_price} ₽\n"
        
        try:
            print(f"📨 Отправляем сообщение об отмене пользователю {order.user_id}")
            bot = Bot(token=BOT_TOKEN)
            await bot.send_message(order.user_id, user_message, parse_mode="HTML")
            print(f"✅ Сообщение об отмене отправлено")
        except Exception as e:
            print(f"⚠️ ОШИБКА при отправке: {e}")
        
        await message.answer(
            f"✅ Заказ #{order_id} отменён.\n\n"
            f"📝 Причина: {reason}\n"
            f"✉️ Пользователю отправлено уведомление"
        )
        await state.clear()
        print(f"✅ Процесс отмены завершён")
        
    except Exception as e:
        print(f"❌ ОШИБКА в get_cancel_reason: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()
        print("="*50 + "\n")

@router.callback_query(F.data.startswith("order_delete_"))
async def delete_order(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    print("\n" + "="*50)
    print(f"🗑️  delete_order вызвана, data={callback.data}")
    print("="*50)
    
    await callback.answer()
    
    try:
        parts = callback.data.split("_")
        print(f"🔍 Части callback_data: {parts}")
        
        if len(parts) < 3:
            print(f"❌ Недостаточно частей: {len(parts)}")
            raise ValueError(f"Expected 3+ parts, got {len(parts)}")
        
        order_id = int(parts[2])
        print(f"✅ Распарсили order_id={order_id}")
    except Exception as e:
        print(f"❌ Ошибка парсинга: {e}")
        await callback.answer("❌ Ошибка при удалении!", show_alert=True)
        return
    
    db = SessionLocal()
    
    try:
        print(f"🔍 Поиск заказа #{order_id} перед удалением...")
        order = db.query(Order).filter(Order.id == order_id).first()
        
        if not order:
            print(f"❌ Заказ {order_id} не найден!")
            await callback.answer("❌ Заказ не найден!", show_alert=True)
            return
        
        print(f"✅ Найден заказ #{order_id}")
        user_id = order.user_id
        total_price = order.total_price
        
        # Удаляем товары заказа
        print(f"🗑️  Удаляем OrderItems для заказа #{order_id}...")
        order_items = db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
        print(f"   Найдено товаров: {len(order_items)}")
        for item in order_items:
            db.delete(item)
        db.flush()
        print(f"✅ Товары удалены")
        
        # Удаляем сам заказ
        print(f"🗑️  Удаляем Order #{order_id}...")
        db.delete(order)
        db.commit()
        print(f"✅ Заказ #{order_id} успешно удалён из БД")
        
        # Отправляем уведомление пользователю
        user_message = f"📦 <b>Ваш заказ #{order_id} был удалён администратором</b>\n"
        user_message += f"💰 Сумма: {total_price} ₽"
        
        try:
            print(f"📨 Отправляем уведомление об удалении пользователю {user_id}")
            bot = Bot(token=BOT_TOKEN)
            await bot.send_message(user_id, user_message, parse_mode="HTML")
            print(f"✅ Уведомление об удалении отправлено")
        except Exception as e:
            print(f"⚠️ ОШИБКА при отправке: {e}")
        
        await callback.message.edit_text(
            f"✅ Заказ #{order_id} удалён!\n\n"
            f"✉️ Пользователю отправлено уведомление",
            parse_mode="HTML"
        )
        await state.clear()
        print(f"✅ Процесс удаления завершён")
        
    except Exception as e:
        print(f"❌ КРИТИЧЕСКАЯ ОШИБКА при удалении: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        await callback.answer("❌ Ошибка при удалении!", show_alert=True)
    finally:
        db.close()
        print("="*50 + "\n")

@router.callback_query(F.data == "back_to_orders")
async def back_to_orders(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    print("\n" + "="*50)
    print("↩️  back_to_orders вызвана")
    print("="*50)
    
    await callback.answer()
    
    db = SessionLocal()
    
    try:
        orders = db.query(Order).order_by(Order.created_at.desc()).all()
        print(f"✅ Загружено {len(orders)} заказов")
        
        if not orders:
            await callback.message.edit_text("📭 Нет заказов")
            return
        
        text = "📊 <b>Все заказы:</b>\n\n"
        
        status_emoji = {
            "pending": "⏳ Оформлен",
            "in_transit": "🚚 В пути",
            "cancelled": "❌ Отменён",
            "delivered": "✅ Доставлен"
        }
        
        for order in orders:
            status_text = status_emoji.get(order.status, order.status)
            text += f"<b>Заказ #{order.id}</b>\n"
            text += f"👤 User ID: {order.user_id}\n"
            text += f"📞 Телефон: {order.phone}\n"
            text += f"📍 Адрес: {order.address}\n"
            text += f"Статус: {status_text}\n"
            text += f"💰 Сумма: {order.total_price} ₽\n"
            text += f"📅 Дата: {order.created_at.strftime('%d.%m.%Y %H:%M')}\n"
            text += "━━━━━━━━━━━━━━\n\n"
        
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=orders_kb(orders))
        await state.clear()
        print("✅ Вернулись к списку заказов")
        
    finally:
        db.close()
        print("="*50 + "\n")

@router.message(F.text == "📈 Аналитика")
async def analytics(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    db = SessionLocal()
    
    try:
        total_orders = db.query(Order).count()
        completed_orders = db.query(Order).filter(Order.status == "delivered").count()
        pending_orders = db.query(Order).filter(Order.status == "pending").count()
        cancelled_orders = db.query(Order).filter(Order.status == "cancelled").count()
        
        total_revenue = 0
        orders = db.query(Order).all()
        for order in orders:
            total_revenue += order.total_price
        
        total_products = db.query(Product).count()
        
        text = f"""
📈 <b>Аналитика AlcoMarket</b>

📊 <b>Заказы:</b>
• Всего заказов: {total_orders}
• Доставлено: {completed_orders}
• Ожидают: {pending_orders}
• Отменено: {cancelled_orders}

💰 <b>Доход:</b>
• Общий доход: {total_revenue} ₽

📦 <b>Товары:</b>
• Всего товаров: {total_products}
"""
        
        await message.answer(text, parse_mode="HTML")
        
    finally:
        db.close()
# ======================== УПРАВЛЕНИЕ ТОВАРАМИ ========================

@router.message(F.text == "📦 Товары")
async def products_menu(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    await state.clear()
    await message.answer(
        "📦 <b>Управление товарами</b>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=products_menu_kb()
    )

# handlers/admin_handlers.py
@router.callback_query(F.data == "add_product")
async def add_product_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return

    await callback.answer()
    await callback.message.answer("📝 Введите название товара:")
    await state.set_state(AdminStates.add_product_name)


@router.message(AdminStates.add_product_name)
async def add_product_get_name(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    await state.update_data(product_name=message.text.strip())
    await message.answer("💰 Введите цену товара (например: 450):")
    await state.set_state(AdminStates.add_product_price)


@router.message(AdminStates.add_product_price)
async def add_product_get_price(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        price = float(message.text.replace(",", "."))
        if price < 0:
            raise ValueError("Цена не может быть отрицательной")
        await state.update_data(product_price=price)
        await message.answer("📄 Введите описание товара:")
        await state.set_state(AdminStates.add_product_description)
    except Exception:
        await message.answer("❌ Некорректная цена! Введите число (например: 450):")


@router.message(AdminStates.add_product_description)
async def add_product_get_description(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    await state.update_data(product_description=message.text.strip())
    await message.answer("📂 Выберите категорию:", reply_markup=categories_admin_kb())
    await state.set_state(AdminStates.add_product_category)


@router.callback_query(F.data.startswith("cat_add_"), AdminStates.add_product_category)
async def add_product_get_category(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return

    await callback.answer()
    try:
        parts = callback.data.split("_")
        category_id = int(parts[2])
        await state.update_data(product_category=category_id)
        await callback.message.answer("📦 Введите количество товара на складе:")
        await state.set_state(AdminStates.add_product_quantity)
    except Exception as e:
        print(f"❌ Ошибка парсинга категории: {e}")
        await callback.message.answer("❌ Ошибка выбора категории, попробуйте ещё раз.")


@router.message(AdminStates.add_product_quantity)
async def add_product_get_quantity(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        quantity = int(message.text)
        if quantity < 0:
            raise ValueError()
        await state.update_data(product_quantity=quantity)
        await message.answer("📸 Отправьте фото товара (как фото или как файл), или нажмите /skip для пропуска:")
        await state.set_state(AdminStates.add_product_photo)
    except ValueError:
        await message.answer("❌ Введите целое неотрицательное число!")


@router.message(AdminStates.add_product_photo)
async def add_product_get_photo(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    db = SessionLocal()
    try:
        data = await state.get_data()
        name = data.get("product_name")
        price = data.get("product_price")
        description = data.get("product_description")
        category_id = data.get("product_category")
        quantity = data.get("product_quantity")

        if not all([name, price is not None, description, category_id is not None, quantity is not None]):
            await message.answer("❌ Недостаточно данных для создания товара. Начните заново.")
            await state.clear()
            return

        photo_file_id = None
        # Если админ отправил фото как photo
        if message.photo:
            photo_file_id = message.photo[-1].file_id
            print(f"📸 Получено photo: {photo_file_id}")
        # Если отправил как документ (файл)
        elif getattr(message, "document", None) and getattr(message.document, "mime_type", None):
            if message.document.mime_type.startswith("image/"):
                photo_file_id = message.document.file_id
                print(f"📸 Получен document image: {photo_file_id}")
        # Если админ ввёл команду /skip текстом
        elif message.text and message.text.strip() == "/skip":
            photo_file_id = None
            print("⏭️ Фото пропущено админом")
        else:
            await message.answer("❌ Отправьте фото (как изображение или файл) или напишите /skip для пропуска.")
            return

        new_product = Product(
            category_id=category_id,
            name=name,
            price=price,
            description=description,
            quantity=quantity,
            photo_url=photo_file_id,
            is_available=True
        )
        db.add(new_product)
        db.commit()
        db.refresh(new_product)

        summary_text = (
            f"✅ Товар добавлен!\n\n"
            f"📝 Название: {new_product.name}\n"
            f"💰 Цена: {new_product.price}₽\n"
            f"📦 Кол-во: {new_product.quantity} шт.\n"
            f"📄 Описание: {new_product.description}\n"
            f"🏷️ Категория ID: {new_product.category_id}\n"
            f"🆔 ID товара: {new_product.id}"
        )
        await message.answer(summary_text)

        if new_product.photo_url:
            try:
                await message.bot.send_photo(chat_id=message.chat.id, photo=new_product.photo_url)
            except Exception as e:
                print(f"⚠️ Не удалось отправить превью фото: {e}")

        await state.clear()
    except Exception as e:
        print(f"❌ Ошибка при добавлении товара: {e}")
        import traceback; traceback.print_exc()
        try:
            db.rollback()
        except:
            pass
        await message.answer("❌ Ошибка при добавлении товара. Попробуйте ещё раз.")
        await state.clear()
    finally:
        db.close()

@router.callback_query(F.data == "edit_product")
async def edit_product_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    
    db = SessionLocal()
    
    try:
        products = db.query(Product).all()
        
        if not products:
            await callback.message.answer("❌ Нет товаров для редактирования")
            return
        
        await callback.message.answer(
            "📦 Выберите товар для редактирования:",
            reply_markup=products_list_kb(products, "edit")
        )
        await state.set_state(AdminStates.edit_product_select)
        
    finally:
        db.close()

@router.callback_query(F.data.startswith("prod_edit_"), AdminStates.edit_product_select)
async def edit_product_select(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    
    try:
        product_id = int(callback.data.split("_")[2])
        
        db = SessionLocal()
        product = db.query(Product).filter(Product.id == product_id).first()
        db.close()
        
        if not product:
            await callback.answer("❌ Товар не найден!", show_alert=True)
            return
        
        text = f"<b>Редактирование товара:</b>\n\n"
        text += f"📝 Название: {product.name}\n"
        text += f"💰 Цена: {product.price}₽\n"
        text += f"📄 Описание: {product.description}\n"
        text += f"📦 Количество: {product.quantity}\n"
        text += f"✅ В наличии: {'Да' if product.is_available else 'Нет'}\n\n"
        text += "Выберите поле для редактирования:"
        
        await callback.message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=product_edit_menu_kb(product_id)
        )
        await state.update_data(current_product_id=product_id)
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

@router.callback_query(F.data.startswith("edit_field_"))
async def edit_product_field(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    
    try:
        parts = callback.data.split("_")
        field = parts[2]
        product_id = int(parts[3])
        
        await state.update_data(edit_field=field, current_product_id=product_id)
        
        if field == "name":
            await callback.message.answer("📝 Введите новое название:")
        elif field == "price":
            await callback.message.answer("💰 Введите новую цену:")
        elif field == "description":
            await callback.message.answer("📄 Введите новое описание:")
        elif field == "quantity":
            await callback.message.answer("📦 Введите новое количество:")
        elif field == "photo":
            await callback.message.answer("📸 Отправьте новое фото:")
        elif field == "available":
            db = SessionLocal()
            product = db.query(Product).filter(Product.id == product_id).first()
            
            if product:
                product.is_available = not product.is_available
                db.commit()
                
                status = "✅ В наличии" if product.is_available else "❌ Нет в наличии"
                await callback.message.answer(f"✅ Статус изменён: {status}")
            
            db.close()
            await state.clear()
            return
        
        await state.set_state(AdminStates.edit_product_new_value)
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

@router.message(AdminStates.edit_product_new_value)
async def edit_product_save(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    db = SessionLocal()

    try:
        data = await state.get_data()
        field = data.get("edit_field")
        product_id = data.get("current_product_id")

        print(f"🔍 Редактирование: field={field}, product_id={product_id}")

        product = db.query(Product).filter(Product.id == product_id).first()

        if not product:
            print(f"❌ Товар {product_id} не найден!")
            await message.answer("❌ Товар не найден!")
            db.close()
            return

        print(f"✅ Найден товар: {product.name}")

        if field == "name":
            product.name = message.text
            result_text = f"✅ Название изменено на: {message.text}"

        elif field == "price":
            try:
                new_price = float(message.text)
                product.price = new_price
                result_text = f"✅ Цена изменена на: {new_price}₽"
            except ValueError:
                await message.answer("❌ Введите корректную цену (например: 450.50)")
                db.close()
                await state.clear()
                return

        elif field == "description":
            product.description = message.text
            result_text = f"✅ Описание изменено на: {message.text}"

        elif field == "quantity":
            try:
                new_quantity = int(message.text)
                product.quantity = new_quantity
                result_text = f"✅ Количество изменено на: {new_quantity} шт."
            except ValueError:
                await message.answer("❌ Введите целое число!")
                db.close()
                await state.clear()
                return

        elif field == "photo":
            file_id = None

            # Если прислали как photo (телеграм делает сжатие/размеры)
            if message.photo:
                file_id = message.photo[-1].file_id
                print(f"📸 Получено photo: {file_id}")

            # Если прислали как документ (например исходник .jpg/.png)
            elif getattr(message, "document", None) and getattr(message.document, "mime_type", None):
                if message.document.mime_type.startswith("image/"):
                    file_id = message.document.file_id
                    print(f"📸 Получен document image: {file_id}")

            if not file_id:
                await message.answer("❌ Отправьте изображение (как фото или как файл изображения)!")
                db.close()
                await state.clear()
                return

            product.photo_url = file_id
            result_text = "✅ Фото изменено!"

        else:
            await message.answer("❌ Неизвестное поле!")
            db.close()
            await state.clear()
            return

        db.commit()
        print(f"✅ Товар сохранён в БД (ID: {product.id})")

        # Подтверждаем изменение админу. Для фото отправим превью.
        if field == "photo":
            try:
                await message.answer(result_text)
                await message.bot.send_photo(chat_id=message.chat.id, photo=product.photo_url)
            except Exception as e:
                print(f"⚠️ Не удалось показать фото: {e}")
                await message.answer(result_text)
        else:
            await message.answer(result_text)

        await state.clear()

    except Exception as e:
        print(f"❌ ОШИБКА в edit_product_save: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        await message.answer("❌ Ошибка при сохранении!")
    finally:
        db.close()

@router.callback_query(F.data == "delete_product")
async def delete_product_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    
    db = SessionLocal()
    
    try:
        products = db.query(Product).all()
        
        if not products:
            await callback.message.answer("❌ Нет товаров для удаления")
            return
        
        await callback.message.answer(
            "🗑️ Выберите товар для удаления:",
            reply_markup=products_list_kb(products, "delete")
        )
        await state.set_state(AdminStates.delete_product_select)
        
    finally:
        db.close()

@router.callback_query(F.data.startswith("prod_delete_"), AdminStates.delete_product_select)
async def delete_product_confirm(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    
    try:
        product_id = int(callback.data.split("_")[2])
        
        db = SessionLocal()
        product = db.query(Product).filter(Product.id == product_id).first()
        
        if not product:
            await callback.answer("❌ Товар не найден!", show_alert=True)
            db.close()
            return
        
        product_name = product.name
        
        db.delete(product)
        db.commit()
        db.close()
        
        print(f"🗑️ Товар удалён: {product_name} (ID: {product_id})")
        
        await callback.message.answer(f"✅ Товар '{product_name}' удалён!")
        await state.clear()
        
    except Exception as e:
        print(f"❌ Ошибка при удалении: {e}")
        await callback.answer("❌ Ошибка при удалении!", show_alert=True)

@router.callback_query(F.data == "back_to_products")
async def back_to_products(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    await callback.message.edit_text(
        "📦 <b>Управление товарами</b>\n\nВыберите действие:",
        parse_mode="HTML",
        reply_markup=products_menu_kb()
    )
    await state.clear()

@router.callback_query(F.data == "back_to_admin")
async def back_to_admin(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    
    await callback.answer()
    await callback.message.edit_text(
        "🔐 Админ-панель AlcoMarket\n\nВыберите действие:",
        reply_markup=admin_menu_kb()
    )
    await state.clear()

@router.message(F.text == "⬅️ Выход")
async def admin_exit(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    await message.answer("👋 Вы вышли из админ-панели")
    await state.clear()