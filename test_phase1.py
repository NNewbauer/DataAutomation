from datetime import datetime

from ordersync.models import (
    init_db,
    get_session,
    upsert_customer,
    upsert_product,
    insert_order_with_lines,
)


def main():
    init_db()
    session = get_session()

    # 1) Upsert a customer
    customer = upsert_customer(
        session,
        email="jane@example.com",
        name="Jane Doe",
        shipping_address="123 Main St, St Louis, MO",
    )

    # 2) Upsert some products
    dog_food = upsert_product(
        session,
        sku="DOG-FOOD-XL",
        name="Extra Large Dog Food",
        unit_price=39.99,
    )
    cat_toy = upsert_product(
        session,
        sku="CAT-TOY-01",
        name="Cat Toy",
        unit_price=5.99,
    )

    # 3) Insert an order with lines
    order = insert_order_with_lines(
        session,
        external_order_id="WEB-12345",
        customer=customer,
        order_date=datetime.utcnow(),
        status="paid",
        line_items=[
            {"product": dog_food, "quantity": 2, "unit_price": dog_food.unit_price},
            {"product": cat_toy, "quantity": 1, "unit_price": cat_toy.unit_price},
        ],
    )

    session.commit()

    print("Created customer:", customer)
    print("Created order:", order)
    for line in order.lines:
        print("  Line:", line.product.sku, line.quantity, line.line_total)

    session.close()


if __name__ == "__main__":
    main()
