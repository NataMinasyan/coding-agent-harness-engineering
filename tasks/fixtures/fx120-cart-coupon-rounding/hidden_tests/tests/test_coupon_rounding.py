from cart.cart import Cart
from cart.pricing import apply_percent


def test_coupon_is_applied_to_the_whole_subtotal():
    c = Cart()
    for name in "abc":
        c.add(name, 105)
    c.apply_coupon(10)
    assert c.total() == 283


def test_percent_rounds_half_up():
    assert apply_percent(5, 10) == 1
    assert apply_percent(105, 10) == 11
    assert apply_percent(1000, 15) == 150
