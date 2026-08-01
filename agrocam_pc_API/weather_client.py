"""
weather_client.py — Client OpenWeatherMap v5.0
"""
import requests
from datetime import datetime, timedelta
from collections import Counter
from typing import Dict, List, Optional, Tuple
from config import Config


def _get_weather_lang() -> str:
    """Langue pour l'API météo — fr ou en selon I18n."""
    try:
        from i18n import I18n
        return I18n.get_language()
    except Exception:
        return "fr"



# ══════════════════════════════════════════════════════════════════════════════
#  Géolocalisation par IP — aucune clé requise
# ══════════════════════════════════════════════════════════════════════════════

class GeoLocator:
    """
    Détecte la position géographique de l'utilisateur à partir de son IP publique.
    Utilise trois services gratuits en cascade pour maximiser la fiabilité,
    notamment sur les réseaux africains où certains services sont parfois lents.
    """

    _cache: Optional[Dict] = None

    @classmethod
    def get_location(cls, timeout: float = 4.0) -> Dict:
        """
        Retourne la localisation détectée :
        {
          "success":   bool,
          "city":      str,
          "region":    str,
          "country":   str,
          "lat":       float,
          "lon":       float,
          "source":    str,
          "error":     str,  # présent si success=False
        }
        """
        if cls._cache is not None:
            return cls._cache

        result = (
            cls._try_ip_api(timeout)
            or cls._try_ipinfo(timeout)
            or cls._try_ipwho(timeout)
        )

        if result:
            cls._cache = result
            return result

        return {
            "success": False,
            "error": (
                "Impossible de détecter votre position automatiquement.\n"
                "Veuillez saisir votre ville manuellement."
            ),
        }

    @classmethod
    def clear_cache(cls) -> None:
        """Vide le cache pour forcer une nouvelle détection."""
        cls._cache = None

    @classmethod
    def _try_ip_api(cls, timeout: float) -> Optional[Dict]:
        """ip-api.com — précis, gratuit, très bon en Afrique sub-saharienne."""
        try:
            r = requests.get(
                "http://ip-api.com/json/?fields=status,city,regionName,country,lat,lon",
                timeout=timeout,
            )
            d = r.json()
            if d.get("status") == "success":
                return {
                    "success": True,
                    "city":    d.get("city", ""),
                    "region":  d.get("regionName", ""),
                    "country": d.get("country", ""),
                    "lat":     float(d["lat"]),
                    "lon":     float(d["lon"]),
                    "source":  "ip-api.com",
                }
        except Exception:
            pass
        return None

    @classmethod
    def _try_ipinfo(cls, timeout: float) -> Optional[Dict]:
        """ipinfo.io — premier fallback."""
        try:
            r = requests.get("https://ipinfo.io/json", timeout=timeout)
            d = r.json()
            loc = d.get("loc", "")
            if loc and "," in loc:
                lat, lon = map(float, loc.split(","))
                return {
                    "success": True,
                    "city":    d.get("city", ""),
                    "region":  d.get("region", ""),
                    "country": d.get("country", ""),
                    "lat":     lat,
                    "lon":     lon,
                    "source":  "ipinfo.io",
                }
        except Exception:
            pass
        return None

    @classmethod
    def _try_ipwho(cls, timeout: float) -> Optional[Dict]:
        """ipwho.is — second fallback."""
        try:
            r = requests.get("https://ipwho.is/", timeout=timeout)
            d = r.json()
            if d.get("success"):
                return {
                    "success": True,
                    "city":    d.get("city", ""),
                    "region":  d.get("region", ""),
                    "country": d.get("country", ""),
                    "lat":     float(d["latitude"]),
                    "lon":     float(d["longitude"]),
                    "source":  "ipwho.is",
                }
        except Exception:
            pass
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  Client météo principal
# ══════════════════════════════════════════════════════════════════════════════

class WeatherClient:
    BASE    = "https://api.openweathermap.org/data/2.5"
    BASE_30 = "https://api.openweathermap.org/data/3.0"
    _cache: Dict = {}

    def __init__(self):
        self._key = Config.OPENWEATHER_API_KEY

    def is_available(self) -> bool:
        return bool(self._key)

    # ── Résolution automatique de la localisation ─────────────────────────────

    def _resolve_location(
        self,
        city: Optional[str],
        lat: Optional[float],
        lon: Optional[float],
    ) -> Tuple[Optional[str], Optional[float], Optional[float], Optional[str]]:
        """
        Résout la localisation selon cette priorité :
          1. city fournie    → utiliser directement
          2. lat/lon fournis → utiliser directement
          3. Aucun des deux  → géolocalisation automatique par IP

        Retourne (city, lat, lon, auto_city_name).
        auto_city_name est non-None uniquement si la position a été détectée
        automatiquement (utile pour afficher "Position détectée : Ngaoundéré").
        """
        if city and city.strip():
            return city.strip(), None, None, None

        if lat is not None and lon is not None:
            return None, lat, lon, None

        # Géolocalisation automatique par IP
        geo = GeoLocator.get_location()
        if geo.get("success"):
            detected = geo["city"] or f"{geo['lat']:.2f},{geo['lon']:.2f}"
            return None, geo["lat"], geo["lon"], detected

        return None, None, None, None

    # ── Météo actuelle ────────────────────────────────────────────────────────

    def get_current(
        self,
        city: str = None,
        lat: float = None,
        lon: float = None,
    ) -> Dict:
        """
        Retourne la météo actuelle.
        Si ni city ni lat/lon ne sont fournis, détecte automatiquement
        la position de l'utilisateur via son IP publique.
        """
        if not self._key:
            return {"success": False, "error": "Clé OPENWEATHER_API_KEY absente dans .env"}

        city, lat, lon, auto_name = self._resolve_location(city, lat, lon)

        if city is None and lat is None:
            return {
                "success": False,
                "error": (
                    "Position non détectée automatiquement.\n"
                    "Veuillez saisir votre ville dans le champ Localisation."
                ),
            }

        ck = f"cur_{city.lower()}" if city else f"cur_{lat:.4f}_{lon:.4f}"
        cached = self._cache.get(ck)
        if cached and datetime.now() - cached["ts"] < timedelta(minutes=30):
            return cached["data"]

        params = {"appid": self._key, "units": "metric", "lang": _get_weather_lang()}
        if city:
            params["q"] = city
        else:
            params["lat"] = lat
            params["lon"] = lon

        try:
            r = requests.get(f"{self.BASE}/weather", params=params, timeout=15)
            r.raise_for_status()
            d = r.json()

            display_city = d["name"] or auto_name or city or ""

            result = {
                "success":        True,
                "city":           display_city,
                "country":        d["sys"]["country"],
                "temperature":    round(d["main"]["temp"], 1),
                "temp_min":       round(d["main"]["temp_min"], 1),
                "temp_max":       round(d["main"]["temp_max"], 1),
                "feels_like":     round(d["main"]["feels_like"], 1),
                "humidity":       d["main"]["humidity"],
                "pressure":       d["main"]["pressure"],
                "description":    d["weather"][0]["description"].capitalize(),
                "icon":           d["weather"][0]["icon"],
                "wind_speed":     round(d["wind"]["speed"] * 3.6, 1),
                "wind_dir":       d["wind"].get("deg", 0),
                "clouds":         d["clouds"]["all"],
                "visibility":     round(d.get("visibility", 10000) / 1000, 1),
                "sunrise":        datetime.fromtimestamp(d["sys"]["sunrise"]).strftime("%H:%M"),
                "sunset":         datetime.fromtimestamp(d["sys"]["sunset"]).strftime("%H:%M"),
                "rain_1h":        d.get("rain", {}).get("1h", 0.0),
                "auto_detected":  auto_name is not None,
                "agro_alerts":    self._compute_agro_alerts(d),
            }
            self._cache[ck] = {"data": result, "ts": datetime.now()}
            return result

        except requests.HTTPError as e:
            code = e.response.status_code if e.response else 0
            msgs = {401: "Clé API invalide", 404: f"Ville '{city}' introuvable"}
            return {"success": False, "error": msgs.get(code, f"HTTP {code}")}
        except requests.ConnectionError:
            return {"success": False, "error": "Pas de connexion Internet"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ── Prévisions 5-30 jours ────────────────────────────────────────────────

    def get_forecast(
        self,
        city: str = None,
        lat: float = None,
        lon: float = None,
        days: int = 14,
    ) -> List[Dict]:
        """
        Récupère les prévisions sur `days` jours (14 par défaut, max 30).
        Si aucune localisation n'est fournie, géolocalise automatiquement.
        """
        if not self._key:
            return []

        city, lat, lon, auto_name = self._resolve_location(city, lat, lon)

        if city is None and lat is None:
            return []

        cache_loc = f"{lat:.4f}_{lon:.4f}" if lat is not None else (city or "").lower()
        ck = f"fc_{days}_{cache_loc}"
        cached = self._cache.get(ck)
        if cached and datetime.now() - cached["ts"] < timedelta(minutes=30):
            return cached["data"]

        params_base = {"appid": self._key, "units": "metric", "lang": _get_weather_lang()}
        if city:
            params_base["q"] = city
        else:
            params_base["lat"] = lat
            params_base["lon"] = lon

        result = self._get_forecast_free(params_base, days)

        if result and len(result) < days and days > 7:
            result = self._extend_forecast(result, days)

        if result:
            self._cache[ck] = {"data": result, "ts": datetime.now()}

        return result or []

    def _get_forecast_free(self, params: Dict, days: int) -> List[Dict]:
        """API gratuite 5j (intervalles de 3h)."""
        try:
            p = dict(params)
            p["cnt"] = 40
            r = requests.get(f"{self.BASE}/forecast", params=p, timeout=10)
            r.raise_for_status()
            data = r.json()

            daily: Dict[str, Dict] = {}
            for item in data["list"]:
                date = datetime.fromtimestamp(item["dt"]).strftime("%Y-%m-%d")
                if date not in daily:
                    daily[date] = {
                        "temps": [], "t_min": 999, "t_max": -999,
                        "hum": [], "rain": 0.0, "icons": [], "descs": [],
                        "wind": [], "clouds": [],
                    }
                d = daily[date]
                d["temps"].append(item["main"]["temp"])
                d["t_min"] = min(d["t_min"], item["main"]["temp_min"])
                d["t_max"] = max(d["t_max"], item["main"]["temp_max"])
                d["hum"].append(item["main"]["humidity"])
                d["rain"] += item.get("rain", {}).get("3h", 0.0)
                d["icons"].append(item["weather"][0]["icon"])
                d["descs"].append(item["weather"][0]["description"])
                d["wind"].append(item["wind"]["speed"] * 3.6)
                d["clouds"].append(item["clouds"]["all"])

            result = []
            for date, d in sorted(daily.items())[:days]:
                temps = d["temps"]
                hums  = d["hum"]
                result.append({
                    "date":         date,
                    "temp_min":     round(d["t_min"], 1),
                    "temp_max":     round(d["t_max"], 1),
                    "temp_avg":     round(sum(temps) / len(temps), 1),
                    "humidity_avg": round(sum(hums) / len(hums)),
                    "rain_total":   round(d["rain"], 1),
                    "description":  Counter(d["descs"]).most_common(1)[0][0].capitalize(),
                    "icon":         Counter(d["icons"]).most_common(1)[0][0],
                    "wind_avg_kmh": round(sum(d["wind"]) / len(d["wind"]), 1),
                    "clouds_avg":   round(sum(d["clouds"]) / len(d["clouds"])),
                    "agro_stress":  self._daily_agro_stress(d),
                })
            return result
        except Exception:
            return []

    def _extend_forecast(self, base: List[Dict], target_days: int) -> List[Dict]:
        """Étend les prévisions au-delà de 5j par interpolation climatique simple."""
        if not base:
            return base

        extended  = list(base)
        last      = base[-1]
        last_date = datetime.strptime(last["date"], "%Y-%m-%d")
        n         = len(base)
        avg_temp  = sum(d["temp_avg"]    for d in base) / n
        avg_hum   = sum(d["humidity_avg"] for d in base) / n
        avg_rain  = sum(d["rain_total"]  for d in base) / n

        if n >= 2:
            dt = (base[-1]["temp_avg"]   - base[0]["temp_avg"])   / max(n - 1, 1)
            dr = (base[-1]["rain_total"] - base[0]["rain_total"]) / max(n - 1, 1)
        else:
            dt = dr = 0.0

        for i in range(1, target_days - len(base) + 1):
            new_date  = (last_date + timedelta(days=i)).strftime("%Y-%m-%d")
            proj_temp = round(min(45, max(15, avg_temp + dt * i)), 1)
            proj_hum  = int(round(min(100, max(20, avg_hum))))
            proj_rain = round(max(0, avg_rain + dr * i), 1)

            extended.append({
                "date":         new_date,
                "temp_min":     round(proj_temp - 4, 1),
                "temp_max":     round(proj_temp + 4, 1),
                "temp_avg":     proj_temp,
                "humidity_avg": proj_hum,
                "rain_total":   proj_rain,
                "description":  "Prévision estimée",
                "icon":         "03d",
                "wind_avg_kmh": last.get("wind_avg_kmh", 10),
                "clouds_avg":   last.get("clouds_avg", 50),
                "agro_stress":  "FAIBLE",
                "extrapolated": True,
            })
        return extended

    # ── Indicateurs agro-météo ────────────────────────────────────────────────

    @staticmethod
    def _compute_agro_alerts(d: Dict) -> List[str]:
        alerts = []
        temp = d["main"]["temp"]
        hum  = d["main"]["humidity"]
        wind = d["wind"]["speed"] * 3.6

        if temp > 38:
            alerts.append(f"🌡️ Chaleur excessive ({temp:.0f}°C) — risque stress thermique")
        elif temp > 34:
            alerts.append(f"🌡️ Forte chaleur ({temp:.0f}°C) — irriguer tôt le matin")
        if temp < 12:
            alerts.append(f"❄️ Risque froid ({temp:.0f}°C) — cultures tropicales en danger")
        if hum > 90:
            alerts.append(f"💦 Humidité très élevée ({hum}%) — risque accru maladies fongiques")
        elif hum > 80:
            alerts.append(f"💧 Humidité élevée ({hum}%) — surveiller champignons")
        if hum < 30:
            alerts.append(f"🏜️ Humidité très basse ({hum}%) — stress hydrique probable")
        if wind > 40:
            alerts.append(f"💨 Vent fort ({wind:.0f} km/h) — risque versement cultures")
        return alerts

    @staticmethod
    def _daily_agro_stress(d: Dict) -> str:
        avg_temp = sum(d["temps"]) / len(d["temps"]) if d["temps"] else 26
        avg_hum  = sum(d["hum"])   / len(d["hum"])   if d["hum"]   else 70
        rain     = d["rain"]

        score = 0
        if avg_temp > 36 or avg_temp < 12: score += 2
        elif avg_temp > 32:                score += 1
        if avg_hum > 88:                   score += 1
        if avg_hum < 30:                   score += 2
        if rain > 30:                      score += 1
        if rain == 0.0:                    score += 1

        if score >= 3:   return "ÉLEVÉ"
        elif score >= 1: return "MODÉRÉ"
        return "FAIBLE"

    # ── Résumé agro complet ───────────────────────────────────────────────────

    def get_agro_summary(
        self,
        city: str = None,
        lat: float = None,
        lon: float = None,
        days: int = 14,
    ) -> Dict:
        """
        Résumé agro-météo complet sur N jours.
        Géolocalise automatiquement si aucune localisation n'est fournie.
        Retourne un dict prêt à passer à YieldPredictor.predict().
        """
        cur  = self.get_current(city=city, lat=lat, lon=lon)
        fore = self.get_forecast(city=city, lat=lat, lon=lon, days=days)

        summary = {
            "current":       cur if cur.get("success") else {},
            "forecast":      fore,
            "summary":       {},
            "auto_detected": cur.get("auto_detected", False),
            "detected_city": cur.get("city", ""),
        }

        if fore:
            temps  = [d["temp_avg"]     for d in fore]
            hums   = [d["humidity_avg"] for d in fore]
            rains  = [d["rain_total"]   for d in fore]
            stress = [d.get("agro_stress", "FAIBLE") for d in fore]

            summary["summary"] = {
                "temp_avg_period":     round(sum(temps) / len(temps), 1),
                "humidity_avg_period": round(sum(hums) / len(hums)),
                "total_rain_mm":       round(sum(rains), 1),
                "rainy_days":          sum(1 for r in rains if r > 1.0),
                "dry_days":            sum(1 for r in rains if r < 0.5),
                "high_stress_days":    sum(1 for s in stress if s == "ÉLEVÉ"),
                "forecast_days":       len(fore),
                "has_extrapolated":    any(d.get("extrapolated") for d in fore),
            }

        return summary

    # ── Utilitaire UI ─────────────────────────────────────────────────────────

    @staticmethod
    def detect_user_location() -> Dict:
        """
        Expose la détection de position pour l'interface utilisateur.
        Peut être appelé indépendamment de la clé OpenWeatherMap.
        Utile pour pré-remplir le champ ville au démarrage de l'app.
        """
        return GeoLocator.get_location()