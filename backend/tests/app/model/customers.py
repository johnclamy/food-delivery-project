from src.app.model.customers import Customer

def test_customer_model() -> None:
    customer = Customer(
        name="John Doe",
        phone="123-456-7890",
        email="john.doe@example.com",
    )

    assert customer.name == "John Doe"
    assert customer.is_active is True
