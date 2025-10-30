import flet as ft
from flet import app, Page, Column, Text, ElevatedButton

def main (page: ft.Page):
    def registration (e=None):
        page.window.width = 400
        page.window.height = 600
        page.window.resizable = "FALSE"
        page.vertical_alignment = ft.MainAxisAlignment.CENTER
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        page.controls.clear()
        page.add(
            ft.Column([
                ft.Text("Регистрация", size=24),
                ft.TextField(label="Имя пользователя", autofocus=True, key="username"),
                ft.TextField(label="Email", key="email_field"),
                ft.TextField(label="Пароль", password=True, can_reveal_password=True, key="password_field"),
                ft.TextField(label="Повторите пароль", password=True, can_reveal_password=True, key="confirm_field"),
                ft.ElevatedButton("Далее", on_click=porno)
            ])
        )
        page.update()

    def porno(e=None):
        page.window.width = 400
        page.window.height = 600
        page.window.resizable = "FALSE"
        page.controls.clear()
        page.add(Column([
                ft.Text("PORNO"),
                ft.ElevatedButton("Next", on_click=registration),
        ]))
        page.update()

    porno()
ft.app(target=main)