import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from config import BOT_TOKEN
from handlers import user_handlers, admin_handlers
from database.models import Base, engine

# Включаем логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Создаём таблицы в БД
Base.metadata.create_all(bind=engine)

# Инициализируем бот и диспетчер
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Регистрируем роутеры
dp.include_router(admin_handlers.router)  # Админ ПЕРВЫМ
dp.include_router(user_handlers.router)   # Пользователь ВТОРЫМ

async def main():
    """Главная функция"""
    logger.info("🤖 Бот запущен!")
    logger.info("Бот слушает команды...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except KeyboardInterrupt:
        logger.info("❌ Бот остановлен")
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())