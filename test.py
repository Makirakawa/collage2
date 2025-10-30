import flet as ft
import psycopg2
from datetime import datetime

# --- Настройки подключения к PostgreSQL ---
DB_CONFIG = {
    "host": "localhost",
    "database": "test",
    "user": "postgres",
    "password": "1"
}

def connect_db():
    """Подключение к PostgreSQL"""
    return psycopg2.connect(**DB_CONFIG)

# ---------- ФУНКЦИЯ: РЕГИСТРАЦИЯ ----------
def registration_view(page: ft.Page):
    username = ft.TextField(label="Имя пользователя")
    email = ft.TextField(label="Email")
    password = ft.TextField(label="Пароль", password=True, can_reveal_password=True)
    confirm = ft.TextField(label="Повторите пароль", password=True, can_reveal_password=True)
    message = ft.Text("", color="red")

    def register_user(e):
        u = username.value.strip()
        em = email.value.strip()
        pw = password.value.strip()
        cf = confirm.value.strip()

        if not u or not em or not pw or not cf:
            message.value = "⚠️ Все поля обязательны!"
            message.color = "red"
        elif pw != cf:
            message.value = "❌ Пароли не совпадают!"
            message.color = "red"
        else:
            try:
                conn = connect_db()
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO users (username, email, password, created_at) VALUES (%s, %s, %s, %s)",
                    (u, em, pw, datetime.now())
                )
                conn.commit()
                cur.close()
                conn.close()
                message.value = "✅ Регистрация прошла успешно!"
                message.color = "green"
                username.value = ""
                email.value = ""
                password.value = ""
                confirm.value = ""
            except psycopg2.IntegrityError:
                conn.rollback()
                message.value = "❌ Пользователь уже существует!"
                message.color = "red"
            except Exception as ex:
                message.value = f"Ошибка: {ex}"
                message.color = "red"

        message.update()
        username.update()
        email.update()
        password.update()
        confirm.update()

    column = ft.Column(
        [
            ft.Text("Регистрация", size=28, weight=ft.FontWeight.BOLD),
            username,
            email,
            password,
            confirm,
            ft.ElevatedButton("Зарегистрироваться", on_click=register_user),
            ft.TextButton("Уже есть аккаунт? Войти", on_click=lambda _: page.go("/login")),
            message,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=10,
    )

    return ft.View(
        route="/register",
        controls=[column],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )

# ---------- ФУНКЦИЯ: АВТОРИЗАЦИЯ ----------
def login_view(page: ft.Page):
    email = ft.TextField(label="Email")
    password = ft.TextField(label="Пароль", password=True, can_reveal_password=True)
    message = ft.Text("", color="red")

    def login_user(e):
        em = email.value.strip()
        pw = password.value.strip()

        if not em or not pw:
            message.value = "⚠️ Заполните все поля!"
            message.color = "red"
        else:
            try:
                conn = connect_db()
                cur = conn.cursor()
                cur.execute(
                    "SELECT * FROM users WHERE email=%s AND password=%s", (em, pw)
                )
                user = cur.fetchone()
                cur.close()
                conn.close()

                if user:
                    page.go("/main")
                else:
                    message.value = "❌ Неверный логин или пароль!"
                    message.color = "red"
            except Exception as ex:
                message.value = f"Ошибка: {ex}"
                message.color = "red"

        message.update()

    column = ft.Column(
        [
            ft.Text("Авторизация", size=28, weight=ft.FontWeight.BOLD),
            email,
            password,
            ft.ElevatedButton("Войти", on_click=login_user),
            ft.TextButton("Нет аккаунта? Регистрация", on_click=lambda _: page.go("/register")),
            message,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=10,
    )

    return ft.View(
        route="/login",
        controls=[column],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )

# ---------- ФУНКЦИЯ: ЗАГРУЗКА ПРОДУКТОВ ----------
def load_products(table: ft.DataTable, order="ASC"):
    table.rows.clear()
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(f"SELECT id, name, price, discount, created_at FROM products ORDER BY price {order}")
        rows = cur.fetchall()
        cur.close()
        conn.close()

        for row in rows:
            price = float(row[2])
            discount = float(row[3])
            discounted_price = price * (1 - discount / 100)
            table.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(str(row[0]))),
                    ft.DataCell(ft.Text(row[1])),
                    ft.DataCell(ft.Text(f"{price:.2f}")),
                    ft.DataCell(ft.Text(f"{discount:.0f}%")),
                    ft.DataCell(ft.Text(f"{discounted_price:.2f}")),
                    ft.DataCell(ft.Text(str(row[4]))),
                ])
            )
    except Exception as ex:
        table.rows.append(
            ft.DataRow(cells=[ft.DataCell(ft.Text(f"Ошибка: {ex}"))]*6)
        )

# ---------- ФУНКЦИЯ: ГЛАВНАЯ СТРАНИЦА ----------
def main_view(page: ft.Page):
    table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Название")),
            ft.DataColumn(ft.Text("Цена")),
            ft.DataColumn(ft.Text("Скидка")),
            ft.DataColumn(ft.Text("Цена со скидкой")),
            ft.DataColumn(ft.Text("Дата")),
        ]
    )

    # создаем View, добавляем таблицу
    column = ft.Column(
        [
            ft.Text("Список продуктов", size=28, weight=ft.FontWeight.BOLD),
            ft.Row(
                [
                    ft.ElevatedButton("Сортировка по цене ↑", on_click=lambda e: sort_products("ASC")),
                    ft.ElevatedButton("Сортировка по цене ↓", on_click=lambda e: sort_products("DESC")),
                ],
                spacing=10
            ),
            table,
            ft.ElevatedButton("Выйти", on_click=lambda _: page.go("/login"))
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.START,
        spacing=10
    )

    view = ft.View(route="/main", controls=[column], padding=20)

    # функция сортировки, обновляет таблицу
    def sort_products(order):
        load_products(table, order)
        table.update()

    # загрузка данных после добавления на страницу
    page.views.append(view)
    page.update()
    load_products(table, order="ASC")
    table.update()

    return view

# ---------- ОБРАБОТЧИК МАРШРУТОВ ----------
def route_change(page: ft.Page):
    page.views.clear()
    if page.route == "/register":
        page.views.append(registration_view(page))
    elif page.route == "/main":
        main_view(page)  # main_view сама добавляет view
    else:
        page.views.append(login_view(page))
    page.update()

def view_pop(page: ft.Page, e):
    page.views.pop()
    top_view = page.views[-1]
    page.go(top_view.route)

# ---------- MAIN ----------
def main(page: ft.Page):
    page.title = "Регистрация и Авторизация"
    page.window.width = 800
    page.window.height = 600
    page.window.resizable = False

    page.on_route_change = lambda e: route_change(page)
    page.on_view_pop = lambda e: view_pop(page, e)
    page.go("/login")

ft.app(target=main)
