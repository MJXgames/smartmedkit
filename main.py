import sqlite3
import os
from datetime import datetime
from kivy.lang import Builder
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.utils import platform  # Добавлен импорт для проверки платформы
from plyer import notification  # Добавлен импорт для уведомлений

# Импорты для Android (запускаются только на Android)
if platform == 'android':
    try:
        from android.storage import app_storage_path
        from android.permissions import request_permissions, Permission
        from jnius import autoclass

        # Класс для управления фоновым сервисом
        PythonService = autoclass('org.kivy.android.PythonService')

    except ImportError:
        # Если не на Android, эти модули недоступны
        pass

from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDFloatingActionButton
from kivymd.uix.textfield import MDTextField
from kivymd.uix.pickers import MDDatePicker, MDTimePicker
from kivymd.uix.list import TwoLineAvatarIconListItem, IconLeftWidget, IconRightWidget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.menu import MDDropdownMenu
from kivymd.toast import toast

# --- KV Layout (Интерфейс) ---
KV = '''
<ContentNavigationDrawer>:

<HealthMetricsDialogContent>:
    orientation: "vertical"
    spacing: "12dp"
    padding: "10dp"
    size_hint_y: None
    height: self.minimum_height

    MDLabel:
        id: metrics_date
        text: ""
        font_style: "H6"
        halign: "center"
        size_hint_y: None
        height: self.texture_size[1] + dp(20)

    MDGridLayout:
        cols: 2
        spacing: "15dp"
        padding: "10dp"
        size_hint_y: None
        height: self.minimum_height

        MDLabel:
            text: "Пульс:"
            halign: "right"
            font_style: "Subtitle1"
            bold: True
            size_hint_y: None
            height: self.texture_size[1]

        MDLabel:
            id: metrics_pulse
            text: "—"
            font_style: "Subtitle1"
            size_hint_y: None
            height: self.texture_size[1]

        MDLabel:
            text: "Давление:"
            halign: "right"
            font_style: "Subtitle1"
            bold: True
            size_hint_y: None
            height: self.texture_size[1]

        MDLabel:
            id: metrics_pressure
            text: "—"
            font_style: "Subtitle1"
            size_hint_y: None
            height: self.texture_size[1]

        MDLabel:
            text: "ИМТ:"
            halign: "right"
            font_style: "Subtitle1"
            bold: True
            size_hint_y: None
            height: self.texture_size[1]

        MDLabel:
            id: metrics_bmi
            text: "—"
            font_style: "Subtitle1"
            size_hint_y: None
            height: self.texture_size[1]

<AddMedicineContent>:
    orientation: "vertical"
    spacing: "12dp"
    size_hint_y: None
    height: "400dp"

    MDTextField:
        id: med_name
        hint_text: "Название лекарства/процедуры"

    MDTextField:
        id: med_type
        hint_text: "Вид (Таблетки, Капсулы...)"

    MDTextField:
        id: med_qty
        hint_text: "Кол-во (шт)"
        input_filter: "int"

    MDTextField:
        id: med_dose
        hint_text: "Дозировка (напр. 500мг)"

    MDRaisedButton:
        id: date_btn
        text: "Выбрать дату окончания"
        on_release: app.show_date_picker()

    MDRaisedButton:
        id: time_btn
        text: "Время приема (Будильник)"
        on_release: app.show_time_picker()

    MDTextField:
        id: family_selector
        hint_text: "Для кого (Имя)"
        text: "Я"

<TakeMedicineContent>:
    orientation: "vertical"
    spacing: "15dp"
    padding: "10dp"
    size_hint_y: None
    height: "200dp"

    MDLabel:
        text: "Сколько таблеток принимаете?"
        font_style: "H6"
        halign: "center"
        size_hint_y: None
        height: self.texture_size[1] + dp(10)

    MDTextField:
        id: take_qty
        hint_text: "Количество (например, 2)"
        input_filter: "int"
        text: "1"
        halign: "center"

    MDLabel:
        id: available_qty_label
        text: ""
        theme_text_color: "Hint"
        halign: "center"
        size_hint_y: None
        height: self.texture_size[1]

MDScreen:

    MDBottomNavigation:
        panel_color: 1, 1, 1, 1  # Белый фон панели
        selected_color_background: 0, 0, 1, .1
        text_color_active: 0.2, 0.2, 0.8, 1

        # --- Вкладка 1: Аптечка и Лечение ---
        MDBottomNavigationItem:
            name: 'screen_kit'
            text: 'Аптечка'
            icon: 'medical-bag' # Чемодан с крестом

            MDBoxLayout:
                orientation: 'vertical'

                MDTopAppBar:
                    title: "Умная Аптечка"
                    elevation: 4

                ScrollView:
                    MDList:
                        id: container_kit

                MDFloatingActionButton:
                    icon: "plus"
                    pos_hint: {"right": .95, "y": .05}
                    elevation: 0  # Убрали тень
                    md_bg_color: app.theme_cls.primary_color
                    on_release: app.show_add_dialog()
                    padding: "10dp"

        # --- Вкладка 2: Статистика ---
        MDBottomNavigationItem:
            name: 'screen_stats'
            text: 'История'
            icon: 'chart-bar' # График

            MDBoxLayout:
                orientation: 'vertical'
                MDTopAppBar:
                    title: "История приемов"

                ScrollView:
                    MDList:
                        id: container_history

        # --- Вкладка 3: Профиль ---
        MDBottomNavigationItem:
            name: 'screen_profile'
            text: 'Профиль'
            icon: 'account' # Человечек

            ScrollView:
                MDBoxLayout:
                    orientation: 'vertical'
                    padding: "20dp"
                    spacing: "15dp"
                    adaptive_height: True

                    MDLabel:
                        text: "Медицинский профиль"
                        font_style: "H5"
                        halign: "center"

                    MDTextField:
                        id: health_pulse
                        hint_text: "Пульс (уд/мин)"
                        input_filter: "int"
                        icon_right: "heart-pulse"

                    MDTextField:
                        id: health_pressure
                        hint_text: "Давление (напр. 120/80)"
                        icon_right: "gauge"

                    MDTextField:
                        id: health_bmi
                        hint_text: "ИМТ (Индекс массы тела)"
                        icon_right: "human-male-height"

                    MDRaisedButton:
                        text: "Сохранить показатели"
                        pos_hint: {"center_x": .5}
                        on_release: app.save_health_metrics()

                    MDLabel:
                        text: "Семейный контроль"
                        font_style: "H6"
                        halign: "center"
                        padding_y: "20dp"

                    MDTextField:
                        id: new_family_member
                        hint_text: "Имя члена семьи"

                    MDRaisedButton:
                        text: "Добавить члена семьи"
                        pos_hint: {"center_x": .5}
                        on_release: app.add_family_member()

                    MDLabel:
                        text: "b0.5.3"
                        theme_text_color: "Hint"
                        halign: "center"
                        font_style: "Caption"

'''


class AddMedicineContent(MDBoxLayout):
    pass


class TakeMedicineContent(MDBoxLayout):
    """Диалоговое окно для указания количества принимаемых таблеток"""
    pass


class HealthMetricsDialogContent(MDBoxLayout):
    """Диалоговое окно для показа деталей замера здоровья"""
    pass


class MyFirstAidKitApp(MDApp):
    dialog = None
    db_conn = None
    cursor = None
    temp_date = ""
    temp_time = ""

    # Хранилище для метрик здоровья по датам
    health_metrics_by_date = {}

    # Хранилище для текущего лекарства, которое принимаем
    current_med_to_take = None

    def build(self):
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Light"
        # Window.size = (360, 640)  # Эмуляция размера телефона на ПК. Закомментировано для Android.
        return Builder.load_string(KV)

    def on_start(self):
        # Инициализация БД
        self.connect_db()
        self.create_tables()
        self.check_first_run()
        self.load_kit_data()
        self.load_history()

        # Загружаем метрики здоровья
        self.load_health_metrics()

        # Запуск фонового сервиса для уведомлений (для Android)
        self.start_android_service()
        # УДАЛЕНО: Clock.schedule_interval(self.check_reminders, 60)

    # --- Database Logic ---
    def connect_db(self):
        db_name = "first_aid.db"

        # Определяем путь к БД в зависимости от платформы
        if platform == "android":
            # Используем директорию для пользовательских данных приложения на Android
            db_path = os.path.join(self.user_data_dir, db_name)
        else:
            # Для ПК (Windows/Linux/Mac) используем текущую директорию
            db_path = db_name

        self.db_conn = sqlite3.connect(db_path)
        self.cursor = self.db_conn.cursor()

    def create_tables(self):
        # Таблица профилей
        self.cursor.execute("""
                            CREATE TABLE IF NOT EXISTS profiles
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                name
                                TEXT,
                                age
                                INTEGER,
                                gender
                                TEXT
                            )
                            """)
        # Таблица лекарств/лечения
        self.cursor.execute("""
                            CREATE TABLE IF NOT EXISTS medicines
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                name
                                TEXT,
                                type
                                TEXT,
                                quantity
                                INTEGER,
                                dosage
                                TEXT,
                                expiry_date
                                TEXT,
                                time_alert
                                TEXT,
                                owner_name
                                TEXT
                            )
                            """)
        # Таблица истории
        self.cursor.execute("""
                            CREATE TABLE IF NOT EXISTS history
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                action
                                TEXT,
                                date_time
                                TEXT
                            )
                            """)
        # Таблица показателей
        self.cursor.execute("""
                            CREATE TABLE IF NOT EXISTS metrics
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY
                                AUTOINCREMENT,
                                pulse
                                INTEGER,
                                pressure
                                TEXT,
                                bmi
                                REAL,
                                date_added
                                TEXT
                            )
                            """)
        self.db_conn.commit()

    # --- Profile & First Run ---
    def check_first_run(self):
        self.cursor.execute("SELECT count(*) FROM profiles")
        if self.cursor.fetchone()[0] == 0:
            self.show_welcome_dialog()

    def show_welcome_dialog(self):
        # Упрощенная регистрация при первом входе
        self.dialog = MDDialog(
            title="Добро пожаловать!",
            text="Давайте создадим ваш профиль.\nКак вас зовут?",
            type="custom",
            content_cls=MDTextField(hint_text="Ваше имя"),
            buttons=[
                MDRaisedButton(text="Создать", on_release=self.create_initial_profile)
            ]
        )
        self.dialog.open()

    def create_initial_profile(self, instance):
        name = self.dialog.content_cls.text
        if name:
            self.cursor.execute("INSERT INTO profiles (name, age, gender) VALUES (?, ?, ?)", (name, 0, "Не указан"))
            self.db_conn.commit()
            self.dialog.dismiss()
            toast(f"Профиль {name} создан")

    # --- Adding Medicines/Treatments ---
    def show_add_dialog(self):
        self.add_content = AddMedicineContent()
        self.dialog = MDDialog(
            title="Добавить лечение/лекарство",
            type="custom",
            content_cls=self.add_content,
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda x: self.dialog.dismiss()),
                MDRaisedButton(text="Сохранить", on_release=self.save_medicine)
            ]
        )
        self.dialog.open()

    def show_date_picker(self):
        date_dialog = MDDatePicker()
        date_dialog.bind(on_save=self.on_date_save)
        date_dialog.open()

    def on_date_save(self, instance, value, date_range):
        self.temp_date = str(value)
        self.add_content.ids.date_btn.text = str(value)

    def show_time_picker(self):
        time_dialog = MDTimePicker()
        time_dialog.bind(on_save=self.on_time_save)
        time_dialog.open()

    def on_time_save(self, instance, time):
        self.temp_time = str(time)
        self.add_content.ids.time_btn.text = str(time)

    def save_medicine(self, instance):
        c = self.add_content.ids
        name = c.med_name.text
        m_type = c.med_type.text
        qty = c.med_qty.text
        dose = c.med_dose.text
        owner = c.family_selector.text

        if name:
            self.cursor.execute("""
                                INSERT INTO medicines (name, type, quantity, dosage, expiry_date, time_alert, owner_name)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                                """, (name, m_type, qty, dose, self.temp_date, self.temp_time, owner))
            self.db_conn.commit()
            self.load_kit_data()
            self.dialog.dismiss()
            toast("Лекарство добавлено")
            # Сброс временных переменных
            self.temp_date = ""
            self.temp_time = ""

    # --- Displaying Data ---
    def load_kit_data(self):
        self.root.ids.container_kit.clear_widgets()
        self.cursor.execute("SELECT * FROM medicines")
        rows = self.cursor.fetchall()

        for row in rows:
            # row: id, name, type, qty, dose, expiry, time, owner
            details = f"{row[7]} | {row[2]} | {row[3]} шт. | {row[6]}"
            item = TwoLineAvatarIconListItem(
                text=row[1],
                secondary_text=details
            )
            # Иконка слева (тип)
            icon = IconLeftWidget(icon="pill" if "таб" in row[2].lower() else "medical-bag")

            # Кнопка принятия (теперь открывает диалог выбора количества)
            btn = IconRightWidget(icon="check-circle-outline", on_release=lambda x, i=row: self.show_take_dialog(i))

            item.add_widget(icon)
            item.add_widget(btn)
            self.root.ids.container_kit.add_widget(item)

    def show_take_dialog(self, med_data):
        """Показать диалог для выбора количества принимаемых таблеток"""
        self.current_med_to_take = med_data

        # Создаем содержимое диалога
        take_content = TakeMedicineContent()
        take_content.ids.available_qty_label.text = f"Доступно: {med_data[3]} шт."

        self.dialog = MDDialog(
            title=f"Принять {med_data[1]}",
            type="custom",
            content_cls=take_content,
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda x: self.dialog.dismiss()),
                MDRaisedButton(text="Принять", on_release=self.confirm_take_medicine)
            ]
        )
        self.dialog.open()

    def confirm_take_medicine(self, instance):
        """Подтверждение приема лекарства с указанным количеством"""
        if not self.current_med_to_take:
            return

        take_content = self.dialog.content_cls
        take_qty = take_content.ids.take_qty.text

        if not take_qty or not take_qty.isdigit():
            toast("Введите корректное количество")
            return

        take_qty = int(take_qty)
        if take_qty <= 0:
            toast("Количество должно быть больше 0")
            return

        med_id = self.current_med_to_take[0]
        med_name = self.current_med_to_take[1]
        current_qty = self.current_med_to_take[3]

        # Проверяем, есть ли достаточное количество
        if not current_qty or not str(current_qty).isdigit():
            current_qty = 0
        else:
            current_qty = int(current_qty)

        if current_qty < take_qty:
            toast(f"Недостаточно! Доступно: {current_qty} шт.")
            return

        new_qty = current_qty - take_qty

        # Обновляем количество в БД
        self.cursor.execute("UPDATE medicines SET quantity=? WHERE id=?", (new_qty, med_id))

        # Пишем в историю с указанием количества
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        action_text = f"Принято: {med_name}"
        if take_qty > 1:
            action_text = f"Принято: {med_name} ({take_qty} шт.)"

        self.cursor.execute("INSERT INTO history (action, date_time) VALUES (?, ?)",
                            (action_text, now))
        self.db_conn.commit()

        # Если количество стало 0, удаляем лекарство из базы
        if new_qty <= 0:
            self.cursor.execute("DELETE FROM medicines WHERE id=?", (med_id,))
            self.db_conn.commit()
            toast(f"Лекарство '{med_name}' закончилось")
        else:
            toast(f"Принято: {med_name} ({take_qty} шт.)")

        # Закрываем диалог и обновляем данные
        self.dialog.dismiss()
        self.load_kit_data()
        self.load_history()

        # Сбрасываем текущее лекарство
        self.current_med_to_take = None

    def load_history(self):
        self.root.ids.container_history.clear_widgets()
        self.cursor.execute("SELECT * FROM history ORDER BY id DESC")
        for row in self.cursor.fetchall():
            item = TwoLineAvatarIconListItem(
                text=row[1],
                secondary_text=row[2]
            )

            # Определяем иконку в зависимости от типа записи
            if row[1].startswith("Замер здоровья"):
                icon_name = "heart-flash"
                # Привязываем обработчик клика для записей о замере здоровья
                item.bind(on_release=lambda x, date_str=row[2]: self.show_health_metrics_details(date_str))
            elif row[1].startswith("Принято"):
                icon_name = "pill"
            else:
                icon_name = "history"

            item.add_widget(IconLeftWidget(icon=icon_name))
            self.root.ids.container_history.add_widget(item)

    def load_health_metrics(self):
        """Загружаем все метрики здоровья из базы"""
        self.cursor.execute("SELECT * FROM metrics ORDER BY date_added DESC")
        metrics = self.cursor.fetchall()

        self.health_metrics_by_date = {}
        for metric in metrics:
            # metric: id, pulse, pressure, bmi, date_added
            date_key = metric[4]  # date_added
            self.health_metrics_by_date[date_key] = {
                'pulse': metric[1],
                'pressure': metric[2],
                'bmi': metric[3]
            }

    def show_health_metrics_details(self, date_str):
        """Показать детали замера здоровья для указанной даты"""
        # Извлекаем дату из строки (может быть в формате YYYY-MM-DD HH:MM или просто YYYY-MM-DD)
        date_only = date_str.split()[0] if ' ' in date_str else date_str

        if date_only in self.health_metrics_by_date:
            metrics = self.health_metrics_by_date[date_only]

            # Создаем содержимое диалога
            dialog_content = HealthMetricsDialogContent()

            # Устанавливаем значения
            dialog_content.ids.metrics_date.text = f"Дата замера: {date_only}"
            dialog_content.ids.metrics_pulse.text = str(metrics['pulse']) if metrics['pulse'] else "—"
            dialog_content.ids.metrics_pressure.text = metrics['pressure'] if metrics['pressure'] else "—"
            dialog_content.ids.metrics_bmi.text = str(metrics['bmi']) if metrics['bmi'] else "—"

            # Создаем и показываем диалог
            self.dialog = MDDialog(
                title="Детали замера здоровья",
                type="custom",
                content_cls=dialog_content,
                buttons=[
                    MDRaisedButton(text="Закрыть", on_release=lambda x: self.dialog.dismiss())
                ],
                size_hint=(0.8, None),
                height="300dp"
            )
            self.dialog.open()
        else:
            # Если метрики для этой даты не найдены
            self.dialog = MDDialog(
                title="Информация",
                text=f"Детальные показатели для даты {date_only} не найдены.",
                buttons=[
                    MDRaisedButton(text="OK", on_release=lambda x: self.dialog.dismiss())
                ]
            )
            self.dialog.open()

    # --- Health Metrics & Family ---
    def save_health_metrics(self):
        p = self.root.ids.health_pulse.text
        bp = self.root.ids.health_pressure.text
        bmi = self.root.ids.health_bmi.text
        now = datetime.now().strftime("%Y-%m-%d")

        if p or bp or bmi:
            self.cursor.execute("INSERT INTO metrics (pulse, pressure, bmi, date_added) VALUES (?, ?, ?, ?)",
                                (p if p else None, bp if bp else None, bmi if bmi else None, now))
            self.db_conn.commit()

            # Обновляем локальное хранилище метрик
            self.health_metrics_by_date[now] = {
                'pulse': p if p else None,
                'pressure': bp if bp else None,
                'bmi': bmi if bmi else None
            }

            toast("Показатели сохранены")

            # Также добавляем запись в историю для наглядности
            self.cursor.execute("INSERT INTO history (action, date_time) VALUES (?, ?)",
                                (f"Замер здоровья: {bp if bp else 'Новые показатели'}", now))
            self.db_conn.commit()

            # Очищаем поля ввода
            self.root.ids.health_pulse.text = ""
            self.root.ids.health_pressure.text = ""
            self.root.ids.health_bmi.text = ""

            self.load_history()

    def add_family_member(self):
        name = self.root.ids.new_family_member.text
        if name:
            self.cursor.execute("INSERT INTO profiles (name, age, gender) VALUES (?, ?, ?)", (name, 0, "n/a"))
            self.db_conn.commit()
            toast(f"{name} добавлен в семью")
            self.root.ids.new_family_member.text = ""

    # --- Android Service Launch (NEW) ---
    def start_android_service(self):
        """Запуск фонового сервиса Android."""
        if platform == 'android':
            try:
                # 1. Запрашиваем разрешение на уведомления (требуется на Android 13+)
                request_permissions([Permission.POST_NOTIFICATIONS])

                # 2. Убеждаемся, что сервис будет перезапущен, если система его убьет
                PythonService.mService.setAutoRestartService(True)

                # 3. Запускаем сервис (имя MyFirstAidKitService должно быть в buildozer.spec)
                service_name = 'MyFirstAidKitService'

                # Получаем класс сервиса
                Service = autoclass(f'{self.get_context().getPackageName()}.{service_name}')

                # Запуск с указанием входной точки (service_entry)
                Service.start(service_name, 'service_entry')

                toast("Фоновый будильник запущен")

            except Exception as e:
                # Если произошла ошибка (например, нет jnius на ПК или ошибка разрешений)
                print(f"Service start error: {e}")
                toast("Ошибка запуска будильника")


# --- Android Service & Notification Logic (NEW) ---
# Эти функции будут выполняться в фоновом потоке, отдельно от Kivy App.

def get_db_path():
    """Получает корректный путь к базе данных для фонового сервиса."""
    db_name = "first_aid.db"
    if platform == 'android':
        try:
            # Для сервиса используем app_storage_path
            return os.path.join(app_storage_path(), db_name)
        except NameError:
            return db_name
    else:
        return db_name


def notify_user(title, message):
    """Отправляет системное уведомление через Plyer."""
    notification.notify(
        title=title,
        message=message,
        app_name='Умная Аптечка',
        timeout=10
    )


def check_reminders_service(dt):
    """Фоновая функция для проверки БД и отправки уведомлений."""
    db_path = get_db_path()

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        current_time = datetime.now().strftime("%H:%M:%S")
        curr_short = current_time[:5]

        # Выборка лекарств
        cursor.execute("SELECT name FROM medicines WHERE time_alert IS NOT NULL AND substr(time_alert, 1, 5) = ?",
                       (curr_short,))
        meds = cursor.fetchall()

        conn.close()

        if meds:
            for med in meds:
                med_name = med[0]
                # Отправка уведомления
                notify_user("💊 Время лекарства!", f"Пора принять: {med_name}")

    except Exception as e:
        # Лог ошибок для отладки
        print(f"Service Error checking reminders: {e}")

    # Функция, которая будет запущена Buildozer как "Service Entry Point"


def service_entry(loop, *args):
    """Главный входной файл для фонового сервиса Buildozer."""
    # Фоновый цикл, который будет проверять время каждую минуту
    Clock.schedule_interval(check_reminders_service, 60)
    loop.run()


if __name__ == '__main__':
    MyFirstAidKitApp().run()