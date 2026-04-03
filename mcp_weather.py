import requests
import os
from datetime import datetime

class MCPWeatherClient:
    """MCP Client for REAL weather data using OpenWeatherMap API"""
    
    def __init__(self, api_key=None):
        # Use OpenWeatherMap API key from environment or hardcoded
        self.api_key = api_key or os.getenv('OPENWEATHER_API_KEY') or "e02de3375f4d6859f211978f6d044440"
        
    def _get_coordinates(self, location):
        """Convert city name to lat/lon using OpenWeatherMap Geocoding API"""
        try:
            geo_url = "http://api.openweathermap.org/geo/1.0/direct"
            params = {'q': location, 'limit': 1, 'appid': self.api_key}
            response = requests.get(geo_url, params=params, timeout=10)
            
            if response.status_code == 200 and response.json():
                data = response.json()[0]
                return data['lat'], data['lon'], data['name'], data['country']
            return None, None, None, None
        except Exception as e:
            print(f"Geocoding error: {e}")
            return None, None, None, None
    
    def get_current_weather(self, location="Chennai"):
        """Get current weather for a location using OpenWeatherMap API"""
        try:
            # First, get coordinates from city name
            lat, lon, city_name, country = self._get_coordinates(location)
            if not lat:
                return {'success': False, 'error': f"Location '{location}' not found"}
            
            # Current weather API (simpler than One Call, no subscription needed)
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {
                'lat': lat,
                'lon': lon,
                'units': 'metric',  # Celsius
                'appid': self.api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                main = data['main']
                wind = data['wind']
                weather = data['weather'][0]
                sys = data.get('sys', {})
                
                # Calculate feels like in Fahrenheit
                feels_like_c = main['feels_like']
                feels_like_f = round(feels_like_c * 9/5 + 32, 1)
                
                return {
                    'success': True,
                    'location': city_name,
                    'country': country,
                    'temperature_c': round(main['temp'], 1),
                    'temperature_f': round(main['temp'] * 9/5 + 32, 1),
                    'feels_like_c': round(feels_like_c, 1),
                    'feels_like_f': feels_like_f,
                    'condition': weather['description'].capitalize(),
                    'humidity': main['humidity'],
                    'wind_speed_kph': round(wind['speed'] * 3.6, 1),  # m/s to km/h
                    'wind_direction': self._degrees_to_direction(wind.get('deg', 0)),
                    'pressure_mb': main['pressure'],
                    'visibility_km': round(data.get('visibility', 10000) / 1000, 1),
                    'uv_index': 0,  # UV not available in free current weather API
                    'cloud_cover': data.get('clouds', {}).get('all', 0),
                    'local_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'emoji': self._get_weather_emoji(weather['description'])
                }
            else:
                error_msg = response.json().get('message', 'Unknown error')
                return {'success': False, 'error': f"API error {response.status_code}: {error_msg}"}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _degrees_to_direction(self, degrees):
        """Convert wind degrees to cardinal direction"""
        if not degrees:
            return 'N'
        directions = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 
                      'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']
        idx = round(degrees / 22.5) % 16
        return directions[idx]
    
    def _get_weather_emoji(self, condition):
        """Return emoji for weather condition"""
        cond = condition.lower()
        if 'clear' in cond or 'sun' in cond:
            return '☀️'
        if 'few clouds' in cond or 'partly cloudy' in cond:
            return '⛅'
        if 'cloud' in cond or 'overcast' in cond:
            return '☁️'
        if 'rain' in cond or 'drizzle' in cond:
            return '🌧️'
        if 'snow' in cond:
            return '❄️'
        if 'thunder' in cond:
            return '⛈️'
        if 'mist' in cond or 'fog' in cond:
            return '🌫️'
        return '🌤️'