import os
import requests
from dotenv import load_dotenv
import time
from requests.exceptions import RequestException
import json
from datetime import datetime, timedelta

load_dotenv()

API_KEY = os.getenv("API_KEY")

GEOCODING_URL = "http://api.openweathermap.org/geo/1.0/direct"
WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
CACHE_FILE = "weather_cache.json"


def make_request(url, params):
    delay = 1

    for _ in range(3):
        try:
            response = requests.get(url, params=params, timeout=5)

            if response.status_code == 429:
                print(f"Слишком много запросов. Повтор через {delay} сек...")
                time.sleep(delay)
                delay *= 2
                continue

            return response

        except RequestException:
            print(f"Ошибка сети. Повтор через {delay} сек...")
            time.sleep(delay)
            delay *= 2

    return None


def get_coordinates(city: str) -> tuple[float, float] | None:
    params = {
        "q": city,
        "limit": 1,
        "appid": API_KEY,
        "lang": "ru"
    }

    response = make_request(GEOCODING_URL, params)

    if response is None:
        print("Не удалось подключиться к серверу.")
        return None

    if response.status_code == 401:
        print("Ошибка: неверный API-ключ.")
        return None

    if response.status_code != 200:
        print("Ошибка получения координат.")
        return None

    data = response.json()

    if not data:
        print("Город не найден.")
        return None

    return data[0]["lat"], data[0]["lon"]


def get_weather_by_coordinates(lat: float, lon: float) -> dict | None:
    params = {
        "lat": lat,
        "lon": lon,
        "appid": API_KEY,
        "units": "metric",
        "lang": "ru"
    }

    response = make_request(WEATHER_URL, params)
    if response is None:
        print("Не удалось подключиться к серверу.")
        return None

    if response.status_code == 401:
        print("Ошибка: неверный API-ключ.")
        return None

    if response.status_code != 200:
        print("Ошибка получения погоды.")
        return None

    return response.json()


def save_cache(city, lat, lon, weather):
    data = {
        "city": city,
        "lat": lat,
        "lon": lon,
        "fetched_at": datetime.now().isoformat(),
        "weather": weather
    }

    with open(CACHE_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def load_cache():
    if not os.path.exists(CACHE_FILE):
        return None

    with open(CACHE_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    fetched = datetime.fromisoformat(data["fetched_at"])

    if datetime.now() - fetched > timedelta(hours=3):
        return None

    return data

def main():
    while True:
        print("\nВыберите режим:")
        print("1 — По городу")
        print("2 — По координатам")
        print("0 — Выход")

        choice = input("Ваш выбор: ")

        if choice == "0":
            print("До свидания!")
            break

        elif choice == "1":
            city = input("Введите город: ")

            coordinates = get_coordinates(city)

            if coordinates is None:
                continue

            lat, lon = coordinates

        elif choice == "2":
            try:
                lat = float(input("Введите широту: "))
                lon = float(input("Введите долготу: "))
            except ValueError:
                print("Координаты должны быть числами.")
                continue

            city = "указанных координат"

        else:
            print("Неверный выбор.")
            continue

        weather = get_weather_by_coordinates(lat, lon)

        if weather is None:
            cache = load_cache()

            if cache:
                answer = input("Использовать кэш? (д/н): ").lower()

                if answer == "д":
                    weather = cache["weather"]
                    city = cache["city"]
                else:
                    continue
            else:
                continue

        temperature = weather["main"]["temp"]
        description = weather["weather"][0]["description"]

        save_cache(city, lat, lon, weather)

        print(f"Погода в {city}: {temperature}°C, {description}")


if __name__ == "__main__":
    main()