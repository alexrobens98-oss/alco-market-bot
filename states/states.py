from aiogram.fsm.state import State, StatesGroup

class UserStates(StatesGroup):
    main_menu = State()
    categories = State()
    product_detail = State()
    checkout = State()
    enter_phone = State()
    enter_address = State()

class AdminStates(StatesGroup):
    # Заказы
    enter_cancel_reason = State()
    
    # Товары
    add_product_name = State()
    add_product_price = State()
    add_product_description = State()
    add_product_category = State()
    add_product_quantity = State()
    add_product_photo = State()
    
    # Редактирование товара
    edit_product_select = State()
    edit_product_choose_field = State()
    edit_product_new_value = State()
    
    # Удаление товара
    delete_product_select = State()