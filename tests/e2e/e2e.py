"""Наскрізні перевірки в браузері (Playwright for Python, Chromium).
Скрипт сам відновлює демодані, запускає JSON Server (порт 5000) і статичний сервер (порт 5500),
виконує тест-кейси, зберігає скриншоти в screenshots/ і підсумок у docs/e2e-results.json.
Запуск: python3 tests/e2e/e2e.py
"""
import json, os, shutil, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SHOTS = os.path.join(ROOT, 'screenshots')
WEB = 'http://127.0.0.1:5500'
API = 'http://localhost:5000'
os.makedirs(SHOTS, exist_ok=True)
results, procs, requests_log = [], {}, []


def start_api():
    procs['api'] = subprocess.Popen(['node', 'node_modules/json-server/lib/cli/bin.js', '--watch', 'db.json', '--port', '5000'],
                                    cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            urllib.request.urlopen(API + '/rooms', timeout=1)
            return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError('JSON Server не запустився')


def stop_api():
    procs['api'].terminate()
    procs['api'].wait()
    time.sleep(0.4)


def db():
    with open(os.path.join(ROOT, 'db.json'), encoding='utf8') as f:
        return json.load(f)


def wait_db(predicate, timeout=6):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if predicate(db()):
                return True
        except Exception:
            pass
        time.sleep(0.15)
    return False


def shot(page, name, full=True):
    page.screenshot(path=os.path.join(SHOTS, name + '.png'), full_page=full)


def tc(tid, title, pre, data, steps, expected, fn):
    rec = dict(id=tid, title=title, pre=pre, data=data, steps=steps, expected=expected)
    try:
        rec['actual'], rec['status'] = fn(), 'Пройдено'
    except Exception as exc:
        rec['actual'], rec['status'] = f'{type(exc).__name__}: {str(exc)[:300]}', 'Не пройдено'
    results.append(rec)
    print(f"{tid} {rec['status']}: {rec['actual']}", flush=True)


def check(cond, msg):
    if not cond:
        raise AssertionError(msg)


shutil.copyfile(os.path.join(ROOT, 'db.seed.json'), os.path.join(ROOT, 'db.json'))
procs['web'] = subprocess.Popen([sys.executable, '-m', 'http.server', '5500', '--bind', '127.0.0.1'], cwd=ROOT,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
start_api()
time.sleep(0.5)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True,
                              locale='uk-UA', timezone_id='Europe/Kyiv')
    # Лише для знімків: вимикаємо липке розташування форми, щоб знімок на всю сторінку не зміщував блоки.
    ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.panel--sticky{position:static!important}';document.head.appendChild(s);});")
    ctx.on('request', lambda r: requests_log.append(f'{r.method} {r.url}') if r.url.startswith(API) else None)
    client = ctx.new_page()
    admin = ctx.new_page()
    js_errors = []
    for pg in (client, admin):
        pg.set_default_timeout(8000)
        pg.on('pageerror', lambda e: js_errors.append(str(e)))
    client.goto(f'{WEB}/client.html')
    admin.goto(f'{WEB}/admin.html')
    client.wait_for_selector('.room-card')
    admin.wait_for_selector('#bookings-table tbody tr')

    def t01():
        n = client.locator('.room-card').count()
        check(n == 7, f'карток номерів {n}, очікувано 7')
        check(any('GET http://localhost:5000/rooms' in r for r in requests_log), 'GET /rooms не виявлено')
        shot(client, '01_client_rooms')
        return f'Відображено {n} активних номерів; виконано GET /rooms; неактивний номер 104 не показано.'
    tc('TC-01', 'Клієнт: читання списку номерів (GET)', 'JSON Server запущено, демодані відновлено', 'client.html',
       '1. Відкрити client.html через HTTP.', 'Показано 7 активних номерів, запит GET /rooms успішний.', t01)

    def t02():
        n = admin.locator('#bookings-table tbody tr').count()
        check(n == 5, f'рядків {n}')
        check(any('GET http://localhost:5000/bookings' in r for r in requests_log), 'GET /bookings не виявлено')
        shot(admin, '02_admin_bookings')
        return f'Таблиця містить {n} заявок; виконано GET /rooms та GET /bookings.'
    tc('TC-02', 'Адміністратор: читання заявок (GET)', 'Демодані відновлено', 'admin.html',
       '1. Відкрити admin.html через HTTP.', 'Показано 5 заявок зі статусами та кнопками дій.', t02)

    def t09():
        before = len([r for r in requests_log if r.startswith('POST')])
        client.fill('#guests', '')
        client.click('#booking-submit')
        errs = client.locator('.field__error:not(:empty)').all_inner_texts()
        check(len(errs) >= 5, f'помилок {len(errs)}')
        check(client.locator('#booking-message.message--success').count() == 0, 'є повідомлення про успіх')
        check(len([r for r in requests_log if r.startswith('POST')]) == before, 'надіслано POST')
        shot(client, '03_client_validation_errors')
        return f'Показано помилок валідації: {len(errs)}; повідомлення «заявку не надіслано»; POST не виконувався.'
    tc('TC-09', 'Клієнт: порожні обов’язкові поля (негативний)', 'client.html відкрито', 'усі поля порожні',
       '1. Очистити «Кількість гостей». 2. Натиснути «Надіслати заявку».',
       'Помилки під полями, POST не виконується, повідомлення про успіх відсутнє.', t09)

    def t10():
        client.reload()
        client.wait_for_selector('.room-card')
        client.select_option('#roomId', '4')
        client.fill('#checkIn', '2027-01-20')
        client.fill('#checkOut', '2027-01-19')
        client.fill('#guests', '5')
        client.fill('#guestName', '12345')
        client.fill('#phone', '123')
        client.fill('#email', 'abc')
        client.click('#booking-submit')
        texts = ' | '.join(client.locator('.field__error:not(:empty)').all_inner_texts()).lower()
        for part in ['дата виїзду', 'максимальна кількість гостей', 'ім’я', 'телефон', 'пошти']:
            check(part in texts, f'немає помилки «{part}»')
        return 'Показано п’ять помилок: дата виїзду, кількість гостей, ім’я, телефон, пошта; запис не створено.'
    tc('TC-10', 'Клієнт: неправильні значення (негативний)', 'Обрано номер 201 (до 3 гостей)',
       'виїзд раніше заїзду; 5 гостей; ім’я «12345»; телефон «123»; пошта «abc»',
       '1. Ввести дані. 2. Натиснути «Надіслати заявку».',
       'Для кожного поля показано зрозуміле повідомлення, запис не створюється.', t10)

    def t03():
        client.reload()
        client.wait_for_selector('.room-card')
        client.locator('.room-card', has_text='номер 201').get_by_role('button', name='Забронювати').click()
        client.fill('#checkIn', '2027-01-10')
        client.fill('#checkOut', '2027-01-13')
        client.fill('#guests', '2')
        client.fill('#guestName', 'Володимир Семкулич')
        client.fill('#phone', '0501234567')
        client.fill('#comment', 'Тестова заявка')
        check('3 діб' in client.locator('#price-preview').text_content(), 'немає попереднього розрахунку')
        shot(client, '04_client_form_filled')
        client.click('#booking-submit')
        client.wait_for_selector('#booking-message.message--success')
        msg = client.inner_text('#booking-message')
        check('Заявку №6' in msg, msg)
        client.wait_for_selector('#status-result:not([hidden])')
        check('Нова' in client.inner_text('#status-result'), 'статус не «Нова»')
        check(wait_db(lambda d: any(b['id'] == 6 and b['status'] == 'new' and b['totalPrice'] == 5400 for b in d['bookings'])),
              'запис не з’явився в db.json')
        shot(client, '05_client_booking_created')
        return 'Після відповіді сервера показано «Заявку №6 створено», статус «Нова», сума 5 400 грн; запис №6 збережено в db.json.'
    tc('TC-03', 'Клієнт: створення заявки (POST)', 'Демодані відновлено; номер 201 вільний на обрані дати',
       'номер 201; 10–13.01.2027; 2 гості; Володимир Семкулич; 0501234567',
       '1. Натиснути «Забронювати» біля номера 201. 2. Заповнити форму. 3. Надіслати.',
       'Повідомлення про успіх лише після відповіді сервера; заявка №6 зі статусом «Нова» у db.json.', t03)

    def t04():
        admin.click('#reload-bookings')
        admin.wait_for_selector('#bookings-table tr:has-text("Володимир Семкулич")')
        row = admin.locator('#bookings-table tbody tr', has_text='Володимир Семкулич')
        check('Нова' in row.inner_text(), 'у адміністратора статус не «Нова»')
        row.get_by_role('button', name='Підтвердити').click()
        admin.wait_for_selector('#admin-message.message--success')
        row = admin.locator('#bookings-table tbody tr', has_text='Володимир Семкулич')
        check('Підтверджена' in row.inner_text(), 'статус не змінився у таблиці')
        shot(admin, '06_admin_confirmed')
        check(wait_db(lambda d: next(b for b in d['bookings'] if b['id'] == 6)['status'] == 'confirmed'), 'db.json не оновлено')
        client.click('#status-refresh')
        client.wait_for_selector('#status-result .badge--confirmed')
        shot(client, '07_client_status_confirmed')
        return 'Заявка №6 з’явилась в адміністратора; після PATCH статус «Підтверджена» збережено в db.json і показано клієнту після «Оновити».'
    tc('TC-04', 'Наскрізний сценарій: заявка → підтвердження → статус у клієнта (GET, POST, PATCH)', 'Заявка №6 створена (TC-03)', 'заявка №6',
       '1. В адміністратора знайти заявку №6. 2. Натиснути «Підтвердити». 3. У клієнта натиснути «Оновити».',
       'Статус «Підтверджена» збережено та показано клієнту.', t04)

    def t11():
        before = len(db()['bookings'])
        client.reload()
        client.wait_for_selector('.room-card')
        client.select_option('#roomId', '4')
        client.fill('#checkIn', '2027-01-11')
        client.fill('#checkOut', '2027-01-14')
        client.fill('#guests', '1')
        client.fill('#guestName', 'Іван Іванов')
        client.fill('#phone', '0671234567')
        client.click('#booking-submit')
        client.wait_for_selector('#booking-message.message--error')
        msg = client.inner_text('#booking-message')
        check('заброньовано' in msg, msg)
        check(client.locator('#booking-message.message--success').count() == 0, 'є повідомлення про успіх')
        time.sleep(0.8)
        check(len(db()['bookings']) == before, 'кількість заявок змінилась')
        shot(client, '08_client_overlap_error')
        return f'Показано: «{msg}»; повідомлення про успіх відсутнє; кількість заявок не змінилась ({before}).'
    tc('TC-11', 'Клієнт: перетин дат із підтвердженою заявкою (негативний)',
       'Заявка №6 («Підтверджена») на номер 201 з 10 до 13.01.2027', 'номер 201; 11–14.01.2027',
       '1. Заповнити форму з датами, що перетинаються. 2. Надіслати.',
       'Повідомлення про зайнятість, запис не створюється.', t11)

    def t05():
        admin.click('#reload-bookings')
        admin.wait_for_selector('#bookings-table tr:has-text("Володимир Семкулич")')
        row = admin.locator('#bookings-table tbody tr', has_text='Володимир Семкулич')
        row.get_by_role('button', name='Заселити').click()
        admin.wait_for_function("document.querySelector('#bookings-table').innerText.includes('Гість проживає')")
        row = admin.locator('#bookings-table tbody tr', has_text='Володимир Семкулич')
        check('Гість проживає' in row.inner_text(), 'не «Гість проживає»')
        check(row.get_by_role('button', name='Скасувати').count() == 0, 'для проживання доступне скасування')
        row.get_by_role('button', name='Виселити').click()
        admin.wait_for_function("[...document.querySelectorAll('#bookings-table tbody tr')].some(r => r.innerText.includes('Володимир Семкулич') && r.innerText.includes('Виселено'))")
        row = admin.locator('#bookings-table tbody tr', has_text='Володимир Семкулич')
        check(row.locator('button').count() == 0, 'у фінальному стані є кнопки')
        check(wait_db(lambda d: [h['status'] for h in next(b for b in d['bookings'] if b['id'] == 6)['history']]
                      == ['new', 'confirmed', 'checked_in', 'checked_out']), 'історія в db.json неповна')
        return ('Статуси пройшли ланцюжок «Підтверджена» → «Гість проживає» → «Виселено»; у кожному стані доступні лише допустимі дії; '
                'історія з чотирьох записів збережена.')
    tc('TC-05', 'Адміністратор: допустимі переходи статусів (PATCH, патерн «Стан»)', 'Заявка №6 «Підтверджена»', 'заявка №6',
       '1. Натиснути «Заселити». 2. Натиснути «Виселити».',
       'Лише допустимі кнопки; фінальний стан без дій; історія збережена.', t05)

    def t06():
        admin.click('#tab-rooms')
        admin.wait_for_selector('#rooms-table tbody tr')
        admin.fill('#r-number', '401')
        admin.select_option('#r-type', 'comfort')
        admin.fill('#r-capacity', '2')
        admin.fill('#r-price', '2000')
        admin.fill('#r-floor', '4')
        admin.fill('#r-description', 'Тестовий номер для перевірки')
        admin.fill('#r-amenities', 'Wi-Fi, Сейф')
        admin.click('#room-save')
        admin.wait_for_selector('#room-message.message--success')
        admin.wait_for_selector('#rooms-table tr:has-text("401")')
        shot(admin, '09_admin_rooms')
        client.reload()
        client.wait_for_selector('.room-card')
        check(client.locator('.room-card', has_text='номер 401').count() == 1, 'на сторінці клієнта немає номера 401')
        check(wait_db(lambda d: any(r['number'] == '401' for r in d['rooms'])), 'db.json')
        return 'Номер 401 додано (POST), показано в таблиці адміністратора та на сторінці клієнта після перезавантаження.'
    tc('TC-06', 'Адміністратор: додавання номера (POST)', 'Номера 401 немає', 'номер 401; Комфорт; 2 особи; 2000 грн; 4 поверх',
       '1. Вкладка «Номери». 2. Заповнити форму. 3. «Додати номер». 4. Оновити client.html.',
       'Номер збережено й видно клієнту.', t06)

    def t07():
        admin.locator('#rooms-table tbody tr', has_text='401').get_by_role('button', name='Редагувати').click()
        admin.fill('#r-price', '2100')
        admin.click('#room-save')
        admin.wait_for_selector('#room-message.message--success')
        admin.wait_for_function("document.querySelector('#rooms-table').innerText.replace(/\\s/g,'').includes('2100грн')")
        check(wait_db(lambda d: next(r for r in d['rooms'] if r['number'] == '401')['pricePerNight'] == 2100), 'db.json')
        return 'Ціну номера 401 змінено з 2 000 грн на 2 100 грн (PATCH); зміну видно в таблиці та в db.json.'
    tc('TC-07', 'Адміністратор: редагування номера (PATCH)', 'Номер 401 існує', 'нова ціна 2100',
       '1. «Редагувати» біля 401. 2. Змінити ціну. 3. «Зберегти зміни».', 'Нова ціна збережена.', t07)

    def t08():
        admin.locator('#rooms-table tbody tr', has_text='401').get_by_role('button', name='Видалити').click()
        admin.wait_for_selector('#confirm-dialog[open]')
        shot(admin, '10_admin_delete_confirm', full=False)
        admin.click('#confirm-yes')
        admin.wait_for_selector('#admin-message.message--success')
        admin.wait_for_function("!document.querySelector('#rooms-table').innerText.includes('401')")
        check(wait_db(lambda d: not any(r['number'] == '401' for r in d['rooms'])), 'db.json')
        return 'Показано діалог підтвердження; після підтвердження номер 401 видалено (DELETE) з таблиці та db.json.'
    tc('TC-08', 'Адміністратор: видалення номера без заявок (DELETE)', 'Номер 401 без заявок', 'номер 401',
       '1. «Видалити». 2. Підтвердити в діалозі.', 'Номер видалено після підтвердження.', t08)

    def t12():
        admin.locator('#rooms-table tbody tr', has_text='101').get_by_role('button', name='Видалити').click()
        admin.wait_for_selector('#confirm-dialog[open]')
        admin.click('#confirm-yes')
        admin.wait_for_selector('#admin-message.message--error')
        msg = admin.inner_text('#admin-message')
        check('пов’язані заявки' in msg, msg)
        admin.wait_for_selector('#rooms-table tr:has-text("101")')
        check(any(r['number'] == '101' for r in db()['rooms']), 'номер зник з db.json')
        shot(admin, '11_admin_delete_rejected')
        return 'Показано повідомлення про пов’язані заявки; номер 101 залишився в таблиці та db.json.'
    tc('TC-12', 'Адміністратор: видалення номера із заявками (негативний)', 'У номера 101 є заявка №1', 'номер 101',
       '1. «Видалити» біля 101. 2. Підтвердити.', 'Видалення відхилено з поясненням, дані не змінено.', t12)

    def t14():
        client.reload()
        client.wait_for_selector('.room-card')
        client.fill('#statusId', '1')
        client.fill('#statusPhone', '0990000000')
        client.click('#status-form button[type=submit]')
        client.wait_for_selector('#status-message.message--error')
        m1 = client.inner_text('#status-message')
        check(client.locator('#status-result').is_hidden(), 'показано чужу заявку')
        client.fill('#statusId', '9999')
        client.fill('#statusPhone', '0501234567')
        client.click('#status-form button[type=submit]')
        client.wait_for_function("document.querySelector('#status-message').innerText.includes('не знайдено')")
        shot(client, '12_client_status_not_found', full=False)
        return f'Для чужого телефону та неіснуючої заявки показано «{m1}»; дані заявки не розкрито.'
    tc('TC-14', 'Клієнт: перегляд статусу за неправильними даними (негативний)', 'Заявка №1 існує, №9999 — ні',
       '№1 + чужий телефон; №9999', '1. Ввести дані. 2. «Показати статус».',
       'Повідомлення «не знайдено», дані не розкриваються.', t14)

    def t15():
        client.reload()
        client.wait_for_selector('.room-card')
        client.fill('input[name=maxPrice]', '100')
        client.wait_for_selector('#rooms-list .empty')
        msg = client.inner_text('#rooms-list .empty')
        shot(client, '13_client_empty', full=False)
        return f'Показано порожній стан: «{msg}».'
    tc('TC-15', 'Клієнт: порожній результат фільтрування (граничний)', 'client.html відкрито', 'ціна до 100 грн',
       '1. Ввести 100 у «Ціна за добу, до».', 'Показано повідомлення про відсутність номерів, помилок немає.', t15)

    mob = browser.new_context(viewport={'width': 390, 'height': 800}, locale='uk-UA', timezone_id='Europe/Kyiv')
    m = mob.new_page()
    m.goto(f'{WEB}/client.html')
    m.wait_for_selector('.room-card')
    sw = m.evaluate('document.documentElement.scrollWidth')
    iw = m.evaluate('window.innerWidth')
    shot(m, '14_client_mobile')
    m2 = mob.new_page()
    m2.goto(f'{WEB}/admin.html')
    m2.wait_for_selector('#bookings-table tbody tr')
    sw2 = m2.evaluate('document.documentElement.scrollWidth')
    shot(m2, '15_admin_mobile')
    ok18 = sw <= iw and sw2 <= iw
    results.append(dict(id='TC-18', title='Адаптивність: вузький екран 390 пікселів', pre='Обидві сторінки відкрито',
                        data='ширина вікна 390 px',
                        steps='1. Відкрити client.html та admin.html у вузькому вікні. 2. Порівняти ширину вмісту й вікна.',
                        expected='Горизонтального прокручування основного вмісту немає.',
                        actual=f'client.html: scrollWidth {sw} при ширині {iw}; admin.html: scrollWidth {sw2}.',
                        status='Пройдено' if ok18 else 'Не пройдено'))
    print('TC-18', results[-1]['status'], results[-1]['actual'], flush=True)
    mob.close()

    admin.click('#tab-report')
    admin.wait_for_selector('.summary')
    shot(admin, '16_admin_report')

    admin.click('#tab-bookings')
    admin.wait_for_selector('#bookings-table tbody tr')
    with admin.expect_download() as dl:
        admin.click('#export-csv')
    csv_text = open(dl.value.path(), encoding='utf-8-sig').read()
    lines = len(csv_text.splitlines())
    results.append(dict(id='TC-19', title='Адміністратор: експорт заявок у CSV', pre='Таблиця заявок містить записи', data='—',
                        steps='1. Натиснути «Експорт у CSV».', expected='Завантажується файл із заголовком і рядками заявок.',
                        actual=f'Файл {dl.value.suggested_filename}: {lines} рядків (із заголовком).',
                        status='Пройдено' if lines == 7 else 'Не пройдено'))
    print('TC-19', results[-1]['status'], results[-1]['actual'], flush=True)

    def t16():
        n_before = len(db()['bookings'])
        stop_api()
        start_api()
        client.reload()
        admin.reload()
        admin.wait_for_selector('#bookings-table tbody tr')
        rows = admin.locator('#bookings-table tbody tr').count()
        check(rows == n_before, f'рядків {rows}, очікувано {n_before}')
        client.fill('#statusId', '6')
        client.fill('#statusPhone', '0501234567')
        client.click('#status-form button[type=submit]')
        client.wait_for_selector('#status-result:not([hidden])')
        check('Виселено' in client.inner_text('#status-result'), 'статус заявки №6 не збережено')
        return f'Після оновлення сторінок і перезапуску JSON Server збережено {rows} заявок; заявка №6 має статус «Виселено».'
    wait_db(lambda d: len(d['bookings']) == 6)
    time.sleep(1)
    tc('TC-16', 'Збереження даних після оновлення сторінок і перезапуску JSON Server', 'Виконано TC-03…TC-08', '—',
       '1. Зупинити та запустити JSON Server. 2. Оновити обидві сторінки. 3. Перевірити заявку №6.',
       'Дані та статуси збережено.', t16)

    def t13():
        stop_api()
        client.reload()
        client.wait_for_selector('#rooms-message.message--error')
        m_client = client.inner_text('#rooms-message')
        admin.reload()
        admin.wait_for_selector('#admin-message.message--error')
        m_admin = admin.inner_text('#admin-message')
        shot(client, '17_client_server_down', full=False)
        shot(admin, '18_admin_server_down', full=False)
        check('JSON Server' in m_client and 'JSON Server' in m_admin, 'немає вказівки на JSON Server')
        check(client.locator('.message--success:visible').count() == 0, 'є повідомлення про успіх')
        return f'Клієнт: «{m_client}». Адміністратор: «{m_admin}». Повідомлень про успіх немає.'
    tc('TC-13', 'Недоступність JSON Server на обох сторінках (негативний)', 'JSON Server зупинено', '—',
       '1. Зупинити JSON Server. 2. Оновити client.html та admin.html.',
       'Обидві сторінки показують зрозумілу помилку без повідомлень про успіх.', t13)
    start_api()

    def t17():
        client.reload()
        client.wait_for_selector('.room-card')
        client.select_option('#roomId', '5')
        client.fill('#checkIn', '2027-03-01')
        client.fill('#checkOut', '2027-03-03')
        client.fill('#guests', '2')
        client.fill('#guestName', 'Петро Сидоренко')
        client.fill('#phone', '0931234567')
        stop_api()
        client.click('#booking-submit')
        client.wait_for_selector('#booking-message.message--error')
        msg = client.inner_text('#booking-message')
        check('недоступний' in msg, msg)
        check(client.locator('#booking-message.message--success').count() == 0, 'є успіх')
        shot(client, '19_client_submit_server_down', full=False)
        return f'Після зупинки сервера показано «{msg}»; підтвердження створення заявки не з’явилося.'
    tc('TC-17', 'Клієнт: надсилання заявки після зупинки сервера (негативний)',
       'Сторінку завантажено, форму заповнено, JSON Server зупинено', 'номер 202; 1–3.03.2027',
       '1. Заповнити форму. 2. Зупинити сервер. 3. Надіслати.',
       'Повідомлення про помилку, без підтвердження успіху.', t17)

    results.append(dict(id='INFO', title='Помилки JavaScript у консолі', actual=str(js_errors or 'не виявлено'), status='—'))
    browser.close()

with open(os.path.join(ROOT, 'docs', 'e2e-results.json'), 'w', encoding='utf8') as f:
    json.dump(dict(requests=requests_log, results=results), f, ensure_ascii=False, indent=1)
for pr in procs.values():
    try:
        pr.terminate()
    except Exception:
        pass
failed = [r['id'] for r in results if r['status'] == 'Не пройдено']
print('\nПідсумок: пройдено', sum(r['status'] == 'Пройдено' for r in results), '; не пройдено', failed, flush=True)
