from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    if dictionary:
        return dictionary.get(key)
    return None

@register.filter
def indian_amount(value):
    """Format a rupee amount using lakh/crore digit grouping."""
    from decimal import Decimal, InvalidOperation
    try:
        amount = Decimal(str(value))
        if not amount.is_finite():
            return value
        whole, fraction = format(abs(amount), ".2f").split(".")
        tail, head = whole[-3:], whole[:-3]
        groups = []
        while head:
            groups.insert(0, head[-2:])
            head = head[:-2]
        return ("-" if amount < 0 else "") + ",".join(groups + [tail]) + "." + fraction
    except (InvalidOperation, ValueError, TypeError):
        return value
