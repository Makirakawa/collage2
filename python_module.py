import os
import hashlib
import psycopg2
from datetime import datetime
import flet as ft

# --- Настройки подключения к PostgreSQL ---
DB_CONFIG = {
    "host": "localhost",
    "database": "test",
    "user": "postgres",
    "password": "1"
}

IMAGES_DIR = "images"
os.makedirs(IMAGES_DIR, exist_ok=True)


# ----------------- БД: подключение и создание таблиц -----------------
def connect_db():
    return psycopg2.connect(**DB_CONFIG)


def create_tables():
    sql = """
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        username TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'client',
        created_at TIMESTAMP NOT NULL
    );

    CREATE TABLE IF NOT EXISTS suppliers (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS products (
        id SERIAL PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT,
        description TEXT,
        manufacturer TEXT,
        supplier_id INTEGER REFERENCES suppliers(id) ON DELETE SET NULL,
        price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
        unit TEXT,
        quantity INTEGER NOT NULL CHECK (quantity >= 0),
        discount NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (discount >= 0),
        image_path TEXT,
        created_at TIMESTAMP NOT NULL
    );

    CREATE TABLE IF NOT EXISTS orders (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        status TEXT NOT NULL DEFAULT 'new',
        total_amount NUMERIC(12,2),
        created_at TIMESTAMP NOT NULL
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id SERIAL PRIMARY KEY,
        order_id INTEGER REFERENCES orders(id) ON DELETE CASCADE,
        product_id INTEGER REFERENCES products(id) ON DELETE RESTRICT,
        quantity INTEGER NOT NULL CHECK (quantity > 0),
        price_at_order NUMERIC(12,2) NOT NULL
    );
    """
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(sql)
        conn.commit()
        cur.close()
    except Exception as ex:
        print("Ошибка создания таблиц:", ex)
    finally:
        if conn:
            conn.close()


# ----------------- Утилиты -----------------
def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


def safe_update_control(ctrl, page):
    try:
        ctrl.update()
    except AssertionError:
        page.update()


# ----------------- Регистрация -----------------
def registration_view(page: ft.Page):
    username = ft.TextField(label="Имя пользователя", width=300)
    email = ft.TextField(label="Email", width=300)
    password = ft.TextField(label="Пароль", password=True, can_reveal_password=True, width=300)
    confirm = ft.TextField(label="Повторите пароль", password=True, can_reveal_password=True, width=300)
    message = ft.Text("", color="red")

    def register_user(e):
        u = username.value.strip()
        em = email.value.strip().lower()
        pw = password.value.strip()
        cf = confirm.value.strip()

        if not u or not em or not pw or not cf:
            message.value = "⚠️ Все поля обязательны!"
            safe_update_control(message, page)
            return
        if pw != cf:
            message.value = "❌ Пароли не совпадают!"
            safe_update_control(message, page)
            return

        conn = None
        try:
            conn = connect_db()
            cur = conn.cursor()
            cur.execute("SELECT id FROM users WHERE email=%s", (em,))
            if cur.fetchone():
                message.value = "❌ Пользователь с таким email уже существует!"
                safe_update_control(message, page)
            else:
                cur.execute(
                    "INSERT INTO users (username, email, password, role, created_at) VALUES (%s, %s, %s, %s, %s)",
                    (u, em, hash_password(pw), "client", datetime.now())
                )
                conn.commit()
                message.value = "✅ Регистрация прошла успешно!"
                message.color = "green"
                username.value = ""
                email.value = ""
                password.value = ""
                confirm.value = ""
                safe_update_control(message, page)
                username.update()
                email.update()
                password.update()
                confirm.update()
            cur.close()
        except Exception as ex:
            if conn:
                conn.rollback()
            message.value = f"Ошибка: {ex}"
            message.color = "red"
            safe_update_control(message, page)
        finally:
            if conn:
                conn.close()

    column = ft.Column(
        [
            ft.Text("Регистрация", size=32, weight=ft.FontWeight.BOLD),
            username,
            email,
            password,
            confirm,
            ft.ElevatedButton("Зарегистрироваться", on_click=register_user, width=300),
            ft.TextButton("Уже есть аккаунт? Войти", on_click=lambda _: page.go("/login")),
            message,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=15,
    )

    return ft.View(
        route="/register",
        controls=[column],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )


# ----------------- Логин (с гостем) -----------------
def login_view(page: ft.Page):
    email = ft.TextField(label="Email", width=300)
    password = ft.TextField(label="Пароль", password=True, can_reveal_password=True, width=300)
    message = ft.Text("", color="red")

    def login_user(e):
        em = email.value.strip().lower()
        pw = password.value.strip()

        if not em or not pw:
            message.value = "⚠️ Заполните все поля!"
            safe_update_control(message, page)
            return

        conn = None
        try:
            conn = connect_db()
            cur = conn.cursor()
            cur.execute(
                "SELECT id, username, role FROM users WHERE email=%s AND password=%s",
                (em, hash_password(pw))
            )
            user = cur.fetchone()
            cur.close()
            if user:
                page.client_storage.set("user_id", user[0])
                page.client_storage.set("username", user[1])
                page.client_storage.set("role", user[2])
                page.go("/main")
            else:
                message.value = "❌ Неверный логин или пароль!"
                safe_update_control(message, page)
        except Exception as ex:
            message.value = f"Ошибка: {ex}"
            safe_update_control(message, page)
        finally:
            if conn:
                conn.close()

    def login_as_guest(e):
        page.client_storage.set("user_id", None)
        page.client_storage.set("username", "Гость")
        page.client_storage.set("role", "guest")
        page.go("/main")

    column = ft.Column(
        [
            ft.Text("Авторизация", size=32, weight=ft.FontWeight.BOLD),
            email,
            password,
            ft.Row([
                ft.ElevatedButton("Войти", on_click=login_user, width=145),
                ft.ElevatedButton("Войти как гость", on_click=login_as_guest, width=145),
            ], spacing=10),
            ft.TextButton("Нет аккаунта? Регистрация", on_click=lambda _: page.go("/register")),
            message,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=15,
    )

    return ft.View(
        route="/login",
        controls=[column],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        vertical_alignment=ft.MainAxisAlignment.CENTER,
    )


# ----------------- Загрузки / вспомогательные функции -----------------
def load_suppliers():
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM suppliers ORDER BY name")
        rows = cur.fetchall()
        cur.close()
        return rows
    except Exception as ex:
        print("Ошибка загрузки поставщиков:", ex)
        return []
    finally:
        if conn:
            conn.close()


def fetch_products(search_text="", supplier_id=None, order="ASC"):
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        sql = """SELECT p.id, p.name, p.price, p.discount, p.quantity, p.created_at, 
                 s.name as supplier_name, p.image_path, p.category, p.description, p.manufacturer, p.unit
                 FROM products p 
                 LEFT JOIN suppliers s ON p.supplier_id=s.id"""
        params = []
        conds = []
        if search_text:
            conds.append("(p.name ILIKE %s OR p.description ILIKE %s OR p.manufacturer ILIKE %s)")
            like = f"%{search_text}%"
            params.extend([like, like, like])
        if supplier_id and supplier_id != 0:
            conds.append("p.supplier_id = %s")
            params.append(supplier_id)
        if conds:
            sql += " WHERE " + " AND ".join(conds)
        sql += f" ORDER BY p.price {order}"
        cur.execute(sql, tuple(params))
        rows = cur.fetchall()
        cur.close()
        return rows
    except Exception as ex:
        print("Ошибка fetch_products:", ex)
        return []
    finally:
        if conn:
            conn.close()


def can_delete_product(product_id):
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM order_items WHERE product_id=%s", (product_id,))
        count = cur.fetchone()[0]
        cur.close()
        return count == 0
    except Exception as ex:
        print("Ошибка проверки удаления:", ex)
        return False
    finally:
        if conn:
            conn.close()


def delete_product_db(product_id):
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute("SELECT image_path FROM products WHERE id=%s", (product_id,))
        r = cur.fetchone()
        img = r[0] if r else None
        cur.execute("DELETE FROM products WHERE id=%s", (product_id,))
        conn.commit()
        cur.close()
        if img:
            try:
                if os.path.exists(img):
                    os.remove(img)
            except Exception:
                pass
        return True, None
    except Exception as ex:
        if conn:
            conn.rollback()
        return False, str(ex)
    finally:
        if conn:
            conn.close()


def save_product_db(data, image_bytes=None, image_filename=None, is_new=True):
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        image_db_path = data.get("image_path")
        if image_bytes and image_filename:
            base = f"{int(datetime.now().timestamp())}_{os.path.basename(image_filename)}"
            path = os.path.join(IMAGES_DIR, base)
            with open(path, "wb") as f:
                f.write(image_bytes)
            image_db_path = path

        if is_new:
            cur.execute("""
                INSERT INTO products (name, category, description, manufacturer, supplier_id,
                    price, unit, quantity, discount, image_path, created_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id
            """, (
                data["name"], data.get("category"), data.get("description"), data.get("manufacturer"),
                data.get("supplier_id"), data["price"], data.get("unit"), data["quantity"],
                data["discount"], image_db_path, datetime.now()
            ))
            pid = cur.fetchone()[0]
        else:
            cur.execute("SELECT image_path FROM products WHERE id=%s", (data["id"],))
            old = cur.fetchone()
            old_path = old[0] if old else None
            cur.execute("""
                UPDATE products SET name=%s, category=%s, description=%s, manufacturer=%s, supplier_id=%s,
                    price=%s, unit=%s, quantity=%s, discount=%s, image_path=%s
                WHERE id=%s
            """, (
                data["name"], data.get("category"), data.get("description"), data.get("manufacturer"),
                data.get("supplier_id"), data["price"], data.get("unit"), data["quantity"],
                data["discount"], image_db_path, data["id"]
            ))
            pid = data["id"]
            if image_bytes and old_path:
                try:
                    if os.path.exists(old_path):
                        os.remove(old_path)
                except Exception:
                    pass

        conn.commit()
        cur.close()
        return True, pid
    except Exception as ex:
        if conn:
            conn.rollback()
        return False, str(ex)
    finally:
        if conn:
            conn.close()


# ----------------- Загрузка заказов -----------------
def fetch_orders():
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        sql = """
        SELECT o.id, u.username, o.status, o.total_amount, o.created_at
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        ORDER BY o.created_at DESC
        """
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        return rows
    except Exception as ex:
        print("Ошибка fetch_orders:", ex)
        return []
    finally:
        if conn:
            conn.close()


def fetch_order_items(order_id):
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        sql = """
        SELECT oi.id, p.name, oi.quantity, oi.price_at_order
        FROM order_items oi
        LEFT JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = %s
        """
        cur.execute(sql, (order_id,))
        rows = cur.fetchall()
        cur.close()
        return rows
    except Exception as ex:
        print("Ошибка fetch_order_items:", ex)
        return []
    finally:
        if conn:
            conn.close()


def delete_order_db(order_id):
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM orders WHERE id=%s", (order_id,))
        conn.commit()
        cur.close()
        return True, None
    except Exception as ex:
        if conn:
            conn.rollback()
        return False, str(ex)
    finally:
        if conn:
            conn.close()


# ----------------- Просмотр заказов -----------------
def orders_view(page: ft.Page):
    role = page.client_storage.get("role") or "guest"

    if role not in ["manager", "admin"]:
        page.go("/main")
        return

    title = ft.Text("Список заказов", size=28, weight=ft.FontWeight.BOLD)
    back_btn = ft.ElevatedButton("Назад к товарам", on_click=lambda _: page.go("/main"))

    orders_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID заказа")),
            ft.DataColumn(ft.Text("Клиент")),
            ft.DataColumn(ft.Text("Статус")),
            ft.DataColumn(ft.Text("Сумма")),
            ft.DataColumn(ft.Text("Дата создания")),
            ft.DataColumn(ft.Text("Действия")),
        ],
        column_spacing=5,
    )

    def build_order_row(row):
        order_id, username, status, total_amount, created_at = row

        def view_details(e, oid=order_id):
            show_order_details(page, oid)

        def delete_order(e, oid=order_id):
            ok, err = delete_order_db(oid)
            if ok:
                page.snack_bar = ft.SnackBar(ft.Text("✅ Заказ удалён."), open=True)
                load_orders()
            else:
                page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка удаления: {err}"), open=True)
            page.update()

        action_row = ft.Row([
            ft.ElevatedButton("Просмотр", on_click=view_details),
        ], spacing=5)

        if role == "admin":
            action_row.controls.append(
                ft.IconButton(ft.Icons.DELETE, tooltip="Удалить", on_click=delete_order)
            )

        cells = [
            ft.DataCell(ft.Text(str(order_id))),
            ft.DataCell(ft.Text(username or "Неизвестно")),
            ft.DataCell(ft.Text(status)),
            ft.DataCell(ft.Text(f"{float(total_amount):.2f}" if total_amount else "0.00")),
            ft.DataCell(ft.Text(created_at.strftime("%Y-%m-%d %H:%M"))),
            ft.DataCell(action_row),
        ]
        return ft.DataRow(cells=cells)

    def load_orders():
        orders_table.rows.clear()
        rows = fetch_orders()
        if not rows:
            orders_table.rows.append(
                ft.DataRow(cells=[ft.DataCell(ft.Text("Нет заказов"))] * len(orders_table.columns)))
        else:
            for r in rows:
                orders_table.rows.append(build_order_row(r))
        orders_table.update()

    table_container = ft.Container(content=orders_table, padding=10)
    column = ft.Column([title, back_btn, table_container], spacing=20)

    view = ft.View(route="/orders", controls=[column], padding=20, scroll=ft.ScrollMode.AUTO)
    page.views.append(view)
    page.update()
    load_orders()


def show_order_details(page: ft.Page, order_id):
    items = fetch_order_items(order_id)

    items_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Товар")),
            ft.DataColumn(ft.Text("Количество")),
            ft.DataColumn(ft.Text("Цена")),
            ft.DataColumn(ft.Text("Сумма")),
        ],
        column_spacing=10,
    )

    total = 0
    for item_id, product_name, quantity, price_at_order in items:
        subtotal = quantity * float(price_at_order)
        total += subtotal
        items_table.rows.append(ft.DataRow(cells=[
            ft.DataCell(ft.Text(product_name or "Товар удалён")),
            ft.DataCell(ft.Text(str(quantity))),
            ft.DataCell(ft.Text(f"{float(price_at_order):.2f}")),
            ft.DataCell(ft.Text(f"{subtotal:.2f}")),
        ]))

    dialog = ft.AlertDialog(
        title=ft.Text(f"Детали заказа #{order_id}"),
        content=ft.Column([
            items_table,
            ft.Divider(),
            ft.Text(f"Итого: {total:.2f} руб.", size=18, weight=ft.FontWeight.BOLD),
        ], tight=True, scroll=ft.ScrollMode.AUTO),
        actions=[
            ft.TextButton("Закрыть", on_click=lambda e: close_dialog()),
        ],
    )

    def close_dialog():
        dialog.open = False
        page.update()

    page.overlay.append(dialog)
    dialog.open = True
    page.update()


# ----------------- Открыть форму добавления/редактирования товара -----------------
def open_product_form(page: ft.Page, product_id=None):
    editing = product_id is not None
    product = None
    supplier_rows = load_suppliers()
    supplier_options = [ft.dropdown.Option(text="Нет", key=None)]
    supplier_options += [ft.dropdown.Option(text=name, key=sid) for sid, name in supplier_rows]

    if editing:
        conn = None
        try:
            conn = connect_db()
            cur = conn.cursor()
            cur.execute(
                "SELECT id, name, category, description, manufacturer, supplier_id, price, unit, quantity, discount, image_path FROM products WHERE id=%s",
                (product_id,))
            r = cur.fetchone()
            if r:
                product = {
                    "id": r[0], "name": r[1], "category": r[2], "description": r[3], "manufacturer": r[4],
                    "supplier_id": r[5], "price": float(r[6]), "unit": r[7], "quantity": r[8], "discount": float(r[9]),
                    "image_path": r[10]
                }
            cur.close()
        except Exception as ex:
            page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка загрузки товара: {ex}"), open=True)
            page.update()
        finally:
            if conn:
                conn.close()

    name_f = ft.TextField(label="Наименование*", value=product["name"] if product else "", width=300)
    category_f = ft.TextField(label="Категория", value=product["category"] if product else "", width=300)
    desc_f = ft.TextField(label="Описание", value=product["description"] if product else "", multiline=True, width=300,
                          min_lines=3)
    manufacturer_f = ft.TextField(label="Производитель", value=product["manufacturer"] if product else "", width=300)
    supplier_dd = ft.Dropdown(label="Поставщик", width=300, options=supplier_options,
                              value=product["supplier_id"] if product else None)
    price_f = ft.TextField(label="Цена*", value=f"{product['price']:.2f}" if product else "0.00", width=300)
    unit_f = ft.TextField(label="Единица измерения", value=product["unit"] if product else "", width=300)
    quantity_f = ft.TextField(label="Количество на складе*", value=str(product["quantity"]) if product else "0",width=300)
    discount_f = ft.TextField(label="Скидка (%)", value=f"{product['discount']:.0f}" if product else "0", width=300)
    message = ft.Text("", color="red")

    file_picker = ft.FilePicker(on_result=lambda e: None)
    upload_btn = ft.ElevatedButton("Загрузить изображение",
                                   on_click=lambda e: file_picker.pick_files(allow_multiple=False))
    selected_image = {"data": None, "name": None}

    image_preview = ft.Container(
        content=ft.Text("Изображение не выбрано"),
        padding=10,
        border=ft.border.all(1, ft.Colors.GREY_400),
        border_radius=5,
    )

    def on_file_result(e: ft.FilePickerResultEvent):
        if e.files:
            f = e.files[0]
            try:
                with open(f.path, "rb") as fh:
                    data = fh.read()
                if len(data) > 500 * 1024:
                    page.snack_bar = ft.SnackBar(ft.Text("Изображение слишком большое (макс ~500KB)."), open=True)
                    page.update()
                    return
                selected_image["data"] = data
                selected_image["name"] = f.name
                image_preview.content = ft.Text(f"✅ Выбрано: {f.name}")
                image_preview.update()
                page.snack_bar = ft.SnackBar(ft.Text(f"Файл {f.name} выбран."), open=True)
                page.update()
            except Exception as ex:
                page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка чтения файла: {ex}"), open=True)
                page.update()

    file_picker.on_result = on_file_result

    def on_save(e):
        if not name_f.value.strip():
            message.value = "Наименование обязательно для заполнения."
            safe_update_control(message, page)
            return

        try:
            price_v = float(price_f.value)
            quantity_v = int(quantity_f.value)
            discount_v = float(discount_f.value)
            supplier_id = supplier_dd.value
        except Exception:
            message.value = "Неверные числовые поля (цена, количество, скидка)."
            safe_update_control(message, page)
            return

        if price_v < 0 or quantity_v < 0 or discount_v < 0:
            message.value = "Числовые поля не могут быть отрицательными."
            safe_update_control(message, page)
            return

        data = {
            "name": name_f.value.strip(),
            "category": category_f.value.strip(),
            "description": desc_f.value.strip(),
            "manufacturer": manufacturer_f.value.strip(),
            "supplier_id": supplier_id,
            "price": price_v,
            "unit": unit_f.value.strip(),
            "quantity": quantity_v,
            "discount": discount_v,
        }
        if editing:
            data["id"] = product["id"]
            data["image_path"] = product.get("image_path")

        ok, res = save_product_db(data, image_bytes=selected_image["data"], image_filename=selected_image["name"],
                                  is_new=(not editing))
        if ok:
            page.snack_bar = ft.SnackBar(ft.Text("✅ Сохранено."), open=True)
            page.update()
            if page.views:
                page.views.pop()
            page.go("/main")
        else:
            page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка при сохранении: {res}"), open=True)
            page.update()

    def on_cancel(e):
        if page.views:
            page.views.pop()
        page.go("/main")

    buttons = ft.Row([
        ft.ElevatedButton("Сохранить", on_click=on_save),
        ft.ElevatedButton("Отмена", on_click=on_cancel)
    ], spacing=10)

    form = ft.Column([
        ft.Text("Редактирование товара" if editing else "Добавление товара", size=24, weight=ft.FontWeight.BOLD),
        name_f, category_f, desc_f, manufacturer_f, supplier_dd, price_f, unit_f, quantity_f, discount_f,
        upload_btn, image_preview, message, buttons
    ], spacing=10, scroll=ft.ScrollMode.AUTO)

    view = ft.View(route="/product_form", controls=[file_picker, form], padding=20, scroll=ft.ScrollMode.AUTO)
    page.views.append(view)
    page.update()


# ----------------- MAIN VIEW -----------------
def main_view(page: ft.Page):
    page.window.width = 1000
    page.window.height = 600
    role = page.client_storage.get("role") or "guest"
    username = page.client_storage.get("username") or "Пользователь"

    # Определяем роль на русском
    role_names = {
        "guest": "Гость",
        "client": "Клиент",
        "manager": "Менеджер",
        "admin": "Администратор"
    }

    title = ft.Text("Список продуктов", size=28, weight=ft.FontWeight.BOLD)
    user_info = ft.Text(f"👤 {username} ({role_names.get(role, role)})", size=16, color=ft.Colors.BLUE_700)

    # Поиск и фильтрация доступны для manager и admin
    search = ft.TextField(label="Поиск", hint_text="по названию, описанию, производителю", expand=True, )
    supplier_dropdown = ft.Dropdown(label="Поставщик", width=250,
                                    options=[ft.dropdown.Option(text="Все поставщики", key=0)])
    asc_btn = ft.ElevatedButton("Цена ↑")
    desc_btn = ft.ElevatedButton("Цена ↓")

    # Скрываем поиск и фильтры для гостя и клиента
    if role in ["guest", "client"]:
        search.visible = False
        supplier_dropdown.visible = False
        asc_btn.visible = False
        desc_btn.visible = False

    add_btn = ft.ElevatedButton("Добавить товар")
    orders_btn = ft.ElevatedButton("Заказы", on_click=lambda _: page.go("/orders"))
    logout_btn = ft.ElevatedButton("Выйти")

    # Кнопка добавления товара только для администратора
    if role != "admin":
        add_btn.visible = False

    # Кнопка заказов для менеджера и администратора
    if role not in ["manager", "admin"]:
        orders_btn.visible = False

    table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Фото")),
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Название")),
            ft.DataColumn(ft.Text("Категория")),
            ft.DataColumn(ft.Text("Описание")),
            ft.DataColumn(ft.Text("Цена")),
            ft.DataColumn(ft.Text("Скидка")),
            ft.DataColumn(ft.Text("Цена со скидкой")),
            ft.DataColumn(ft.Text("Кол-во")),
            ft.DataColumn(ft.Text("Поставщик")),
            ft.DataColumn(ft.Text("Производитель")),
            ft.DataColumn(ft.Text("Ед. изм.")),
            ft.DataColumn(ft.Text("Дата")),
            ft.DataColumn(ft.Text("Действия")),
        ],
        column_spacing=5, width=1000
    )

    table_container = ft.Container(
        content=ft.Column([table], scroll=ft.ScrollMode.AUTO),
        padding=15,
    )

    current_order = {"order": "ASC"}

    def refresh_suppliers():
        supplier_dropdown.options.clear()
        supplier_dropdown.options.append(ft.dropdown.Option(text="Все поставщики", key=0))
        for sid, name in load_suppliers():
            supplier_dropdown.options.append(ft.dropdown.Option(text=name, key=sid))
        supplier_dropdown.update()

    def build_row(row):
        pid, name, price, discount, quantity, created_at, supplier_name, image_path, category, description, manufacturer, unit = row
        price = float(price)
        discount = float(discount)
        discounted_price = price * (1 - discount / 100)
        bgcolor = None

        # Цвет фона в зависимости от условий
        if quantity == 0:
            bgcolor = ft.Colors.LIGHT_BLUE_100  # Голубой фон
        elif discount > 15:
            bgcolor = "#2E8B57"  # Зелёный цвет

        # Фото товара
        if image_path and os.path.exists(image_path):
            photo = ft.Image(src=image_path, width=60, height=60, fit=ft.ImageFit.COVER, border_radius=5)
        else:
            photo = ft.Container(
                content=ft.Icon(ft.Icons.IMAGE_NOT_SUPPORTED, size=30),
                width=60,
                height=60,
                bgcolor=ft.Colors.GREY_300,
                border_radius=5,
                alignment=ft.alignment.center
            )

        def on_edit(e, pid=pid):
            open_product_form(page, product_id=pid)

        def on_delete(e, pid=pid):
            if not can_delete_product(pid):
                page.snack_bar = ft.SnackBar(ft.Text("❌ Товар присутствует в заказах — нельзя удалить."), open=True)
                page.update()
                return
            ok, err = delete_product_db(pid)
            if ok:
                page.snack_bar = ft.SnackBar(ft.Text("✅ Товар удалён."), open=True)
                load_and_show()
            else:
                page.snack_bar = ft.SnackBar(ft.Text(f"Ошибка удаления: {err}"), open=True)
            page.update()

        if role == "admin":
            action_controls = ft.Row([
                ft.IconButton(ft.Icons.EDIT, tooltip="Редактировать", on_click=on_edit),
                ft.IconButton(ft.Icons.DELETE, tooltip="Удалить", on_click=on_delete),
            ], spacing=5)
        else:
            action_controls = ft.Text("-")

        # Отображение цены с перечёркиванием при скидке
        if discount > 0:
            price_display = ft.Column([
                ft.Text(f"{price:.2f}",
                        style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH),
                        color="red",
                        size=12),
                ft.Text(f"{discounted_price:.2f}",
                        weight=ft.FontWeight.BOLD,
                        size=14)
            ], spacing=2)
        else:
            price_display = ft.Text(f"{price:.2f}", size=14)

        cells = [
            ft.DataCell(photo),
            ft.DataCell(ft.Container(ft.Text(str(pid)), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(name, max_lines=2), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(category or "-", max_lines=1), padding=6, bgcolor=bgcolor)),
            ft.DataCell(
                ft.Container(ft.Text(description or "-", max_lines=2, overflow=ft.TextOverflow.ELLIPSIS), padding=6,
                             bgcolor=bgcolor, width=150)),
            ft.DataCell(ft.Container(price_display, padding=6)),
            ft.DataCell(ft.Container(ft.Text(f"{discount:.0f}%"), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(f"{discounted_price:.2f}", weight=ft.FontWeight.BOLD), padding=6)),
            ft.DataCell(ft.Container(ft.Text(str(quantity)), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(supplier_name if supplier_name else "-"), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(manufacturer or "-"), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(unit or "-"), padding=6, bgcolor=bgcolor)),
            ft.DataCell(ft.Container(ft.Text(created_at.strftime("%Y-%m-%d %H:%M")), padding=6, bgcolor=bgcolor)),
            ft.DataCell(action_controls),
        ]
        return ft.DataRow(cells=cells)

    def load_and_show():
        table.rows.clear()

        # Для гостя и клиента не применяем поиск и фильтры
        if role in ["guest", "client"]:
            rows = fetch_products(search_text="", supplier_id=0, order=current_order["order"])
        else:
            rows = fetch_products(
                search_text=search.value.strip(),
                supplier_id=supplier_dropdown.value if supplier_dropdown.value else 0,
                order=current_order["order"]
            )

        if not rows:
            table.rows.append(ft.DataRow(cells=[ft.DataCell(ft.Text("Нет данных"))] * len(table.columns)))
        else:
            for r in rows:
                table.rows.append(build_row(r))
        table.update()

    def on_search_change(e):
        load_and_show()

    def on_supplier_change(e):
        load_and_show()

    def on_sort_asc(e):
        current_order["order"] = "ASC"
        load_and_show()

    def on_sort_desc(e):
        current_order["order"] = "DESC"
        load_and_show()

    def on_add(e):
        open_product_form(page, product_id=None)

    def on_logout(e):
        page.client_storage.remove("user_id")
        page.client_storage.remove("username")
        page.client_storage.remove("role")
        page.go("/login")

    search.on_change = on_search_change
    supplier_dropdown.on_change = on_supplier_change
    asc_btn.on_click = on_sort_asc
    desc_btn.on_click = on_sort_desc
    add_btn.on_click = on_add
    logout_btn.on_click = on_logout

    controls_top = ft.Row(
        [search, supplier_dropdown, asc_btn, desc_btn, add_btn, orders_btn, logout_btn],
        alignment=ft.MainAxisAlignment.START,
        spacing=10,
        wrap=True
    )

    header = ft.Row([
        title,
        ft.Container(expand=True),
        user_info
    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=10)

    column = ft.Column([header, controls_top, table_container], spacing=20, expand=True)

    view = ft.View(route="/main", controls=[column], padding=20, scroll=ft.ScrollMode.AUTO)
    page.views.append(view)
    page.update()
    refresh_suppliers()
    load_and_show()
    return view


# ----------------- Маршруты -----------------
def route_change(page: ft.Page):
    page.views.clear()
    if page.route == "/register":
        page.views.append(registration_view(page))
    elif page.route == "/main":
        main_view(page)
    elif page.route == "/orders":
        orders_view(page)
    elif page.route == "/product_form":
        page.go("/main")
    else:
        page.views.append(login_view(page))
    page.update()


def view_pop(page: ft.Page, e):
    if page.views:
        page.views.pop()
    if page.views:
        top_view = page.views[-1]
        page.go(top_view.route)
    else:
        page.go("/login")


# ----------------- Точка входа -----------------
def main(page: ft.Page):
    create_tables()
    page.title = "Система управления товарами"
    page.window.width = 1400
    page.window.height = 800
    page.window.resizable = True
    page.on_route_change = lambda e: route_change(page)
    page.on_view_pop = lambda e: view_pop(page, e)
    page.go("/login")


if __name__ == "__main__":
    ft.app(target=main)