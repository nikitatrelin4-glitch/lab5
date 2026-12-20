from playwright.sync_api import Page, expect

BASE_URL = "https://www.saucedemo.com/"


def login(page: Page, username: str = "standard_user", password: str = "secret_sauce") -> None:
    page.goto(BASE_URL, wait_until="domcontentloaded")
    page.locator('[data-test="username"]').fill(username)
    page.locator('[data-test="password"]').fill(password)
    page.locator('[data-test="login-button"]').click()


def test_login_page_is_displayed(page: Page) -> None:
    """Задание 2: проверка отображения элементов формы авторизации."""
    page.goto(BASE_URL, wait_until="domcontentloaded")
    expect(page.locator('[data-test="username"]')).to_be_visible()
    expect(page.locator('[data-test="password"]')).to_be_visible()
    expect(page.locator('[data-test="login-button"]')).to_be_visible()


def test_successful_login(page: Page) -> None:
    """Задание 3: успешная авторизация и переход в каталог."""
    login(page)
    expect(page).to_have_url(f"{BASE_URL}inventory.html")
    expect(page.locator('[data-test="inventory-container"]')).to_be_visible()


def test_add_product_to_cart(page: Page) -> None:
    """Задание 4: каталог доступен, товар добавляется в корзину."""
    login(page)
    expect(page.locator('[data-test="inventory-container"]')).to_be_visible()
    page.locator('[data-test="add-to-cart-sauce-labs-backpack"]').click()
    expect(page.locator('[data-test="shopping-cart-badge"]')).to_have_text("1")


def test_product_is_displayed_in_cart(page: Page) -> None:
    """Задание 5: добавленный товар отображается в корзине."""
    login(page)
    page.locator('[data-test="add-to-cart-sauce-labs-backpack"]').click()
    expect(page.locator('[data-test="shopping-cart-badge"]')).to_have_text("1")
    page.locator('[data-test="shopping-cart-link"]').click()
    expect(page).to_have_url(f"{BASE_URL}cart.html")
    expect(page.locator('.cart_item [data-test="inventory-item-name"]')).to_have_text(
        "Sauce Labs Backpack"
    )


def test_login_with_invalid_password(page: Page) -> None:
    """Задание 6: негативный сценарий — неверный пароль."""
    login(page, password="wrong_password")
    expect(page.locator('[data-test="error"]')).to_be_visible()
    expect(page.locator('[data-test="error"]')).to_contain_text(
        "Username and password do not match"
    )
