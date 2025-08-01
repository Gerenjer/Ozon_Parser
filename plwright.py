import time
import random

from playwright.sync_api import sync_playwright


class OzonParse:
    def __init__(self, keyword: str, product_count: int = None):  # Добавляем параметр product_count
        self.keyword = keyword
        self.products = []
        self.product_count = product_count if product_count else None  # Сохраняем количество товаров

    def get_products_data(self):
        try:
            cards_selector = '[data-widget^="searchResults"]'
            self.page.wait_for_selector(cards_selector, timeout=20000)
            time.sleep(3)

            seen_urls = set()
            product_cards = self.page.query_selector_all('a[href*="/product/"]')

            for card in product_cards:
                try:
                    # Получаем ссылку
                    href = card.get_attribute('href')
                    if not href:  # Пропускаем если нет ссылки
                        continue

                    # Формируем полный URL
                    full_url = f"https://www.ozon.ru{href}" if not href.startswith('http') else href

                    # Проверяем на дубликат
                    if full_url in seen_urls:
                        continue

                    seen_urls.add(full_url)

                    # Ищем изображение
                    img_element = card.query_selector('img[src]')
                    img_url = img_element.get_attribute('src') if img_element else None

                    # Добавляем только если есть ссылка
                    self.products.append({
                        'url': full_url,
                        'image_url': img_url
                    })

                except Exception as e:
                    print(f"Ошибка при обработке карточки: {str(e)}")
                    continue

            return len(self.products)
        except Exception as e:
            print(f"Ошибка при получении данных: {str(e)}")
            self.page.screenshot(path="debug.png")
            return 0

    def parse(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=False,
                slow_mo=50,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process'
                ]
            )

            # Расширенные настройки контекста
            self.context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
                locale='ru-RU',
                timezone_id='Europe/Moscow',
                geolocation={'latitude': 55.7558, 'longitude': 37.6173},
                permissions=['geolocation'],
                extra_http_headers={
                    'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7'
                }
            )

            self.page = self.context.new_page()
            # Заменить часть с поиском на:
            try:
                self.page.goto('https://www.ozon.ru', wait_until='networkidle', timeout=40000)
                time.sleep(3)

                # Ожидаем появление поля поиска
                search_input = self.page.wait_for_selector('[placeholder="Искать на Ozon"]', timeout=10000)
                if not search_input:
                    raise Exception("Поле поиска не найдено")

                # Эмуляция человеческого ввода
                search_input.click()
                for char in self.keyword:
                    search_input.type(char, delay=random.uniform(100, 200))
                time.sleep(1)
                search_input.press('Enter')

                # Ждем редиректа на страницу поиска
                time.sleep(5)

                # Убеждаемся что мы на странице поиска
                current_url = self.page.url
                if '/search' not in current_url:
                    raise Exception("Не удалось перейти на страницу поиска")

                # Прокрутка для загрузки товаров
                for _ in range(5):  # Увеличиваем количество прокруток
                    self.page.mouse.wheel(0, random.randint(300, 500))
                    time.sleep(1.5)

                products_count = self.get_products_data()
                print(f"\nНайдено товаров: {products_count}")

                if self.products:
                    # Определяем количество товаров для вывода
                    display_count = min(self.product_count, len(self.products)) if self.product_count else len(
                        self.products)
                    for i, product in enumerate(self.products[:display_count], 1):
                        print(f"\n№{i}")
                        print(f"URL: {product['url']}")
                        print(f"Photo: {product['image_url'] or 'No photo'}")

            except Exception as e:
                print(f"Ошибка: {str(e)}")
                self.page.screenshot(path="error.png")
            finally:
                browser.close()


if __name__ == '__main__':
    keyword = input('Введите название продукта на Ozon интересующего вас: ')
    try:
        count = int(input('Введите количество товаров для показа (Enter для всех): ') or 0)
        count = count if count > 0 else None
    except ValueError:
        count = None

    parser = OzonParse(keyword, count)
    parser.parse()


