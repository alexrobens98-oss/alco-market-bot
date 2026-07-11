from sqlalchemy import create_engine, Column, Integer, String, Float, Text, DateTime, Boolean, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import DATABASE_URL

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Category(Base):
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(Text, nullable=True)

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, index=True)
    name = Column(String, index=True)
    price = Column(Float)
    description = Column(Text)
    photo_url = Column(String, nullable=True)
    quantity = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, index=True)
    phone = Column(String)
    address = Column(String)
    status = Column(String, default="pending")  # pending, in_transit, cancelled, delivered
    cancel_reason = Column(String, nullable=True)  # причина отмены
    created_at = Column(DateTime, default=datetime.utcnow)
    total_price = Column(Float)

class OrderItem(Base):
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, index=True)
    product_id = Column(Integer, index=True)
    quantity = Column(Integer)
    price = Column(Float)

class Cart(Base):
    __tablename__ = "carts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(BigInteger, index=True)  # ИЗМЕНЕНО на BigInteger
    product_id = Column(Integer, index=True)
    quantity = Column(Integer, default=1)

# Создаём все таблицы
Base.metadata.create_all(bind=engine)