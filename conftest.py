import threading
import time
import json
import random
import string
import pytest
import allure
from fake_api import app
from api_client import CourierAPIClient
from dotenv import load_dotenv

load_dotenv()

# --- Существующая фикстура (НЕ МЕНЯЕТСЯ) ---
@pytest.fixture(scope="session")
def fake_server():
    """Запускает fake_api на порту 5001."""
    server_thread = threading.Thread(
        target=app.run,
        kwargs={"port": 5001, "debug": False, "use_reloader": False},
        daemon=True,
    )
    server_thread.start()
    time.sleep(0.5)
    yield


# --- НОВЫЕ фикстуры для изоляции тестов ---

@pytest.fixture(scope="function")
def client(fake_server):
    """Создаёт клиент для API."""
    base_url = "http://127.0.0.1:5001/api"
    token = "test_token_123"
    yield CourierAPIClient(base_url, token)
 

@pytest.fixture
def unique_courier_data():
    """Создаёт уникальные данные для курьера."""
    phone = "+79" + ''.join(random.choices(string.digits, k=9))

    return {
        "first_name": "Иван",
        "last_name": "Петров",
        "phone": phone
    }


@pytest.fixture
def created_courier(client, unique_courier_data):
    """
    Создаёт курьера через API и удаляет его после теста.
    Важно: используется try/finally для гарантированной очистки.
    """
    response = client.create_courier(unique_courier_data)
    courier_id = response["id"]

    yield courier_id, unique_courier_data

    # Очистка после теста — даже если тест упал
    try:
        client.delete_courier(courier_id)
    except Exception as e:
        print(f"Ошибка при удалении курьера {courier_id}: {e}")


# --- НОВЫЙ Allure-хук для автоматических вложений при падении ---

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield                      # Даём pytest сформировать отчёт о тесте
    report = outcome.get_result()        # и забираем этот отчёт

    # Нас интересует только само выполнение теста (call) и только падение
    if report.when != "call" or not report.failed:
        return

    # Достаём фикстуру client, которую использовал тест
    client = item.funcargs.get("client")
    if client is None:                   # Тест без клиента — прикладывать нечего
        return

    if client.last_request_body is not None:
        allure.attach(
            json.dumps(client.last_request_body, indent=2, ensure_ascii=False),
            name="Запрос на момент падения (авто)",
            attachment_type=allure.attachment_type.JSON,
        )
    if client.last_response is not None:
        allure.attach(
            f"Статус: {client.last_response.status_code}\n\n{client.last_response.text}",
            name="Ответ на момент падения (авто)",
            attachment_type=allure.attachment_type.TEXT,
        ) 
