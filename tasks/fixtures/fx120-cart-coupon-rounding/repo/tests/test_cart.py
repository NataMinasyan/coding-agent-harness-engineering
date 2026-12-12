from cart.cart import Cart


def test_subtotal_adds_lines():
    c = Cart()
    c.add("pen", 150, 2)
    c.add("book", 1200)
    assert c.subtotal() == 1500


def test_total_without_coupon():
    c = Cart()
    c.add("pen", 150, 2)
    c.add("book", 1200)
    assert c.total() == 1500


def test_ten_percent_coupon_on_a_round_amount():
    c = Cart()
    c.add("lamp", 2000)
    c.apply_coupon(10)
    assert c.total() == 1800


def test_fifty_percent_coupon():
    c = Cart()
    c.add("a", 1000)
    c.add("b", 500)
    c.apply_coupon(50)
    assert c.total() == 750
