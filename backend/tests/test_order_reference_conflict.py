from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.exceptions import ConflictException
from src.app.model.customers import Customer
from src.app.model.delivery_address import Address
from src.app.model.enums import PropertyLocationLabel
from src.app.model.food_item import FoodItem
from src.app.schema.order_item_link import OrderItemCreate
from src.app.schema.orders import OrderCreate
from src.app.service.order_service import create_order


@pytest.mark.asyncio
async def test_create_order_maps_integrity_error_to_conflict() -> None:
    customer = Customer(
        id=1,
        name="Customer",
        phone="1234567",
        is_active=True,
        created_at=datetime(2026, 12, 3),
        updated_at=datetime(2026, 12, 3),
    )
    address = Address(
        id=1,
        customer_id=1,
        label=PropertyLocationLabel.HOME,
        street="1 Main Street",
        town="Town",
        city="City",
        postal_code="AB1 2CD",
    )
    food_item = FoodItem(
        id=1,
        name="Pizza",
        price=Decimal("3.45"),
        is_available=True,
    )
    db = AsyncMock(spec=AsyncSession)
    db.get.side_effect = [customer, address]
    query_result = Mock()
    query_result.scalars.return_value.all.return_value = [food_item]
    db.execute.return_value = query_result
    db.flush.side_effect = IntegrityError(
        "INSERT INTO orders",
        {},
        Exception("UNIQUE constraint failed: orders.reference"),
    )
    payload = OrderCreate(
        customer_id=1,
        address_id=1,
        reference="ORDER-123",
        items=[OrderItemCreate(food_item_id=1, quantity=1)],
    )

    with pytest.raises(ConflictException, match="reference may already be in use"):
        await create_order(db, payload)

    db.rollback.assert_awaited_once()
