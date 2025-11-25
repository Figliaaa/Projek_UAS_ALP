# This file can be used for cart utilities if needed
def get_cart_total(cart_items):
    return sum(float(item['price']) for item in cart_items)
