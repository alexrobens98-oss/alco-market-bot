from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# Главное меню
def main_menu_kb():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Меню")],
            [KeyboardButton(text="🛒 Корзина"), KeyboardButton(text="📦 Статус заказа")],
            [KeyboardButton(text="💬 Поддержка")]
        ],
        resize_keyboard=True
    )
    return kb

# Категории
# keyboards/user_kb.py
def categories_kb():
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🍷 Вины и игристое", callback_data="cat_1")],
            [InlineKeyboardButton(text="🍺 Пиво", callback_data="cat_2")],
            [InlineKeyboardButton(text="🥃 Крепкий алкоголь", callback_data="cat_3")],
            [InlineKeyboardButton(text="🍿 Снеки", callback_data="cat_4")],
            [InlineKeyboardButton(text="🥤 Безалкогольные напитки", callback_data="cat_5")],
            [InlineKeyboardButton(text="🚬 Сигареты и стики", callback_data="cat_6")],
            [InlineKeyboardButton(text="⚡ Энергетические напитки", callback_data="cat_7")],
            [InlineKeyboardButton(text="⬅️ Назад в главное меню", callback_data="back_to_main_menu")]
        ]
    )
    return kb

# Товары
def product_kb(product_id, has_prev=False, has_next=True):
    first_row = []
    
    # Первая строка: Назад | Далее
    if has_prev:
        first_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data="prev_product"))
    if has_next:
        first_row.append(InlineKeyboardButton(text="Далее ➡️", callback_data="next_product"))
    
    # Если нет ни назад ни далее, добавляем пустую строку
    if not first_row:
        first_row = [InlineKeyboardButton(text=" ", callback_data="empty")]
    
    buttons = [
        first_row,
        [InlineKeyboardButton(text="🛒 В корзину", callback_data=f"add_cart_{product_id}")],
        [InlineKeyboardButton(text="⬅️ К категориям", callback_data="back_to_categories")]
    ]
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    return kb

# Корзина с кнопками управления товарами
def cart_kb_with_items(cart_items_data):
    """
    cart_items_data - список кортежей (product_id, quantity)
    """
    buttons = []
    
    # Добавляем кнопки управления для каждого товара
    for product_id, quantity in cart_items_data:
        buttons.append([
            InlineKeyboardButton(text="➖", callback_data=f"cart_minus_{product_id}"),
            InlineKeyboardButton(text=f"x{quantity}", callback_data="empty"),
            InlineKeyboardButton(text="➕", callback_data=f"cart_plus_{product_id}"),
            InlineKeyboardButton(text="🗑️", callback_data=f"cart_delete_{product_id}")
        ])
    
    # Добавляем кнопки действий
    buttons.append([InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout")])
    buttons.append([InlineKeyboardButton(text="➕ Продолжить покупки", callback_data="continue_shopping")])
    buttons.append([InlineKeyboardButton(text="🗑️ Очистить корзину", callback_data="clear_cart")])
    
    kb = InlineKeyboardMarkup(inline_keyboard=buttons)
    return kb

# Корзина (пуста)
def cart_kb():
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout")],
            [InlineKeyboardButton(text="➕ Продолжить покупки", callback_data="continue_shopping")],
            [InlineKeyboardButton(text="🗑️ Очистить корзину", callback_data="clear_cart")]
        ]
    )
    return kb