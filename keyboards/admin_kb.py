from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# Главное меню админа
def admin_menu_kb():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Заказы")],
            [KeyboardButton(text="📦 Товары"), KeyboardButton(text="📈 Аналитика")],
            [KeyboardButton(text="⬅️ Выход")]
        ],
        resize_keyboard=True
    )
    return kb

# Меню управления товарами
def products_menu_kb():
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить товар", callback_data="add_product")],
            [InlineKeyboardButton(text="✏️ Редактировать товар", callback_data="edit_product")],
            [InlineKeyboardButton(text="🗑️ Удалить товар", callback_data="delete_product")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_admin")]
        ]
    )
    return kb

# Список товаров для выбора
def products_list_kb(products, action="select"):
    buttons = []
    
    for product in products:
        text = f"📦 {product.name} - {product.price}₽"
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"prod_{action}_{product.id}")])
    
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_products")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    return kb

# Выбор категории при добавлении товара
# keyboards/admin_kb.py
def categories_admin_kb():
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🍷 Вины и игристое", callback_data="cat_add_1")],
            [InlineKeyboardButton(text="🍺 Пиво", callback_data="cat_add_2")],
            [InlineKeyboardButton(text="🥃 Крепкий алкоголь", callback_data="cat_add_3")],
            [InlineKeyboardButton(text="🍿 Снеки", callback_data="cat_add_4")],
            [InlineKeyboardButton(text="🥤 Безалкогольные напитки", callback_data="cat_add_5")],
            [InlineKeyboardButton(text="🚬 Сигареты и стики", callback_data="cat_add_6")],
            [InlineKeyboardButton(text="⚡ Энергетические напитки", callback_data="cat_add_7")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_products")]
        ]
    )
    return kb

# Список заказов
def orders_kb(orders):
    buttons = []
    
    for order in orders:
        status_emoji = {
            "pending": "⏳",
            "in_transit": "🚚",
            "cancelled": "❌",
            "delivered": "✅"
        }
        
        emoji = status_emoji.get(order.status, "❓")
        text = f"{emoji} Заказ #{order.id} - {order.total_price}₽"
        
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"order_{order.id}")])
    
    buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_orders")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    return kb

# Действия с заказом
def order_actions_kb(order_id, current_status):
    buttons = []
    
    if current_status != "delivered":
        buttons.append([InlineKeyboardButton(text="✅ Доставлен", callback_data=f"order_change_delivered_{order_id}")])
    
    if current_status != "in_transit":
        buttons.append([InlineKeyboardButton(text="🚚 В пути", callback_data=f"order_change_in_transit_{order_id}")])
    
    if current_status != "cancelled":
        buttons.append([InlineKeyboardButton(text="❌ Отменить", callback_data=f"order_change_cancelled_{order_id}")])
    
    buttons.append([InlineKeyboardButton(text="🗑️ Удалить заказ", callback_data=f"order_delete_{order_id}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_orders")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    return kb

# Меню редактирования товара
def product_edit_menu_kb(product_id):
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Название", callback_data=f"edit_field_name_{product_id}")],
            [InlineKeyboardButton(text="💰 Цена", callback_data=f"edit_field_price_{product_id}")],
            [InlineKeyboardButton(text="📄 Описание", callback_data=f"edit_field_description_{product_id}")],
            [InlineKeyboardButton(text="📦 Количество", callback_data=f"edit_field_quantity_{product_id}")],
            [InlineKeyboardButton(text="📸 Фото", callback_data=f"edit_field_photo_{product_id}")],
            [InlineKeyboardButton(text="❌ Нет в наличии", callback_data=f"edit_field_available_{product_id}")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_products")]
        ]
    )
    return kb