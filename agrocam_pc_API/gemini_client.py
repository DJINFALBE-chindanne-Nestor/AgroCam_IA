"""
gemini_client.py — Client IA multi-modèles AgroCam IA v4.1
"""
import json
import re
import base64
import threading
from typing import Dict, Optional, Tuple
from config import Config

#  Utilitaires JSON
# ══════════════════════════════════════════════════════════════════════════════

def _parse_json(text: str) -> Dict:
    """Parse robuste du JSON — gère markdown, troncature, champs partiels."""
    if not text:
        return {"success": False, "error": "Réponse vide du modèle IA"}

    text = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()

    try:
        s = text.find("{"); e = text.rfind("}") + 1
        if s >= 0 and e > s:
            return json.loads(text[s:e])
    except json.JSONDecodeError:
        pass

    try:
        s = text.find("{")
        if s >= 0:
            frag = text[s:]
            frag += "}" * max(0, frag.count("{") - frag.count("}"))
            return json.loads(frag)
    except json.JSONDecodeError:
        pass

    result: Dict = {"success": True, "raw_fallback": text[:500]}
    for key in ("crop_type", "primary_disease", "soil_type", "severity",
                "confidence", "organic_matter", "ph_estimate", "ph_value"):
        m = re.search(rf'"{key}"\s*:\s*"([^"]+)"', text)
        if m:
            result[key] = m.group(1)
    if len(result) > 2:
        return result

    return {
        "success": False,
        "error":   "Réponse JSON invalide — format non respecté par le modèle",
        "raw":     text[:500],
    }


def _get_lang_static() -> str:
    """Langue courante — utilisable hors méthode de classe."""
    try:
        from i18n import I18n
        return I18n.get_language()
    except Exception:
        return "fr"


def _is_network_error(err: str) -> bool:
    """
    Retourne True si l'erreur est une erreur RÉSEAU pure
    Dans ce cas, inutile d'essayer les modèles suivants : le réseau est coupé.
    """
    NET_SIGNATURES = (
        "errno 11001",
        "winerror 10060",   # connexion timeout — hôte injoignable
        "winerror 10061",   # connexion refusée
        "winerror 10065",   # hôte inaccessible
        "connection timed out",
        "timed out",
        "getaddrinfo failed",
        "name or service not known",
        "network is unreachable",
        "no route to host",
        "connection refused",
        "socket.timeout",
        "connecttimeout",
    )
    err_low = err.lower()
    return any(sig in err_low for sig in NET_SIGNATURES)


def _merge_cross_results(r1: Dict, r2: Dict) -> Dict:
    """
    Fusionne Gemini + OpenAI par règles agronomiques.
    """
    if not r1.get("success") and not r2.get("success"):
        return {"success": False, "error": "Les deux modèles ont échoué"}
    if not r1.get("success"):
        r2["cross_validated"] = False; r2["cross_note"] = "OpenAI only" if _get_lang_static()=="en" else "Seul OpenAI a répondu"; return r2
    if not r2.get("success"):
        r1["cross_validated"] = False; r1["cross_note"] = "Gemini only" if _get_lang_static()=="en" else "Seul Gemini a répondu"; return r1

    merged = dict(r1)

    pa1 = r1.get("plant_analysis", {}) or {}; pa2 = r2.get("plant_analysis", {}) or {}
    sa1 = r1.get("soil_analysis",  {}) or {}; sa2 = r2.get("soil_analysis",  {}) or {}

    d1 = (pa1.get("primary_disease") or "").lower()
    d2 = (pa2.get("primary_disease") or "").lower()
    s1 = (sa1.get("soil_type") or "").lower()
    s2 = (sa2.get("soil_type") or "").lower()

    # garantit une chaîne même si la valeur est None/null
    sev1 = (pa1.get("severity") or "").lower().strip()
    sev2 = (pa2.get("severity") or "").lower().strip()

    # Normaliser les variantes francophones de sévérité
    _SEV_NORMALIZE = {
        "elevé": "high", "eleve": "high", "élevé": "high",
        "moyen": "medium", "modéré": "medium", "modere": "medium",
        "faible": "low", "bas": "low", "aucun": "none", "null": "",
    }
    sev1 = _SEV_NORMALIZE.get(sev1, sev1)
    sev2 = _SEV_NORMALIZE.get(sev2, sev2)

    disease_agree = (d1 == d2) or (d1 in d2) or (d2 in d1)
    soil_agree    = (s1 == s2) or (s1 in s2) or (s2 in s1)
    sev_agree     = (sev1 == sev2)
    coherence     = sum([disease_agree, soil_agree, sev_agree]) / 3.0

    if not disease_agree:
        c1 = float(pa1.get("confidence", 0) or 0)
        c2 = float(pa2.get("confidence", 0) or 0)
        if c2 > c1 + 0.1:
            merged["plant_analysis"]  = pa2
            merged["_disease_winner"] = "openai"
        else:
            merged["_disease_winner"] = "gemini"
    else:
        merged["_disease_winner"] = "both"

    if not soil_agree:
        merged["_soil_note"] = (f"Soil disagreement: Gemini={s1}, OpenAI={s2} — Gemini kept" if _get_lang_static()=="en" else f"Désaccord sol : Gemini={s1}, OpenAI={s2} — Gemini retenu")
    else:
        merged["_soil_note"] = ("Models agree" if _get_lang_static()=="en" else "Accord entre modèles")

    if not sev_agree and merged.get("plant_analysis"):
        sev_order = {"none": 0, "low": 1, "medium": 2, "high": 3}
        # Guard supplémentaire : si l'une des deux valeurs est vide, prendre l'autre
        if not sev1 and sev2:
            worst = sev2
        elif sev1 and not sev2:
            worst = sev1
        elif not sev1 and not sev2:
            worst = "low"   # défaut sécuritaire
        else:
            worst = max([sev1, sev2], key=lambda x: sev_order.get(x or "", 0))
        merged["plant_analysis"]["severity"] = worst
        merged["_severity_note"] = (f"Severity disagreement — kept worst ({worst}) for safety" if _get_lang_static()=="en" else f"Désaccord sévérité — retenu le plus grave ({worst}) pour sécurité")

    # Union des symptômes
    symp1 = pa1.get("symptoms", []) or []
    symp2 = pa2.get("symptoms", []) or []
    if symp2 and merged.get("plant_analysis"):
        all_symp = list(symp1)
        for s in symp2:
            if s and not any(s.lower()[:30] in ex.lower() for ex in all_symp):
                all_symp.append(s)
        merged["plant_analysis"]["symptoms"] = all_symp

    # Union traitements
    def _merge_treat(t1, t2):
        if not t2: return t1 or {}
        result = {}
        for k in ("chemical", "organic", "cultural"):
            lst1 = (t1 or {}).get(k, []) or []
            lst2 = (t2 or {}).get(k, []) or []
            all_items = list(lst1)
            for item in lst2:
                if item and not any(str(item)[:25].lower() in str(ex).lower() for ex in all_items):
                    all_items.append(item)
            result[k] = all_items
        return result

    if merged.get("plant_analysis"):
        merged["plant_analysis"]["treatment"] = _merge_treat(
            pa1.get("treatment", {}), pa2.get("treatment", {}))

    # Union recommandations
    recs1 = r1.get("recommendations", []) or []
    recs2 = r2.get("recommendations", []) or []
    all_recs = list(recs1)
    for rec in recs2:
        if isinstance(rec, dict):
            action = str(rec.get("action") or "")
            if not any(action[:20] in (str(r.get("action") or "") if isinstance(r, dict) else "") for r in all_recs):
                all_recs.append(rec)
    merged["recommendations"] = all_recs

    # Calendrier traitement
    cal1 = r1.get("treatment_calendar", []) or []
    cal2 = r2.get("treatment_calendar", []) or []
    merged["treatment_calendar"] = cal1 or cal2

    # Plan de suivi : prendre le plus complet
    suivi1 = r1.get("weekly_plan", []) or []
    suivi2 = r2.get("weekly_plan", []) or []
    merged["weekly_plan"] = suivi1 if len(suivi1) >= len(suivi2) else suivi2

    # Plan fertilisation
    fert1 = r1.get("fertilization_plan", []) or []
    fert2 = r2.get("fertilization_plan", []) or []
    merged["fertilization_plan"] = fert1 if fert1 else fert2

    merged.update({
        "cross_validated":   True,
        "cross_coherence":   round(coherence, 2),
        "cross_disease_ok":  disease_agree,
        "cross_soil_ok":     soil_agree,
        "cross_severity_ok": sev_agree,
        "cross_note":        (
            (f"✅ Gemini×OpenAI cross-validation — Coherence {coherence*100:.0f}%"
             if coherence >= 0.6
             else f"⚠️ Gemini×OpenAI — Moderate coherence {coherence*100:.0f}% (disagreements resolved)")
            if _get_lang_static() == "en" else
            (f"✅ Croisement Gemini x OpenAI — Cohérence {coherence*100:.0f}%"
             if coherence >= 0.6
             else f"⚠️ Croisement Gemini×OpenAI — Cohérence modérée {coherence*100:.0f}% (désaccords résolus)")
        ),
        "backend":    "online_cross_validated",
        "model_used": f"gemini/{Config.GEMINI_MODELS[0]} × openai/{Config.OPENAI_MODEL}",
        "success":    True,
    })
    return merged

#  Backend Gemini

class _GeminiBackend:
    """
    On configure seulement le client SDK sans appel réseau. Le premier vrai
            appel réseau a lieu uniquement lors de la première analyse réelle.
    """
    def __init__(self):
        self._client  = None
        self._sdk     = None
        self._model   = None
        self.ready    = False
        self._init()

    def _init(self):
        if not Config.gemini_ok():
            return
        # Nouveau SDK google-genai — configuration SANS appel réseau
        try:
            from google import genai
            client = genai.Client(api_key=Config.GEMINI_API_KEY)
            # Choisir le premier modèle de la liste (sans vérification réseau)
            self._client = client
            self._sdk    = "genai"
            self._model  = Config.GEMINI_MODELS[0]
            self.ready   = True
            print(f"✅ Gemini configuré : {self._model} (google-genai SDK — connexion différée)")
            return
        except ImportError:
            pass
        except Exception as e:
            print(f"⚠️ google-genai init : {e}")

        # Ancien SDK google-generativeai — configuration SANS appel réseau
        try:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                import google.generativeai as genai_old
            genai_old.configure(api_key=Config.GEMINI_API_KEY)
            self._client = genai_old.GenerativeModel("gemini-1.5-flash")
            self._sdk    = "generativeai"
            self._model  = "gemini-1.5-flash"
            self.ready   = True
            print(f"✅ Gemini configuré : {self._model} (generativeai SDK — connexion différée)")
            return
        except Exception as e:
            print(f"⚠️ Gemini indisponible : {e}")

    def _try_next_model(self) -> bool:
        """Essaie le modèle suivant dans la liste si le modèle courant échoue."""
        if self._sdk != "genai" or not self._client:
            return False
        try:
            current_idx = Config.GEMINI_MODELS.index(self._model)
            for model in Config.GEMINI_MODELS[current_idx + 1:]:
                self._model = model
                print(f"↩️  Fallback Gemini → {model}")
                return True
        except (ValueError, IndexError):
            pass
        return False

    def call(self, prompt: str, image_paths: list) -> Dict:
        if not self.ready:
            return {"success": False, "error": "Gemini non configuré"}
        try:
            return (self._call_genai if self._sdk == "genai" else self._call_old)(prompt, image_paths)
        except Exception as e:
            return {"success": False, "error": f"Gemini : {e}"}

    def _call_genai(self, prompt: str, image_paths: list) -> Dict:
        # FIX: import dans try/except — PyInstaller peut ne pas avoir google-genai
        try:
            from google.genai import types
        except ImportError:
            return {"success": False, "error": "google-genai non disponible — pip install google-genai"}
        parts = []
        for path in image_paths:
            with open(path, "rb") as f:
                data = f.read()
            ext  = path.lower().rsplit(".", 1)[-1]
            mime = {"jpg":"image/jpeg","jpeg":"image/jpeg","png":"image/png",
                    "webp":"image/webp","bmp":"image/bmp"}.get(ext, "image/jpeg")
            parts.append(types.Part.from_bytes(data=data, mime_type=mime))
        parts.append(types.Part.from_text(text=prompt))

        # Pré-vérification réseau rapide
        # Évite d'essayer tous les modèles si le réseau est simplement coupé.
        import socket as _sock
        _net_ok = False
        try:
            _s = _sock.create_connection(("8.8.8.8", 53), timeout=0.8)
            _s.close()
            _net_ok = True
        except Exception:
            pass
        if not _net_ok:
            return {"success": False, "error": "Réseau inaccessible — mode hors-ligne activé",
                    "network_error": True}

        # Essayer le modèle courant, puis les modèles de fallback si erreur API
        # MAIS stopper immédiatement si erreur réseau (DNS/timeout)
        last_error = ""
        models_to_try = [self._model] + [m for m in Config.GEMINI_MODELS if m != self._model]
        for model in models_to_try:
            try:
                resp = self._client.models.generate_content(
                    model=model,
                    contents=[types.Content(role="user", parts=parts)],
                    config=types.GenerateContentConfig(
                        max_output_tokens=8192,
                        temperature=0.1,
                    ),
                    # Timeout HTTP via httpx (utilisé en interne par google-genai)
                )
                if not resp.text:
                    finish = ""
                    try: finish = str(resp.candidates[0].finish_reason)
                    except Exception: pass
                    last_error = f"Réponse vide Gemini (finish={finish})"
                    continue
                # Succès — mettre à jour le modèle courant si fallback utilisé
                if model != self._model:
                    print(f"✅ Gemini fallback réussi : {model}")
                    self._model = model
                r = _parse_json(resp.text)
                r.update(backend="gemini", model_used=f"gemini/{model}")
                r.setdefault("success", True)
                return r
            except Exception as e:
                last_error = str(e)
                err_str = str(e)
                # Erreur réseau → inutile d'essayer les autres modèles
                if _is_network_error(err_str):
                    print(f"⚠️ Gemini {model} — erreur réseau, abandon immédiat : {err_str[:80]}")
                    return {"success": False,
                            "error": f"Réseau inaccessible ({err_str[:120]})",
                            "network_error": True}
                # Erreur API (quota, auth, modèle indisponible) → essayer le suivant
                print(f"⚠️ Gemini {model} — erreur API, essai modèle suivant : {err_str[:80]}")
                continue
        return {"success": False, "error": f"Gemini tous modèles échoués : {last_error}"}

    def _call_old(self, prompt: str, image_paths: list) -> Dict:
        from PIL import Image as PILImage
        parts = [PILImage.open(p) for p in image_paths] + [prompt]
        resp  = self._client.generate_content(parts)
        if not resp or not resp.text:
            return {"success": False, "error": "Réponse vide Gemini (ancien SDK)"}
        r = _parse_json(resp.text)
        r.update(backend="gemini", model_used=f"gemini/{self._model}")
        r.setdefault("success", True)
        return r

#  Backend OpenAI

class _OpenAIBackend:
    def __init__(self):
        self._client = None
        self.ready   = False
        self._init()

    def _init(self):
        """
        Suppression de l'appel API au démarrage (consommait des tokens,
        ralentissait le boot de 1-3s). Remplacé par validation de format de clé.
        Un appel réel sera effectué seulement lors de la première vraie analyse.
        """
        if not Config.openai_ok():
            return
        key = Config.OPENAI_API_KEY
        # Validation de format : clé OpenAI commence par "sk-" et fait > 20 caractères
        if not (key.startswith("sk-") and len(key) > 20):
            print(f"⚠️ OpenAI clé invalide (format incorrect — longueur {len(key)})")
            return
        try:
            import openai
            self._client = openai.OpenAI(api_key=key)
            self.ready   = True
            print(f"✅ OpenAI configuré : {Config.OPENAI_MODEL} (clé validée par format)")
        except ImportError:
            print("⚠️ openai package manquant — pip install openai")
        except Exception as e:
            self.ready = False

    def call(self, prompt: str, image_paths: list) -> Dict:
        if not self.ready:
            return {"success": False, "error": "OpenAI non configuré"}
        try:
            content = [{"type": "text", "text": prompt}]
            for path in image_paths:
                with open(path, "rb") as f:
                    data = f.read()
                ext  = path.lower().rsplit(".", 1)[-1]
                mime = {"jpg":"image/jpeg","jpeg":"image/jpeg","png":"image/png",
                        "webp":"image/webp","bmp":"image/bmp"}.get(ext, "image/jpeg")
                b64  = base64.b64encode(data).decode("utf-8")
                content.append({"type": "image_url",
                                 "image_url": {"url": f"data:{mime};base64,{b64}", "detail": "high"}})
            resp = self._client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[{"role": "user", "content": content}],
                max_tokens=4096,
            )
            r = _parse_json(resp.choices[0].message.content)
            r.update(backend="openai", model_used=f"openai/{Config.OPENAI_MODEL}")
            r.setdefault("success", True)
            return r
        except Exception as e:
            err = str(e)
            if "429" in err or "quota" in err.lower():
                self.ready = False
                return {"success": False, "error": "OpenAI quota dépassé", "quota_exceeded": True}
            if "401" in err or "invalid" in err.lower():
                self.ready = False
                return {"success": False, "error": "OpenAI clé invalide (401)"}
            return {"success": False, "error": f"OpenAI : {e}"}

#  Client IA unifié

class AIClient:
    """
    Client IA unifié — Gemini + OpenAI avec croisement optionnel.
    Intègre les prévisions météo 14-30j et les données FAO dans les prompts.
    """

    def __init__(self):
        self._gemini = _GeminiBackend() if Config.gemini_ok() else None
        self._openai = _OpenAIBackend() if Config.openai_ok() else None
        self._available  = bool(
            (self._gemini and self._gemini.ready) or
            (self._openai and self._openai.ready)
        )
        self._cross_mode = bool(
            self._gemini and self._gemini.ready and
            self._openai and self._openai.ready
        )
        if self._cross_mode:
            print("🔀 Mode croisement Gemini×OpenAI activé — fiabilité maximale")
        elif self._available:
            prov = "Gemini" if (self._gemini and self._gemini.ready) else "OpenAI"
            print(f"ℹ️ Mode simple ({prov})")

    def is_available(self) -> bool: return self._available
    def is_cross_mode(self) -> bool: return self._cross_mode

    def get_provider(self) -> str:
        if self._cross_mode: return "gemini+openai"
        if self._gemini and self._gemini.ready: return "gemini"
        if self._openai and self._openai.ready: return "openai"
        return "none"

    def get_model_name(self) -> str:
        if self._cross_mode:
            return f"{self._gemini._model} × {Config.OPENAI_MODEL}"
        if self._gemini and self._gemini.ready:
            return self._gemini._model or "gemini"
        if self._openai and self._openai.ready:
            return Config.OPENAI_MODEL
        return "local"

    @staticmethod
    def _get_lang() -> str:
        """
        Retourne la langue courante pour les prompts API.
        Priorité : I18n (singleton langue) > APP_SETTINGS > "fr"
        """
        try:
            from i18n import I18n
            return I18n.get_language()
        except Exception:
            pass
        try:
            from styles import APP_SETTINGS
            return getattr(APP_SETTINGS, "language", "fr")
        except Exception:
            return "fr"

    #  Analyse principale

    def analyze_both(self, plant_path: str, soil_path: str,
                     weather: Dict, crop: Dict) -> Dict:
        if not self._available:
            return {"success": False, "error": "No AI service configured" if self._get_lang()=="en" else "Aucun service IA configuré"}

        try:
            from local_models import detect_image_inversion
            inv = detect_image_inversion(plant_path, soil_path)
        except Exception:
            inv = {"inverted": False, "warning": ""}

        lang   = self._get_lang()
        prompt = self._prompt_analyze_both(weather, crop, lang)

        if self._cross_mode:
            r_gemini, r_openai = {}, {}

            def call_gemini():
                nonlocal r_gemini
                r_gemini = self._gemini.call(prompt, [plant_path, soil_path])

            def call_openai():
                nonlocal r_openai
                r_openai = self._openai.call(prompt, [plant_path, soil_path])

            t1 = threading.Thread(target=call_gemini, daemon=True)
            t2 = threading.Thread(target=call_openai, daemon=True)
            t1.start(); t2.start()
            # Timeout 30s max par service — si réseau coupé
            # immédiatement (pré-check DNS 0.5s) donc pas de blocage long
            t1.join(timeout=30); t2.join(timeout=30)

            # Si les deux services ont une erreur réseau → basculer offline immédiatement
            gemini_net_err = r_gemini.get("network_error", False)
            openai_net_err = r_openai.get("network_error", False)
            if gemini_net_err and openai_net_err:
                return {"success": False,
                        "error": "Network unavailable — please check your connection" if self._get_lang()=="en" else "Réseau inaccessible — vérifiez votre connexion",
                        "network_error": True,
                        "cross_validated": False}

            openai_ok = r_openai.get("success", False) and not r_openai.get("quota_exceeded")
            if not openai_ok:
                if self._openai and r_openai.get("quota_exceeded"):
                    self._openai.ready = False
                if r_gemini.get("success"):
                    r_gemini.update({"cross_validated": False,
                                     "cross_note": "Simple Gemini mode (OpenAI unavailable)" if self._get_lang()=="en" else "Mode simple Gemini (OpenAI indisponible)",
                                     "crop_params": crop})
                    if not r_gemini.get("image_inversion_warning") and inv.get("warning"):
                        r_gemini["image_inversion_warning"] = inv["warning"]
                    return r_gemini
                return {"success": False, "error": "Gemini and OpenAI both failed" if self._get_lang()=="en" else "Gemini et OpenAI ont tous deux échoué",
                        "cross_validated": False}

            merged = _merge_cross_results(r_gemini, r_openai)
            merged["crop_params"] = crop
            if not merged.get("image_inversion_warning") and inv.get("warning"):
                merged["image_inversion_warning"]  = inv["warning"]
                merged["image_inversion_detected"] = inv["inverted"]
            return merged
        else:
            backend = self._gemini if (self._gemini and self._gemini.ready) else self._openai
            if backend is None or not backend.ready:
                return {"success": False, "error": "No AI service available" if self._get_lang()=="en" else "Aucun service IA disponible"}
            result = backend.call(prompt, [plant_path, soil_path])
            result["crop_params"]     = crop
            result["cross_validated"] = False
            result["cross_note"]      = "Mode simple (une seule clé IA)"
            if not result.get("image_inversion_warning") and inv.get("warning"):
                result["image_inversion_warning"]  = inv["warning"]
                result["image_inversion_detected"] = inv["inverted"]
            return result

    def analyze_plant(self, image_path: str) -> Dict:
        if not self._available:
            return {"success": False, "error": "No AI service" if self._get_lang()=="en" else "Aucun service IA"}
        backend = self._gemini if (self._gemini and self._gemini.ready) else self._openai
        return backend.call(self._prompt_plant(self._get_lang()), [image_path])

    def analyze_soil(self, image_path: str) -> Dict:
        if not self._available:
            return {"success": False, "error": "No AI service" if self._get_lang()=="en" else "Aucun service IA"}
        backend = self._gemini if (self._gemini and self._gemini.ready) else self._openai
        return backend.call(self._prompt_soil(self._get_lang()), [image_path])

    def quick_analyze(self, plant_path: str, soil_path: str) -> Tuple[Dict, Dict]:
        if not self._available:
            return {}, {}
        backend = self._gemini if (self._gemini and self._gemini.ready) else self._openai
        result  = backend.call(self._prompt_quick(self._get_lang()), [plant_path, soil_path])
        if result.get("success"):
            plant_r = result.get("plant", {})
            soil_r  = result.get("soil",  {})
            if "ph_from_plant" in result:
                plant_r["ph_from_plant"] = result["ph_from_plant"]
            if result.get("inversion_detected"):
                plant_r["_quick_inversion_detected"] = True
                plant_r["_quick_inversion_note"]     = result.get("inversion_note", "")
            return plant_r, soil_r
        return {}, {}

    # Prompts

    @staticmethod
    def _prompt_plant(lang: str = "fr") -> str:
        if lang == "en":
            return (
                "You are an expert in plant pathology and tropical agronomy. "
                "Analyze this image and respond ONLY in valid JSON (no markdown):\n"
                '{"success":true,'
                '"crop_type":"crop type (maize, tomato, cassava, cowpea, sesame, moringa, millet, sugarcane, etc.)",'
                '"primary_disease":"disease name in English (or Healthy if healthy)",'
                '"confidence":0.9,'
                '"severity":"low|medium|high",'
                '"symptoms":["symptom1","symptom2","symptom3"],'
                '"treatment":{"chemical":["treatment1"],"organic":["treatment1"],"cultural":["practice1"]},'
                '"growth_stage":"Germination|Vegetative Growth|Tillering/Branching|Flowering|Fruiting|Maturity|Harvest",'
                '"estimated_yield_impact":"X% estimated loss (ref. FAO sub-Saharan Africa)",'
                '"phenological_notes":"observations on the plant stage"}'
            )
        return (
            "Tu es un expert en pathologie végétale et agronomie tropicale. "
            "Analyse cette image et réponds UNIQUEMENT en JSON valide (sans markdown) :\n"
            '{"success":true,'
            '"crop_type":"type de culture (maïs, tomate, manioc, niébé, sésame, moringa, millet, canne à sucre, etc.)",'
            '"primary_disease":"nom de la maladie en français (ou Healthy si sain)",'
            '"confidence":0.9,'
            '"severity":"low|medium|high",'
            '"symptoms":["symptôme1","symptôme2","symptôme3"],'
            '"treatment":{"chemical":["traitement1"],"organic":["traitement1"],"cultural":["pratique1"]},'
            '"growth_stage":"Germination|Croissance végétative|Tallage/Ramification|Floraison|Fructification|Maturité|Récolte",'
            '"estimated_yield_impact":"X% de perte estimée (réf. FAO Afrique sub-saharienne)",'
            '"phenological_notes":"observations sur le stade de la plante"}'
        )

    @staticmethod
    def _prompt_soil(lang: str = "fr") -> str:
        if lang == "en":
            return (
                "You are an expert in pedology and tropical agronomy. "
                "Analyze this soil image and respond ONLY in valid JSON:\n"
                '{"success":true,'
                '"soil_type":"Clay|Sandy|Loamy|Laterite|Peaty|Calcareous|Humus-rich|Volcanic",'
                '"texture":"texture description",'
                '"color":"observed color",'
                '"organic_matter":"LOW|MEDIUM|HIGH",'
                '"ph_estimate":"ACID (pH<6)|NEUTRAL (pH 6-7)|ALKALINE (pH>7)",'
                '"ph_value":6.5,'
                '"drainage":"POOR|MODERATE|GOOD",'
                '"structure":"granular|platy|massive|blocky",'
                '"suitable_crops":["maize","cassava","cowpea","sesame","millet","etc."],'
                '"recommendations":["recommendation1","recommendation2"]}'
            )
        return (
            "Tu es un expert en pédologie et agronomie tropicale. "
            "Analyse cette image de sol et réponds UNIQUEMENT en JSON valide :\n"
            '{"success":true,'
            '"soil_type":"Argileux|Sableux|Limoneux|Latérite|Tourbeux|Calcaire|Humifère|Volcanique",'
            '"texture":"description de la texture",'
            '"color":"couleur observée",'
            '"organic_matter":"FAIBLE|MOYEN|ÉLEVÉ",'
            '"ph_estimate":"ACIDE (pH<6)|NEUTRE (pH 6-7)|ALCALIN (pH>7)",'
            '"ph_value":6.5,'
            '"drainage":"MAUVAIS|MOYEN|BON",'
            '"structure":"granulaire|lamellaire|massive|fragmentaire",'
            '"suitable_crops":["maïs","manioc","niébé","sésame","millet","etc."],'
            '"recommendations":["recommandation1","recommandation2"]}'
        )

    @staticmethod
    def _prompt_analyze_both(weather: Dict, crop: Dict, lang: str = "fr") -> str:
        """
        Prompt enrichi bilingue (fr|en) avec :
        - Météo actuelle + prévisions 14-30 jours
        - Paramètres culture, données FAO en ligne, contexte ravageurs
        """
        from datetime import datetime, timedelta

        cur  = weather.get("current",  {}) or {}
        fore = weather.get("forecast", []) or []
        summ = weather.get("summary",  {}) or {}

        if fore:
            if lang == "en":
                fore_str = (
                    f"{len(fore)} days available | "
                    f"Avg temp {summ.get('temp_avg_period','?')}°C | "
                    f"Avg humidity {summ.get('humidity_avg_period','?')}% | "
                    f"Total rain {summ.get('total_rain_mm','?')}mm | "
                    f"Dry days {summ.get('dry_days','?')} | "
                    f"High-stress days {summ.get('high_stress_days','?')}"
                )
            else:
                fore_str = (
                    f"{len(fore)} jours disponibles | "
                    f"T°moy {summ.get('temp_avg_period','?')}°C | "
                    f"Hum.moy {summ.get('humidity_avg_period','?')}% | "
                    f"Pluie totale {summ.get('total_rain_mm','?')}mm | "
                    f"Jours secs {summ.get('dry_days','?')} | "
                    f"Stress élevé {summ.get('high_stress_days','?')} jours"
                )
        else:
            fore_str = "Forecast unavailable" if lang == "en" else "Prévisions non disponibles"

        culture_str = json.dumps(crop, ensure_ascii=False)
        crop_name   = crop.get("culture", "")

        fao = AIClient._get_fao_data_online(crop_name)
        if lang == "en":
            fao_str = (
                f"FAO baseline yield: {fao.get('baseline','-')} T/ha | "
                f"Potential: {fao.get('potential','-')} T/ha | "
                f"Source: {fao.get('source','local')}"
            )
        else:
            fao_str = (
                f"Rendement FAO baseline : {fao.get('baseline','-')} T/ha | "
                f"Potentiel : {fao.get('potential','-')} T/ha | "
                f"Source : {fao.get('source','local')}"
            )

        pest_ctx = ""
        try:
            from pest_detection import build_pest_prompt_context
            pest_ctx = build_pest_prompt_context(crop_name, weather)
            # Traduire le contexte ravageurs si EN
            if lang == "en" and pest_ctx:
                pest_ctx = pest_ctx.replace("RAVAGEURS PRIORITAIRES pour", "PRIORITY PESTS for")
                pest_ctx = pest_ctx.replace("Conditions actuelles (chaud+sec) : risque acariens/aleurodes élevé",
                                            "Current conditions (hot+dry): high mite/whitefly risk")
                pest_ctx = pest_ctx.replace("Humidité élevée : risque pucerons/FAW accru",
                                            "High humidity: increased aphid/FAW risk")
                pest_ctx = pest_ctx.replace("Signaler tout ravageur détecté dans pest_detected",
                                            "Report any detected pest in pest_detected")
        except Exception:
            pass

        today = datetime.now()
        weeks = []
        for i in range(8):
            start = today + timedelta(weeks=i)
            end   = start + timedelta(days=6)
            if lang == "en":
                weeks.append(f"Week {i+1}: From {start.strftime('%m/%d')} to {end.strftime('%m/%d/%Y')}")
            else:
                weeks.append(f"Semaine {i+1}: Du {start.strftime('%d/%m')} au {end.strftime('%d/%m/%Y')}")
        weeks_str = " | ".join(weeks)

        if lang == "en":
            intro = (
                f"You are an expert agronomist specializing in African tropical agriculture. "
                f"Simultaneously analyze the PLANT image (first) and the SOIL (second).\n\n"
                f"AGRONOMIC CONTEXT:\n"
                f"- Crop parameters: {culture_str}\n"
                f"- FAO sub-Saharan Africa data: {fao_str}\n"
                f"- Current weather: Temp {cur.get('temperature','?')}°C, Hum {cur.get('humidity','?')}%, "
                f"Wind {cur.get('wind_speed','?')} km/h, Rain 1h {cur.get('rain_1h',0)}mm\n"
                f"- Forecast: {fore_str}\n"
                f"- Agro weather alerts: {', '.join(cur.get('agro_alerts', [])) or 'None'}\n"
                f"- Follow-up plan dates: {weeks_str}\n"
                + (f"- {pest_ctx}\n" if pest_ctx else "")
                + "\nIMPORTANT: If the first image looks like SOIL rather than a plant, "
                "or if the second image looks like a PLANT rather than soil, "
                "flag the inversion in image_inversion_warning.\n\n"
                "Respond ONLY in valid JSON without markdown. ALL text fields must be in ENGLISH:\n"
                '{"success":true,'
                '"image_inversion_detected":false,'
                '"image_inversion_warning":"",'
                '"plant_analysis":{'
                '"crop_type":"detected crop",'
                '"primary_disease":"disease name in English (Healthy if healthy)",'
                '"confidence":0.9,'
                '"severity":"low|medium|high",'
                '"symptoms":["complete list of observed symptoms in English"],'
                '"treatment":{"chemical":["all chemical treatments"],"organic":["all organic treatments"],"cultural":["all cultural practices"]},'
                '"growth_stage":"Germination|Vegetative Growth|Tillering/Branching|Flowering|Fruiting|Maturity|Harvest",'
                '"estimated_yield_impact":"X% loss (based on FAO data)",'
                '"phenological_notes":"observations and risks at current stage",'
                '"pest_detected":["list of suspected pest IDs, e.g. Fall_Armyworm, Aphid — empty if none"],'
                '"pest_risk":"LOW|MODERATE|HIGH"},'
                '"soil_analysis":{'
                '"soil_type":"Clay|Sandy|Loamy|Laterite|Peaty|Calcareous|Humus-rich|Volcanic",'
                '"texture":"...",'
                '"color":"soil color",'
                '"organic_matter":"LOW|MEDIUM|HIGH",'
                '"ph_estimate":"ACID (pH<6)|NEUTRAL (pH 6-7)|ALKALINE (pH>7)",'
                '"ph_value":6.5,'
                '"drainage":"POOR|MODERATE|GOOD",'
                '"structure":"granular|platy|massive|blocky",'
                '"suitable_crops":["suitable crops"],'
                '"recommendations":["all soil recommendations in English"]},'
                '"recommendations":[{"priority":"urgent|important|advised","action":"concrete action in English","details":"implementation details","expected_impact":"estimated impact"}],'
                '"fertilization_plan":[{"timing":"application time","product":"product","dose":"quantity/ha","purpose":"objective","priority":"urgent|important|advised","note":"practical advice"}],'
                '"treatment_calendar":[{"week":1,"date_range":"From MM/DD to MM/DD/YYYY","action":"...","details":"...","urgency":"..."}],'
                '"weekly_plan":[{"week":1,"date_range":"From MM/DD to MM/DD/YYYY","tasks":["task1","task2"],"monitoring":"indicators to monitor","agro_indicators":["indicator1"]}]}'
            )
        else:
            intro = (
                f"Tu es un agronome expert spécialisé en agriculture tropicale africaine. "
                f"Analyse simultanément l'image de PLANTE (première) et le SOL (seconde).\n\n"
                f"CONTEXTE AGRONOMIQUE :\n"
                f"- Paramètres culture : {culture_str}\n"
                f"- Données FAO Afrique sub-saharienne : {fao_str}\n"
                f"- Météo actuelle : Temp {cur.get('temperature','?')}°C, Hum {cur.get('humidity','?')}%, "
                f"Vent {cur.get('wind_speed','?')} km/h, Pluie 1h {cur.get('rain_1h',0)}mm\n"
                f"- Prévisions {fore_str}\n"
                f"- Alertes météo agro : {', '.join(cur.get('agro_alerts', [])) or 'Aucune'}\n"
                f"- Dates plan de suivi : {weeks_str}\n"
                + (f"- {pest_ctx}\n" if pest_ctx else "")
                + "\nIMPORTANT : Si la première image ressemble à un SOL plutôt qu'à une plante, "
                "ou si la seconde image ressemble à une PLANTE plutôt qu'à du sol, "
                "signale l'inversion dans image_inversion_warning.\n\n"
                "Réponds UNIQUEMENT en JSON valide sans markdown :\n"
                '{"success":true,'
                '"image_inversion_detected":false,'
                '"image_inversion_warning":"",'
                '"plant_analysis":{'
                '"crop_type":"culture détectée",'
                '"primary_disease":"maladie en français (Healthy si sain)",'
                '"confidence":0.9,'
                '"severity":"low|medium|high",'
                '"symptoms":["liste complète des symptômes observés"],'
                '"treatment":{"chemical":["tous les traitements chimiques"],"organic":["tous les traitements bio"],"cultural":["toutes les pratiques culturales"]},'
                '"growth_stage":"stade phénologique",'
                '"estimated_yield_impact":"X% de perte (basé données FAO)",'
                '"phenological_notes":"observations et risques au stade actuel",'
                '"pest_detected":["liste IDs ravageurs suspectés, ex: Fall_Armyworm, Aphid — vide si aucun"],'
                '"pest_risk":"FAIBLE|MODÉRÉ|ÉLEVÉ"},'
                '"soil_analysis":{'
                '"soil_type":"Argileux|Sableux|Limoneux|Latérite|Tourbeux|Calcaire|Humifère|Volcanique",'
                '"texture":"...",'
                '"color":"couleur du sol",'
                '"organic_matter":"FAIBLE|MOYEN|ÉLEVÉ",'
                '"ph_estimate":"ACIDE (pH<6)|NEUTRE (pH 6-7)|ALCALIN (pH>7)",'
                '"ph_value":6.5,'
                '"drainage":"MAUVAIS|MOYEN|BON",'
                '"structure":"granulaire|lamellaire|massive|fragmentaire",'
                '"suitable_crops":["cultures adaptées"],'
                '"recommendations":["toutes les recommandations sol"]},'
                '"recommendations":[{"priority":"urgent|important|conseillé","action":"action concrète","details":"détails de mise en oeuvre","expected_impact":"impact estimé"}],'
                '"fertilization_plan":[{"timing":"moment dapplication","product":"produit","dose":"quantité/ha","purpose":"objectif","priority":"urgent|important|conseillé","note":"conseil pratique"}],'
                '"treatment_calendar":[{"week":1,"date_range":"Du JJ/MM au JJ/MM/YYYY","action":"...","details":"...","urgency":"..."}],'
                '"weekly_plan":[{"week":1,"date_range":"Du JJ/MM au JJ/MM/YYYY","tasks":["tâche1","tâche2"],"monitoring":"indicateurs à surveiller","agro_indicators":["indicateur1"]}]}'
            )
        return intro

    @staticmethod
    def _get_fao_data_online(crop_name: str) -> dict:
        """
        Tente de récupérer les données FAO en ligne depuis l'API FAOSTAT publique.
        Timeout 4s pour ne pas bloquer. Fallback sur données locales si offline/erreur.
        """
        # Mapping cultures → codes FAO (élément 5419 = yield hg/ha)
        _FAO_CODES = {
            "Maïs": 56, "Riz": 27, "Sorgho": 83, "Millet": 79,
            "Manioc": 125, "Igname": 116, "Patate douce": 122,
            "Arachide": 242, "Soja": 236, "Haricot": 176, "Niébé": 195,
            "Café": 656, "Cacao": 661, "Coton": 328, "Canne à sucre": 156,
            "Sésame": 289, "Banane": 486, "Tomate": 388, "Oignon": 403,
        }
        # Données locales de fallback
        local = Config.get_fao_yield(crop_name)
        item_code = _FAO_CODES.get(crop_name)
        if not item_code:
            return {**local, "source": "FAO local (culture non mappée)"}

        try:
            import requests
            # API FAOSTAT publique — Afrique sub-saharienne , rendement
            url = "https://fenixservices.fao.org/faostat/api/v1/en/data/QCL"
            params = {
                "item_code": item_code,
                "element_code": 5419,
                "area_code": 26,
                "year": "2022,2023",
                "output_type": "json",
            }
            resp = requests.get(url, params=params, timeout=4)
            resp.raise_for_status()
            data = resp.json()
            values = [
                float(d["Value"]) / 10000.0  # hg/ha → T/ha
                for d in data.get("data", [])
                if d.get("Value") and str(d["Value"]).replace(".", "").isdigit()
            ]
            if values and 0.1 < (avg := sum(values) / len(values)) < 200:
                # Utiliser valeur réelle comme baseline, potentiel = local (stable)
                return {
                    "baseline": round(avg, 2),
                    "potential": local.get("potential", avg * 3),
                    "regional": round(avg * 0.85, 2),
                    "source": f"FAOSTAT 2022-2023 (en ligne, {len(values)} points)",
                }
        except Exception:
            pass
        return {**local, "source": "FAO local (données embarquées 2022-2023)"}


    @staticmethod
    def _prompt_quick(lang: str = "fr") -> str:
        if lang == "en":
            return (
                "You are an expert agronomist. Analyze these two images carefully.\n"
                "The FIRST image is a PLANT (leaf, stem, or crop).\n"
                "The SECOND image is SOIL (earth, agricultural land).\n"
                "Possible crops: maize, tomato, cassava, rice, groundnut, sorghum, millet, cowpea, sesame, moringa, "
                "sugarcane, coffee, cocoa, cotton, soybean, bean, banana, yam, sweet potato, onion, pepper, "
                "okra, watermelon, pineapple, plantain.\n"
                "IMPORTANT: If the FIRST image looks like SOIL, set inversion_detected=true.\n"
                "Respond ONLY in valid JSON:\n"
                '{"inversion_detected":false,'
                '"inversion_note":"",'
                '"plant":{'
                '"crop_type":"EXACTLY one of the types listed above, or empty if uncertain",'
                '"growth_stage":"Germination|Vegetative Growth|Tillering/Branching|Flowering|Fruiting|Maturity|Harvest",'
                '"health_status":"healthy|diseased|stressed",'
                '"primary_disease":"exact disease name in English, or Healthy if healthy",'
                '"ph_from_plant":6.5},'
                '"soil":{'
                '"soil_type":"Clay|Sandy|Loamy|Laterite|Peaty|Calcareous|Humus-rich|Volcanic",'
                '"ph_estimate":"ACID (pH<6)|NEUTRAL (pH 6-7)|ALKALINE (pH>7)",'
                '"ph_value":6.5,'
                '"organic_matter":"LOW|MEDIUM|HIGH"}}'
            )
        return (
            "Tu es un agronome expert. Analyse ces deux images avec précision.\n"
            "La PREMIÈRE image est une PLANTE (feuille, tige, ou culture).\n"
            "La SECONDE image est un SOL (terre, terrain agricole).\n"
            "Cultures possibles : maïs, tomate, manioc, riz, arachide, sorgho, millet, niébé, sésame, moringa, "
            "canne à sucre, café, cacao, coton, soja, haricot, banane, igname, patate douce, oignon, piment, "
            "gombo, pastèque, ananas, plantain.\n"
            "IMPORTANT : Si la PREMIÈRE image ressemble à du SOL, indique inversion_detected=true.\n"
            "Réponds UNIQUEMENT en JSON valide :\n"
            '{"inversion_detected":false,'
            '"inversion_note":"",'
            '"plant":{'
            '"crop_type":"EXACTEMENT un des types listés ci-dessus, ou vide si incertain",'
            '"growth_stage":"Germination|Croissance végétative|Tallage/Ramification|Floraison|Fructification|Maturité|Récolte",'
            '"health_status":"sain|malade|stress",'
            '"primary_disease":"nom exact de la maladie en français, ou Healthy si sain",'
            '"ph_from_plant":6.5},'
            '"soil":{'
            '"soil_type":"Argileux|Sableux|Limoneux|Latérite|Tourbeux|Calcaire|Humifère|Volcanique",'
            '"ph_estimate":"ACIDE (pH<6)|NEUTRE (pH 6-7)|ALCALIN (pH>7)",'
            '"ph_value":6.5,'
            '"organic_matter":"FAIBLE|MOYEN|ÉLEVÉ"}}'
        )


# Alias de compatibilité
GeminiClient = AIClient