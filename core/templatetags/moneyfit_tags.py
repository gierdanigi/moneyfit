"""커스텀 템플릿 필터"""
from django import template

register = template.Library()


@register.filter
def won(value):
    """숫자 → '1,250,000원' 포맷"""
    try:
        return f"{int(value):,}원"
    except (ValueError, TypeError):
        return value


@register.filter
def won_short(value):
    """숫자 → '125만원' 단위 (만원 단위)"""
    try:
        v = int(value)
        if v >= 10000:
            return f"{v // 10000:,}만원"
        return f"{v:,}원"
    except (ValueError, TypeError):
        return value


@register.filter
def stars(value):
    """난이도 1~3 → ★ 표시"""
    try:
        return "★" * int(value) + "☆" * (3 - int(value))
    except (ValueError, TypeError):
        return ""


@register.filter
def abs_val(value):
    """절댓값"""
    try:
        return abs(int(value))
    except (ValueError, TypeError):
        return value


@register.filter
def percentage(part, whole):
    """퍼센트 계산"""
    try:
        if whole == 0:
            return 0
        return round((part / whole) * 100, 1)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0
