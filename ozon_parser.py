import json
import time
import re
from datetime import datetime
from typing import Dict, Any

try:
    import undetected_chromedriver as uc
    from bs4 import BeautifulSoup
except ImportError:
    print("Пожалуйста, установите зависимости: pip install -r requirements.txt")
    exit(1)

def parse_ozon_search(query: str, sku: str) -> Dict[str, Any]:
    """
    Основная логика парсинга поисковой выдачи Ozon для нахождения позиции SKU.
    """
    options = uc.ChromeOptions()
    # options.add_argument('--headless') # Headless часто детектится Ozon. Оставим оконный режим для надежности ТЗ.
    
    # Для обхода иногда помогает рандомизация окна, user-agent'а
    driver = uc.Chrome(options=options)
    
    result = {
        "query": query,
        "sku": sku,
        "position": "not_found",
        "page": 1,
        "total_checked": 0,
        "timestamp": datetime.now().isoformat(timespec='seconds')
    }

    try:
        current_page = 1
        total_checked = 0
        max_positions = 100
        found = False

        while total_checked < max_positions and not found:
            url = f"https://www.ozon.ru/search/?page={current_page}&text={query}"
            driver.get(url)
            
            # Ждём первичной загрузки страницы
            time.sleep(5)
            
            # Плавный скролл вниз, чтобы Ozon подгрузил карточки товаров (lazy-loading)
            # Делаем это медленно, имитируя человека
            for i in range(1, 6):
                driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {i/5});")
                time.sleep(1)
            time.sleep(2)
            
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            
            # Ищем все ссылки, ведущие на карточки товаров
            product_links = soup.find_all('a', href=re.compile(r'/product/.+/?'))
            
            seen_skus = set()
            ordered_skus = []
            
            for link in product_links:
                href = link.get('href', '')
                # Ищем SKU в URL товара
                match = re.search(r'-(\d+)(?:/|\?|$)', href)
                if match:
                    current_sku = match.group(1)
                    if current_sku not in seen_skus:
                        seen_skus.add(current_sku)
                        ordered_skus.append(current_sku)
            
            if not ordered_skus:
                print(f"[!] Внимание: На странице {current_page} не найдены товары. Возможна капча.")
                break

            for item_sku in ordered_skus:
                total_checked += 1
                if total_checked > max_positions:
                    break
                    
                if item_sku == sku:
                    result["position"] = total_checked
                    result["page"] = current_page
                    found = True
                    break
            
            if not found:
                current_page += 1
            
            # Задержка перед следующей страницей (Rate-limiting)
            time.sleep(3) 

    except Exception as e:
        print(f"Ошибка при парсинге: {str(e)}")
    finally:
        result["total_checked"] = total_checked
        driver.quit()
        
    return result

def run_sustainability_test():
    """
    Часть 2. Устойчивость.
    Запуск скрипта 3 раза подряд с интервалом в 30 секунд.
    """
    print("=== Запуск теста устойчивости (Часть 2) ===")
    
    # 3 любых поисковых запроса
    tests = [
        {"query": "нож туристический", "sku": "936655180"}, # SKU взяты случайные для демо
        {"query": "кофемолка", "sku": "12345678"},
        {"query": "коврик для мыши", "sku": "87654321"}
    ]
    
    for i, test in enumerate(tests, 1):
        print(f"\n[Запуск {i}/3] Запрос: '{test['query']}', SKU: '{test['sku']}'")
        res = parse_ozon_search(test['query'], test['sku'])
        print(json.dumps(res, ensure_ascii=False, indent=4))
        
        if i < len(tests):
            print("Ожидание 30 секунд (safe limit) перед следующим запуском...")
            time.sleep(30)
            
    print("\n=== Тест устойчивости завершён ===")

if __name__ == "__main__":
    print("Тестовое задание Python-разработчик: Парсер Ozon")
    print("1. Парсер поисковой выдачи (Часть 1)")
    print("2. Проверка на устойчивость к блокировкам (Часть 2)")
    
    choice = input("Выберите действие (1 или 2): ").strip()
    
    if choice == '1':
        query = input("Введите поисковый запрос (например, 'нож туристический'): ").strip()
        sku = input("Введите артикул (SKU) товара: ").strip()
        print("\nЗапуск браузера и парсинг... Пожалуйста, подождите (не закрывайте открывшееся окно).")
        result_json = parse_ozon_search(query, sku)
        print("\nФормат вывода — JSON:\n")
        print(json.dumps(result_json, ensure_ascii=False, indent=4))
    elif choice == '2':
        run_sustainability_test()
    else:
        print("Ошибка: неверный ввод.")
