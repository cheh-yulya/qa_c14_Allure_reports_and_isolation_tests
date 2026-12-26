import os
import pytest
import requests
from dotenv import load_dotenv
from api_client import CourierAPIClient
from models import CourierModel
import allure
import json


load_dotenv()

@pytest.mark.usefixtures("fake_server")

class TestCourierClient:

    # --- Позитивные тесты ---

    def test_get_courier_by_id(self, client, created_courier):
        """Получение курьера — проверка через pydantic-модель."""

        courier_id, expected_data = created_courier

        with allure.step("Получение курьера по id"):
            courier = client.get_courier_by_id(courier_id)
            
        validated = CourierModel.model_validate(courier)

        with allure.step("Проверка имени и id"):
            assert validated.id == courier_id
            assert validated.first_name == expected_data["first_name"]

    


    def test_create_courier(self, client, unique_courier_data):
        """Создание курьера — проверка через pydantic-модель."""

        with allure.step("Создание курьера"):
            result = client.create_courier(unique_courier_data)
            allure.attach(
                json.dumps(unique_courier_data,indent=2),
                name = "Тело запроса",
                attachment_type = allure.attachment_type.JSON
            )
            allure.attach(
                json.dumps(result,indent=2),
                name = "Тело ответа",
                attachment_type = allure.attachment_type.JSON
            )
        validated = CourierModel(**result)

        with allure.step("Проверка имени"):
            assert validated.first_name == unique_courier_data["first_name"]

        client.delete_courier(validated.id)


    def test_update_courier(self, client, created_courier):
        """Обновление имени курьера."""

        courier_id, _ = created_courier
        update_payload = {"first_name": "Пётр"}

        with allure.step("Обновление курьера"):
            updated = client.update_courier(courier_id, {"first_name": "Пётр"})
            allure.attach(
                json.dumps(update_payload,indent=2),
                name = "Тело запроса",
                attachment_type = allure.attachment_type.JSON
            )
            allure.attach(
                json.dumps(updated,indent=2),
                name = "Тело ответа",
                attachment_type = allure.attachment_type.JSON
            )

        with allure.step("Проверка обновленного имени"):
            assert updated["first_name"] == "Пётр"


    def test_delete_courier(self, client, created_courier):
        """Удаление курьера и проверка, что он больше не доступен."""
        courier_id, _ = created_courier
        with allure.step("Удаление курьера"):
            client.delete_courier(courier_id)
        with allure.step("Ожидание ошибки получения удаленного курьера"):
            with pytest.raises(requests.exceptions.HTTPError) as exc_info:
                client.get_courier_by_id(courier_id)
            assert exc_info.value.response.status_code == 404

    # --- Негативные тесты ---

    def test_create_courier_without_required_field(self, client):
        """Создание без first_name — ошибка 400."""


        with allure.step("Ожидание ошибки"):
            allure.attach(
                json.dumps({"last_name": "Безымянный"},indent=2),
                name = "Тело запроса",
                attachment_type = allure.attachment_type.JSON
            )
            with pytest.raises(requests.exceptions.HTTPError):
                client.create_courier({"last_name": "Безымянный"})
          
            
    def test_update_nonexistent_courier(self, client):
        """Обновление несуществующего курьера — ошибка 404."""

        allure.attach(
            json.dumps({"first_name": "Призрак"},indent=2),
            name = "Тело запроса",
            attachment_type = allure.attachment_type.JSON
        )
        with allure.step("Ожидание ошибки"):
            with pytest.raises(requests.exceptions.HTTPError):
                client.update_courier(99999, {"first_name": "Призрак"})

    def test_connection_error(self, client):
        original_url = client.base_url
       
        client.base_url = "http://this-server-absolutely-does-not-exist-12345.local"

        with allure.step("Попытка сделать запрос на недоступный url"):
            with pytest.raises(requests.exceptions.ConnectionError):
                client.get_courier_by_id(1)
       
        client.base_url = original_url

    def test_http_error(self, client):
        with allure.step("Попытка получить курьера с несуществующим id"):
            with pytest.raises(requests.exceptions.HTTPError, match="404"):
                response=client.get_courier_by_id(99999)
                response.raise_for_status()
       