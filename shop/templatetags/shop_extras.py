from decimal import ROUND_HALF_UP, Decimal

from django import template

register = template.Library()


@register.filter
def inr(value):
    """Format a stored rupee amount (INR) for display."""
    if value is None:
        return '—'
    try:
        rupees = Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:
        return value
    return f'₹{rupees:,.2f}'
