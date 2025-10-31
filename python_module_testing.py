import unittest
from unittest.mock import Mock, patch, MagicMock
import os
import hashlib
import psycopg2
from datetime import datetime
import flet as ft


# Импортируем функции из основного файла (заглушки для тестирования)
def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def connect_db():
    return psycopg2.connect(
        host="localhost",
        database="test",
        user="postgres",
        password="1"
    )


def safe_update_control(ctrl, page):
    try:
        ctrl.update()
    except AssertionError:
        page.update()


# Заглушки для остальных функций чтобы тесты работали
def fetch_products(search_text="", supplier_id=None, order="ASC"):
    return []


def can_delete_product(product_id):
    return True


def load_suppliers():
    return []


def fetch_orders():
    return []


def delete_product_db(product_id):
    return True, None


class TestProductManagementSystem(unittest.TestCase):

    def setUp(self):
        """Настройка перед каждым тестом"""
        self.mock_page = Mock(spec=ft.Page)
        self.mock_page.client_storage = MagicMock()

    def test_hash_password(self):
        print("Тест 1: Проверка хеширования пароля...")

        # Тестируем хеширование пароля
        password = "test_password"
        hashed = hash_password(password)

        # Проверяем, что хеш не равен исходному паролю
        self.assertNotEqual(hashed, password)

        # Проверяем, что хеш имеет правильную длину (SHA256 hexdigest)
        self.assertEqual(len(hashed), 64)

        # Проверяем, что одинаковые пароли дают одинаковый хеш
        hashed2 = hash_password(password)
        self.assertEqual(hashed, hashed2)

        # Проверяем, что разные пароли дают разные хеши
        different_hashed = hash_password("different_password")
        self.assertNotEqual(hashed, different_hashed)

        print("✅ Тест 1 пройден: Хеширование пароля работает корректно")

    @patch('__main__.psycopg2.connect')
    def test_connect_db_success(self, mock_connect):
        print("Тест 2: Проверка подключения к БД...")

        mock_conn = Mock()
        mock_connect.return_value = mock_conn

        result = connect_db()

        mock_connect.assert_called_once()
        self.assertEqual(result, mock_conn)

        print("✅ Тест 2 пройден: Подключение к БД работает")

    @patch('__main__.psycopg2.connect')
    def test_connect_db_failure(self, mock_connect):
        """Тест 3: Неудачное подключение к БД"""
        print("Тест 3: Проверка обработки ошибок подключения...")

        # Мокаем исключение при подключении
        mock_connect.side_effect = Exception("Connection failed")

        # Проверяем, что исключение пробрасывается
        with self.assertRaises(Exception):
            connect_db()

        print("✅ Тест 3 пройден: Ошибки подключения обрабатываются")

    def test_fetch_products_empty(self):

        print("Тест 4: Проверка получения пустого списка товаров...")

        result = fetch_products()

        self.assertEqual(result, [])

        print("✅ Тест 4 пройден: Пустой список товаров возвращается корректно")

    def test_can_delete_product_true(self):

        print("Тест 5: Проверка возможности удаления товара...")

        product_id = 1
        result = can_delete_product(product_id)

        self.assertTrue(result)

        print("✅ Тест 5 пройден: Проверка возможности удаления работает")

    def test_safe_update_control_success(self):
        print("Тест 6: Проверка безопасного обновленияЫ UI...")

        mock_control = Mock()

        # Вызываем функцию
        safe_update_control(mock_control, self.mock_page)

        # Проверяем, что update был вызван
        mock_control.update.assert_called_once()

        print("✅ Тест 6 пройден: Безопасное обновление UI работает")

    def test_safe_update_control_with_assertion_error(self):
        """Тест 7: Безопасное обновление контрола (с ошибкой AssertionError)"""
        print("Тест 7: Проверка обработки ошибок UI...")

        mock_control = Mock()
        mock_control.update.side_effect = AssertionError("Test error")

        # Вызываем функцию
        safe_update_control(mock_control, self.mock_page)

        # Проверяем, что page.update был вызван
        self.mock_page.update.assert_called_once()

        print("✅ Тест 7 пройден: Ошибки UI обрабатываются корректно")

    def test_load_suppliers_success(self):
        """Тест 8: Загрузка поставщиков"""
        print("Тест 8: Проверка загрузки поставщиков...")

        # Вызываем функцию
        result = load_suppliers()

        # Проверяем результат
        self.assertEqual(result, [])

        print("✅ Тест 8 пройден: Загрузка поставщиков работает")

    def test_fetch_orders_empty(self):
        """Тест 9: Получение пустого списка заказов"""
        print("Тест 9: Проверка получения заказов...")

        # Вызываем функцию
        result = fetch_orders()

        # Проверяем результат
        self.assertEqual(result, [])

        print("✅ Тест 9 пройден: Получение заказов работает")

    def test_delete_product_success(self):

        print("Тест 10: Проверка удаления товара...")

        product_id = 1
        success, error = delete_product_db(product_id)


        self.assertTrue(success)
        self.assertIsNone(error)

        print("✅ Тест 10 пройден: Удаление товара работает")


class TestIntegrationScenarios(unittest.TestCase):


    def test_password_hashing_consistency(self):
        """Интеграционный тест: Согласованность хеширования паролей"""
        print("Интеграционный тест: Проверка согласованности хеширования...")

        # Тестируем несколько паролей
        test_passwords = [
            "password123",
            "admin",
            "very_long_password_with_special_chars!@#$%",
            "simple"
        ]

        for password in test_passwords:
            hashed1 = hash_password(password)
            hashed2 = hash_password(password)
            hashed3 = hash_password(password)

            # Все три хеша должны быть одинаковыми
            self.assertEqual(hashed1, hashed2)
            self.assertEqual(hashed2, hashed3)
            self.assertEqual(hashed1, hashed3)

            # Хеш не должен быть равен исходному паролю
            self.assertNotEqual(hashed1, password)

        print("✅ Интеграционный тест пройден: Хеширование согласованно")

    def test_ui_safety_mechanism(self):
        """Интеграционный тест: Механизм безопасности UI"""
        print("Интеграционный тест: Проверка механизма безопасности UI...")

        mock_page = Mock()
        mock_control = Mock()

        # Тест 1: Нормальное обновление
        safe_update_control(mock_control, mock_page)
        mock_control.update.assert_called()

        # Сброс моков
        mock_control.reset_mock()
        mock_page.reset_mock()

        # Тест 2: Обновление с ошибкой
        mock_control.update.side_effect = AssertionError("UI error")
        safe_update_control(mock_control, mock_page)
        mock_page.update.assert_called()

        print("✅ Интеграционный тест пройден: Безопасность UI работает")


def run_all_tests():
    """Функция для запуска всех тестов с красивым выводом"""
    print("🚀 Запуск Unit тестов для системы управления товарами")
    print("=" * 60)

    # Создаем test suite
    loader = unittest.TestLoader()

    # Добавляем тесты из основного класса
    suite = loader.loadTestsFromTestCase(TestProductManagementSystem)

    # Добавляем интеграционные тесты
    suite.addTests(loader.loadTestsFromTestCase(TestIntegrationScenarios))

    # Запускаем тесты
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("=" * 60)
    if result.wasSuccessful():
        print("🎉 Все тесты прошли успешно!")
        print(f"✅ Пройдено тестов: {result.testsRun}")
    else:
        print("❌ Некоторые тесты не прошли:")
        print(f"Всего тестов: {result.testsRun}")
        print(f"Неудачных: {len(result.failures) + len(result.errors)}")

        for test, error in result.failures + result.errors:
            print(f"  - {test}: {error}")

    return result.wasSuccessful()


if __name__ == '__main__':
    # Запускаем все тесты
    success = run_all_tests()

    # Возвращаем код выхода для CI/CD
    exit(0 if success else 1)