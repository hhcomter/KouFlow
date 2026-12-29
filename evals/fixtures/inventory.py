def deduct(stock, item, count):
    """Return True if stock is deducted. Mutates dict."""
    if count <= 0:
        return False
    if stock.get(item, 0) == 0:
        return False
    stock[item] -= count
    return True
