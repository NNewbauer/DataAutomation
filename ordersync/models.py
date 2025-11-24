from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

# ---------- SQLAlchemy setup ----------

Base = declarative_base()

# Make sure the DB lives in the project /data folder, regardless of cwd
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "erp.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(
    DATABASE_URL,
    echo=False,   # set True if you want to see raw SQL
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)



# ---------- ORM models ----------

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    shipping_address = Column(String, nullable=True)

    orders = relationship("Order", back_populates="customer")

    def __repr__(self) -> str:
        return f"<Customer id={self.id} email={self.email!r}>"


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    unit_price = Column(Float, nullable=False)

    order_lines = relationship("OrderLine", back_populates="product")

    def __repr__(self) -> str:
        return f"<Product id={self.id} sku={self.sku!r}>"


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    external_order_id = Column(String, unique=True, index=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    order_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    status = Column(String, nullable=False, default="paid")
    total_amount = Column(Float, nullable=False, default=0.0)

    customer = relationship("Customer", back_populates="orders")
    lines = relationship("OrderLine", back_populates="order", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Order id={self.id} external={self.external_order_id!r}>"


class OrderLine(Base):
    __tablename__ = "order_lines"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)

    order = relationship("Order", back_populates="lines")
    product = relationship("Product", back_populates="order_lines")

    __table_args__ = (
        # optional: don't allow duplicate product lines per order
        UniqueConstraint("order_id", "product_id", name="uq_order_product"),
    )

    def __repr__(self) -> str:
        return f"<OrderLine id={self.id} order_id={self.order_id}>"


# ---------- DB init + helper functions ----------

def init_db() -> None:
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)


def get_session():
    """Convenience helper to get a new session."""
    return SessionLocal()


# Upsert helpers -----------------------

def upsert_customer(session, *, email: str, name: str, shipping_address: Optional[str] = None) -> Customer:
    """
    Find existing customer by email or create a new one.
    """
    customer = session.query(Customer).filter_by(email=email).one_or_none()
    if customer:
        # update any fields you care about
        customer.name = name
        if shipping_address:
            customer.shipping_address = shipping_address
    else:
        customer = Customer(
            email=email,
            name=name,
            shipping_address=shipping_address,
        )
        session.add(customer)

    session.flush()  # assigns id if new
    return customer


def upsert_product(session, *, sku: str, name: str, unit_price: float) -> Product:
    """
    Find existing product by SKU or create a new one.
    """
    product = session.query(Product).filter_by(sku=sku).one_or_none()
    if product:
        product.name = name
        product.unit_price = unit_price
    else:
        product = Product(
            sku=sku,
            name=name,
            unit_price=unit_price,
        )
        session.add(product)

    session.flush()
    return product


def insert_order_with_lines(
    session,
    *,
    external_order_id: str,
    customer: Customer,
    order_date: datetime,
    status: str,
    line_items: list[dict],
) -> Order:
    """
    Insert an order + its lines in one go.

    line_items: list of dicts with keys:
      - product (Product instance)
      - quantity (int)
      - unit_price (float)
    """
    existing = session.query(Order).filter_by(external_order_id=external_order_id).one_or_none()
    if existing:
        # optionally, skip or update
        return existing

    order = Order(
        external_order_id=external_order_id,
        customer=customer,
        order_date=order_date,
        status=status,
        total_amount=0.0,  # will compute
    )

    total = 0.0
    for item in line_items:
        product = item["product"]
        qty = int(item["quantity"])
        unit_price = float(item["unit_price"])
        line_total = qty * unit_price

        line = OrderLine(
            order=order,
            product=product,
            quantity=qty,
            unit_price=unit_price,
            line_total=line_total,
        )
        total += line_total

    order.total_amount = total

    session.add(order)
    session.flush()
    return order
