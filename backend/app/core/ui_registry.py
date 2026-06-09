REGISTERED_NAV_ITEMS = []

REGISTERED_PAGES = []

REGISTERED_WIDGETS = []


def register_nav_item(item):
    REGISTERED_NAV_ITEMS.append(item)


def register_page(page):
    REGISTERED_PAGES.append(page)


def register_widget(widget):
    REGISTERED_WIDGETS.append(widget)