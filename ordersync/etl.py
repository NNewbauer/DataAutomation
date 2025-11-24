# ordersync/etl.py
from __future__ import annotations

from datetime import datetime

from .api_client import fetch_new_orders
from .models import (
    init_db,
    get_session,
    upsert_customer,
    upsert_product,
    insert_order_with_lines,
)

from .logging_config import setup_logging

logger = setup_logging()

def process_orders() -> None:
    """ETL process: fetch, transform, and load orders into the ERP database."""

    logger.info("Starting ETL process")

    init_db()
    session = get_session()

    external_orders = fetch_new_orders()
    logger.info(f"Fetched {len(external_orders)} new orders")
    processed_count = 0

    try:
        for ext_order in external_orders:
            order_id = ext_order.get("orderId", "<unknown>")
            logger.info(f"Processing external order: {order_id}")
            
            # ----- 1) Transform + upsert customer -----
            customer_data = ext_order["customer"]
            customer = upsert_customer(
                session,
                email=customer_data["email"],
                name=customer_data["name"],
                shipping_address=customer_data.get("shippingAddress"),
            )

            # ----- 2) Transform + upsert products & build line_items -----
            line_items = []
            for item in ext_order["items"]:
                product = upsert_product(
                    session,
                    sku=item["sku"],
                    name=item["name"],
                    unit_price=float(item["unitPrice"]),
                )

                line_items.append(
                    {
                        "product": product,
                        "quantity": int(item["qty"]),
                        "unit_price": float(item["unitPrice"]),
                    }
                )

            # ----- 3) Parse order-level fields -----
            external_order_id = ext_order["orderId"]
            status = ext_order.get("status", "paid")

            order_date_raw = ext_order["orderDate"]
            # Handle the "Z" timezone suffix by converting to +00:00
            order_date = datetime.fromisoformat(order_date_raw.replace("Z", "+00:00"))

            # ----- 4) Insert order + lines into ERP DB -----
            insert_order_with_lines(
                session,
                external_order_id=external_order_id,
                customer=customer,
                order_date=order_date,
                status=status,
                line_items=line_items,
            )

            processed_count += 1
            logger.info(f"Successfully processed order: {order_id}")

        # Commit everything if all went well
        session.commit()
        print(f"Processed {processed_count} orders into ERP DB.")

    except Exception as e:
        session.rollback()
        logger.error(f"Error processing orders: {e}")
        raise

    finally:
        session.close()


def main() -> None:
    process_orders()


if __name__ == "__main__":
    main()
