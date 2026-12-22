"""Проект №2, вариант 7: Информация об IP-адресе.

Flask-приложение показывает сведения об IP-адресе: страну, город,
провайдера (ISP) и часовой пояс. Данные запрашиваются у публичного
API ip-api.com — регистрационный ключ не требуется.
"""

from flask import Flask, jsonify, render_template, request
import ipaddress
import requests
import time

app = Flask(__name__)

API_URL = "http://ip-api.com/json/"
CACHE_TTL = 15 * 60  # время жизни записи кэша, секунд (15 минут)
cache = {}  # словарь в памяти: ключ -> (время записи, данные)


def is_valid_ip(value):
    """Проверяет, что строка является корректным IPv4- или IPv6-адресом."""
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def fetch_ip_info(ip):
    """Запрашивает данные у внешнего API и отбирает нужные поля.

    При пустой строке запрашивается информация о собственном внешнем
    адресе сервера: путь запроса записывается без ip в конце.
    """
    url = API_URL + ip if ip else API_URL
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    raw = resp.json()
    if raw.get("status") != "success":
        # ip-api помечает зарезервированные и неизвестные адреса как fail
        raise ValueError(raw.get("message", "сервис не вернул данные"))
    return {
        "ip": raw.get("query", ip),
        "country": raw.get("country", "-"),
        "city": raw.get("city", "-"),
        "isp": raw.get("isp", "-"),
        "timezone": raw.get("timezone", "-"),
    }


def get_ip_info(ip):
    """Возвращает данные из кэша, а при промахе — с внешнего API.

    Ключ кэша — параметр ip как есть: пустая строка означает
    собственный адрес сервера, иначе — указанный IP-адрес.
    """
    now = time.time()
    if ip in cache and now - cache[ip][0] < CACHE_TTL:
        return cache[ip][1], True  # свежая запись — из кэша, API не вызывается
    data = fetch_ip_info(ip)
    cache[ip] = (now, data)
    return data, False


@app.route("/")
def index():
    """Главная страница с формой."""
    return render_template("index.html")


@app.route("/ipinfo")
def ipinfo():
    """Маршрут варианта: GET /ipinfo?ip=8.8.8.8."""
    ip = request.args.get("ip", "").strip()
    if ip and not is_valid_ip(ip):
        return jsonify({"error": "некорректный IP-адрес: " + ip}), 400
    try:
        data, cached = get_ip_info(ip)
    except requests.RequestException:
        return jsonify({"error": "сервис ip-api.com недоступен, попробуйте позже"}), 502
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    resp = jsonify(data)
    resp.headers["X-Cache"] = "HIT" if cached else "MISS"
    return resp


if __name__ == "__main__":
    app.run(debug=True)
