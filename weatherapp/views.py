from django.shortcuts import render, redirect
from weatherapp import config
import requests
import math
from datetime import datetime
from django.db import connection  # Only needed if using DB

# Home page view
def index(request):
    return render(request, "home.html")

# History page view
def history(request):
    return render(request, "history.html")

# Weather result view
def result(request):
    if request.method == "POST":
        api_key = config.weather_api_key
        city_name = request.POST.get("city", "").strip().lower()

        if not city_name:
            return render(request, "results.html", {"city_name": "Please enter a city name."})

        url = f"http://api.openweathermap.org/data/2.5/forecast?q={city_name}&appid={api_key}"

        try:
            response = requests.get(url)
            if response.status_code != 200:
                raise ValueError("API call failed")

            w_dataset = response.json()

            if str(w_dataset.get("cod")) != "200":
                raise ValueError(f"Invalid city or data not found: {w_dataset.get('message')}")

            city_info = w_dataset["city"]
            city_country = city_info["country"]
            city_display = f"{city_name.title()}, {city_country}"

            main_data = w_dataset["list"]
            if not main_data:
                raise ValueError("Forecast data is missing")

            # Current weather
            date = main_data[0]["dt_txt"]
            temp = round(main_data[0]["main"]["temp"] - 273.15)
            pressure = main_data[0]["main"]["pressure"]
            humidity = main_data[0]["main"]["humidity"]
            sea_level = main_data[0]["main"].get("sea_level", "N/A")
            wind = main_data[0]["wind"]["speed"]
            degree = main_data[0]["wind"]["deg"]
            status = main_data[0]["weather"][0]["description"]

            if len(main_data) > 1:
                weather = main_data[1]["weather"][0]["main"]
                description = main_data[1]["weather"][0]["description"]
            else:
                weather = status
                description = status

            # 5-day Forecast (every 3 hours)
            forecast = []
            for entry in main_data[:11]:  # Adjust for fewer/more forecasts
                formatted_date = datetime.strptime(entry["dt_txt"], "%Y-%m-%d %H:%M:%S").strftime("%a, %d %b %I %p")
                forecast.append({
                    "date": formatted_date,
                    "temp_min": math.floor(entry["main"]["temp_min"] - 273.15),
                    "temp_max": math.ceil(entry["main"]["temp_max"] - 273.15),
                    "icon": entry["weather"][0]["icon"]
                })

            context = {
                "city_name": city_info["name"],
                "city_country": city_country,
                "wind": wind,
                "degree": degree,
                "status": status,
                "cloud": main_data[0]['clouds']['all'],
                "date": date,
                "temp": temp,
                "pressure": pressure,
                "humidity": humidity,
                "sea_level": sea_level,
                "weather": weather,
                "description": description,
                "icon": main_data[0]["weather"][0]["icon"],
                "forecast": forecast
            }

            # Optional: Save to history table
            # db = connection.cursor()
            # sql = "INSERT INTO history(hdate, city, temp) VALUES (%s, %s, %s)"
            # db.execute(sql, [date, city_display, temp])

        except Exception as e:
            print("Error:", str(e))
            context = {
                "city_name": "Not Found or Error occurred.",
                "forecast": []
            }

        return render(request, "results.html", context)

    else:
        return redirect('home')
