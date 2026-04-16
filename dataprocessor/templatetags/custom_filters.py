from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    """Сөздіктен элементті алу фильтрі."""
    if isinstance(dictionary, dict):
        return dictionary.get(key, '')
    return ''
