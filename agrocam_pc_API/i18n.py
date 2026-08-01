"""
i18n.py — Internationalisation AgroCam IA
Langues supportées : Français (fr), English (en)
"""
from __future__ import annotations
from typing import Dict

#  Dictionnaires de traduction

_TRANSLATIONS: Dict[str, Dict[str, str]] = {

    # Interface principale
    "app_title":              {"fr": "AgroCam IA", "en": "AgroCam AI"},
    "app_subtitle":           {"fr": "Analyse Agricole par Intelligence Artificielle",
                               "en": "Agricultural Analysis by Artificial Intelligence"},
    "btn_analyze":            {"fr": "Lancer l'analyse", "en": "Start Analysis"},
    "btn_load_plant":         {"fr": "Charger image plante", "en": "Load plant image"},
    "btn_load_soil":          {"fr": "Charger image sol", "en": "Load soil image"},
    "btn_export_pdf":         {"fr": "Exporter PDF", "en": "Export PDF"},
    "btn_reset":              {"fr": "Réinitialiser", "en": "Reset"},
    "btn_clear":              {"fr": "Effacer", "en": "Clear"},
    "btn_settings":           {"fr": "Paramètres", "en": "Settings"},
    "btn_train":              {"fr": "Entraîner les modèles", "en": "Train Models"},
    "btn_weather":            {"fr": "Météo", "en": "Weather"},
    "btn_batch":              {"fr": "Analyse en lot", "en": "Batch Analysis"},

    #Sections
    "section_images":         {"fr": "Images", "en": "Images"},
    "section_params":         {"fr": "Paramètres", "en": "Parameters"},
    "section_results":        {"fr": "Résultats", "en": "Results"},
    "section_yield":          {"fr": "Rendement", "en": "Yield"},
    "section_weather":        {"fr": "Météo", "en": "Weather"},
    "section_pests":          {"fr": "Ravageurs", "en": "Pests"},
    "section_training":       {"fr": "Entraînement", "en": "Training"},
    "section_settings":       {"fr": "Paramètres", "en": "Settings"},

    # Labels champs
    "label_crop":             {"fr": "Culture", "en": "Crop"},
    "label_superficie":       {"fr": "Superficie (ha)", "en": "Area (ha)"},
    "label_ph":               {"fr": "pH du sol", "en": "Soil pH"},
    "label_humidity":         {"fr": "Humidité (%)", "en": "Humidity (%)"},
    "label_location":         {"fr": "Localisation", "en": "Location"},
    "label_stage":            {"fr": "Stade phénologique", "en": "Growth Stage"},
    "label_irrigation":       {"fr": "Irrigation", "en": "Irrigation"},
    "label_fertilisation":    {"fr": "Fertilisation", "en": "Fertilization"},
    "label_season":           {"fr": "Saison", "en": "Season"},

    # Résultats analyse
    "result_disease":         {"fr": "Maladie détectée", "en": "Detected Disease"},
    "result_soil_type":       {"fr": "Type de sol", "en": "Soil Type"},
    "result_severity":        {"fr": "Sévérité", "en": "Severity"},
    "result_confidence":      {"fr": "Confiance", "en": "Confidence"},
    "result_yield_current":   {"fr": "Rendement actuel estimé", "en": "Estimated Current Yield"},
    "result_yield_optimized": {"fr": "Rendement optimisé", "en": "Optimized Yield"},
    "result_yield_potential": {"fr": "Potentiel FAO", "en": "FAO Potential"},
    "result_improvement":     {"fr": "Amélioration possible", "en": "Possible Improvement"},
    "result_total_prod":      {"fr": "Production totale", "en": "Total Production"},
    "result_score":           {"fr": "Score agronomique", "en": "Agronomic Score"},
    "result_healthy":         {"fr": "Plante saine", "en": "Healthy Plant"},

    # Sévérités
    "severity_low":           {"fr": "Faible", "en": "Low"},
    "severity_medium":        {"fr": "Moyen", "en": "Medium"},
    "severity_high":          {"fr": "Élevé", "en": "High"},
    "severity_none":          {"fr": "Aucune", "en": "None"},

    # Stades phénologiques
    "stage_germination":      {"fr": "Germination", "en": "Germination"},
    "stage_vegetative":       {"fr": "Croissance végétative", "en": "Vegetative Growth"},
    "stage_tillering":        {"fr": "Tallage/Ramification", "en": "Tillering/Branching"},
    "stage_flowering":        {"fr": "Floraison", "en": "Flowering"},
    "stage_fruiting":         {"fr": "Fructification", "en": "Fruiting"},
    "stage_maturity":         {"fr": "Maturité", "en": "Maturity"},
    "stage_harvest":          {"fr": "Récolte", "en": "Harvest"},

    # Messages statut
    "status_analyzing":       {"fr": "Analyse en cours…", "en": "Analyzing…"},
    "status_training":        {"fr": "Entraînement en cours…", "en": "Training in progress…"},
    "status_ready":           {"fr": "Prêt", "en": "Ready"},
    "status_error":           {"fr": "Erreur", "en": "Error"},
    "status_success":         {"fr": "Succès", "en": "Success"},
    "status_loading":         {"fr": "Chargement…", "en": "Loading…"},
    "status_no_image":        {"fr": "Aucune image chargée", "en": "No image loaded"},
    "status_ai_online":       {"fr": "IA en ligne", "en": "AI Online"},
    "status_ai_offline":      {"fr": "Mode hors-ligne", "en": "Offline Mode"},
    "status_no_key":          {"fr": "Aucune clé API configurée",
                               "en": "No API key configured"},

    #  Messages d'erreur
    "error_no_image":         {"fr": "Veuillez charger les deux images avant l'analyse.",
                               "en": "Please load both images before analyzing."},
    "error_image_blurry":     {"fr": "Image trop floue — veuillez reprendre la photo.",
                               "en": "Image too blurry — please retake the photo."},
    "error_invalid_ph":       {"fr": "Valeur de pH invalide (0-14).",
                               "en": "Invalid pH value (0-14)."},
    "error_invalid_area":     {"fr": "Superficie invalide.", "en": "Invalid area."},
    "error_api":              {"fr": "Erreur API — vérifiez votre connexion et votre clé.",
                               "en": "API error — check your connection and key."},
    "error_pdf":              {"fr": "Erreur lors de la génération du PDF.",
                               "en": "Error generating PDF."},

    # Météo
    "weather_temperature":    {"fr": "Température", "en": "Temperature"},
    "weather_humidity":       {"fr": "Humidité", "en": "Humidity"},
    "weather_wind":           {"fr": "Vent", "en": "Wind"},
    "weather_rain":           {"fr": "Pluie", "en": "Rain"},
    "weather_pressure":       {"fr": "Pression", "en": "Pressure"},
    "weather_forecast":       {"fr": "Prévisions", "en": "Forecast"},
    "weather_days":           {"fr": "jours", "en": "days"},
    "weather_no_key":         {"fr": "Clé OpenWeatherMap non configurée.",
                               "en": "OpenWeatherMap key not configured."},
    "weather_agro_alerts":    {"fr": "Alertes agro-météo", "en": "Agro-weather Alerts"},
    "weather_stress_low":     {"fr": "Stress FAIBLE", "en": "LOW Stress"},
    "weather_stress_medium":  {"fr": "Stress MODÉRÉ", "en": "MODERATE Stress"},
    "weather_stress_high":    {"fr": "Stress ÉLEVÉ", "en": "HIGH Stress"},

    # Recommandations
    "rec_urgent":             {"fr": "URGENT", "en": "URGENT"},
    "rec_important":          {"fr": "IMPORTANT", "en": "IMPORTANT"},
    "rec_advised":            {"fr": "CONSEILLÉ", "en": "ADVISED"},
    "rec_gain":               {"fr": "Gain potentiel", "en": "Potential gain"},

    # Ravageurs
    "pest_title":             {"fr": "Détection ravageurs", "en": "Pest Detection"},
    "pest_risk_low":          {"fr": "Risque FAIBLE", "en": "LOW Risk"},
    "pest_risk_medium":       {"fr": "Risque MODÉRÉ", "en": "MODERATE Risk"},
    "pest_risk_high":         {"fr": "Risque ÉLEVÉ", "en": "HIGH Risk"},
    "pest_treatment_chem":    {"fr": "Traitement chimique", "en": "Chemical Treatment"},
    "pest_treatment_org":     {"fr": "Traitement biologique", "en": "Biological Treatment"},
    "pest_treatment_cult":    {"fr": "Pratiques culturales", "en": "Cultural Practices"},
    "pest_threshold":         {"fr": "Seuil économique", "en": "Economic Threshold"},
    "pest_monitoring":        {"fr": "Surveillance", "en": "Monitoring"},
    "pest_none_detected":     {"fr": "Aucun ravageur détecté", "en": "No pest detected"},

    #  Analyse en lot
    "batch_title":            {"fr": "Analyse en lot", "en": "Batch Analysis"},
    "batch_add_folder":       {"fr": "Ajouter dossier", "en": "Add Folder"},
    "batch_add_files":        {"fr": "Ajouter fichiers", "en": "Add Files"},
    "batch_start":            {"fr": "Lancer l'analyse en lot", "en": "Start Batch Analysis"},
    "batch_export":           {"fr": "Exporter résultats CSV", "en": "Export Results CSV"},
    "batch_progress":         {"fr": "{n}/{total} images analysées", "en": "{n}/{total} images analyzed"},
    "batch_done":             {"fr": "Analyse en lot terminée", "en": "Batch analysis complete"},
    "batch_col_image":        {"fr": "Image", "en": "Image"},
    "batch_col_disease":      {"fr": "Maladie", "en": "Disease"},
    "batch_col_severity":     {"fr": "Sévérité", "en": "Severity"},
    "batch_col_confidence":   {"fr": "Confiance", "en": "Confidence"},
    "batch_col_soil":         {"fr": "Sol", "en": "Soil"},
    "batch_col_yield":        {"fr": "Rendement T/ha", "en": "Yield T/ha"},
    "batch_col_score":        {"fr": "Score", "en": "Score"},

    # GPU
    "gpu_available":          {"fr": "GPU détecté", "en": "GPU detected"},
    "gpu_not_available":      {"fr": "GPU non disponible — CPU utilisé",
                               "en": "GPU not available — using CPU"},
    "gpu_cuda":               {"fr": "CUDA (NVIDIA)", "en": "CUDA (NVIDIA)"},
    "gpu_opencl":             {"fr": "OpenCL", "en": "OpenCL"},

    # AgroBot Chatbot
    "chatbot_title":          {"fr": "AgroBot — Assistant agronomique",
                               "en": "AgroBot — Agronomic Assistant"},
    "chatbot_subtitle":       {"fr": "Posez vos questions sur l'analyse en cours",
                               "en": "Ask questions about your current analysis"},
    "chatbot_placeholder":    {"fr": "Posez votre question agronomique…",
                               "en": "Type your agronomic question…"},
    "chatbot_send":           {"fr": "Envoyer", "en": "Send"},
    "chatbot_clear":          {"fr": "Effacer l'historique", "en": "Clear history"},
    "chatbot_export":         {"fr": "Exporter la conversation", "en": "Export conversation"},
    "chatbot_thinking":       {"fr": "Réflexion…", "en": "Thinking…"},
    "chatbot_offline":        {"fr": "Hors-ligne (base locale)", "en": "Offline (local KB)"},
    "chatbot_online":         {"fr": "En ligne", "en": "Online"},
    "chatbot_no_analysis":    {"fr": "Lancez d'abord une analyse pour obtenir des conseils personnalisés.",
                               "en": "Run an analysis first to get personalized advice."},

    #  Paramètres
    "settings_language":      {"fr": "Langue", "en": "Language"},
    "settings_theme":         {"fr": "Thème", "en": "Theme"},
    "settings_api_gemini":    {"fr": "Clé API Gemini", "en": "Gemini API Key"},
    "settings_api_openai":    {"fr": "Clé API OpenAI", "en": "OpenAI API Key"},
    "settings_api_weather":   {"fr": "Clé API OpenWeatherMap", "en": "OpenWeatherMap API Key"},
    "settings_save":          {"fr": "Sauvegarder", "en": "Save"},
    "settings_cancel":        {"fr": "Annuler", "en": "Cancel"},

    # Unités
    "unit_tons_per_ha":       {"fr": "T/ha", "en": "T/ha"},
    "unit_kg_per_ha":         {"fr": "kg/ha", "en": "kg/ha"},
    "unit_hectares":          {"fr": "ha", "en": "ha"},
    "unit_percent":           {"fr": "%", "en": "%"},
    "unit_mm":                {"fr": "mm", "en": "mm"},
    "unit_celsius":           {"fr": "°C", "en": "°C"},
    "unit_kmh":               {"fr": "km/h", "en": "km/h"},

    #  CHAÎNES UI COMPLÈTES — Pages & sections

    # Page Images
    "page_images_title":      {"fr": "Chargement des images", "en": "Image Loading"},
    "page_images_subtitle":   {"fr": "Chargez une image de plante et une image de sol pour l'analyse IA.",
                               "en": "Load a plant image and a soil image for AI analysis."},
    "img_drop_plant":         {"fr": "📷 Image Plante\nGlisser-déposer ou cliquer\n(JPG, PNG, WEBP)",
                               "en": "📷 Plant Image\nDrag & drop or click\n(JPG, PNG, WEBP)"},
    "img_drop_soil":          {"fr": "Image Sol\nGlisser-déposer ou cliquer\n(JPG, PNG, WEBP)",
                               "en": "Soil Image\nDrag & drop or click\n(JPG, PNG, WEBP)"},
    "img_loaded":             {"fr": "✅ Image chargée", "en": "✅ Image loaded"},
    "img_plant_label":        {"fr": "Plante", "en": "Plant"},
    "img_soil_label":         {"fr": "Sol", "en": "Soil"},
    "img_quality_ok":         {"fr": "Qualité image : bonne", "en": "Image quality: good"},
    "img_quality_blurry":     {"fr": "⚠️ Image floue — recadrer ou reprendre", "en": "⚠️ Blurry image — retake or crop"},
    "btn_quick_analyze":      {"fr": "🔍  Analyser automatiquement et passer aux paramètres  →",
                               "en": "🔍  Auto-detect crop & go to parameters"},

    # Page Culture / Crop
    "page_crop_title":        {"fr": "Paramètres de la culture", "en": "Crop Parameters"},
    "page_crop_subtitle":     {"fr": "Renseignez les caractéristiques de votre parcelle.",
                               "en": "Enter your plot characteristics."},
    "field_crop_type":        {"fr": "🌾 Type de culture", "en": "🌾 Crop Type"},
    "field_location":         {"fr": "📍 Localisation (ville)", "en": "📍 Location (city)"},
    "field_area":             {"fr": "📏 Superficie (hectares)", "en": "📏 Area (hectares)"},
    "field_soil_type":        {"fr": "🪨 Type de sol", "en": "🪨 Soil Type"},
    "field_irrigation":       {"fr": "💧 Système d'irrigation", "en": "💧 Irrigation System"},
    "field_fertilization":    {"fr": "🌿 Fertilisation", "en": "🌿 Fertilization"},
    "field_stage":            {"fr": "📅 Stade phénologique", "en": "📅 Growth Stage"},
    "field_variety":          {"fr": "🔬 Variété (facultatif)", "en": "🔬 Variety (optional)"},
    "field_variety_hint":     {"fr": "Optionnel — ex: IRAT 200, DK 8031…", "en": "Optional — e.g. IRAT 200, DK 8031…"},
    "field_ph":               {"fr": "⚗️ pH du sol estimé :", "en": "⚗️ Estimated soil pH:"},
    "ph_scale":               {"fr": "← Acide (4.0)              Neutre (7.0)              Alcalin (9.0) →",
                               "en": "← Acid (4.0)              Neutral (7.0)              Alkaline (9.0) →"},
    "btn_recalc":             {"fr": "🔄  Recalculer la prédiction de rendement",
                               "en": "🔄  Recalculate yield prediction"},
    "btn_recalc_changed":     {"fr": "🔄  Recalculer la prédiction (paramètres modifiés)",
                               "en": "🔄  Recalculate prediction (parameters changed)"},
    "btn_next_weather":       {"fr": "Suivant : Météo  →", "en": "Next: Weather  →"},
    "btn_prev_images":        {"fr": "← Images", "en": "← Images"},
    "btn_prev_weather":       {"fr": "← Météo", "en": "← Weather"},
    "btn_prev_diag":          {"fr": "← Diagnostic", "en": "← Diagnosis"},
    "btn_next_diag":          {"fr": "Diagnostic  →", "en": "Diagnosis  →"},
    "btn_next_treat":         {"fr": "Traitements  →", "en": "Treatments  →"},
    "btn_next_pred":          {"fr": "Prédiction  →", "en": "Prediction  →"},

    # Listes déroulantes culture
    "irr_rain":               {"fr": "Pluviale", "en": "Rainfed"},
    "irr_drip":               {"fr": "Goutte à goutte", "en": "Drip"},
    "irr_sprinkler":          {"fr": "Aspersion", "en": "Sprinkler"},
    "irr_flood":              {"fr": "Submersion", "en": "Flood"},
    "irr_gravity":            {"fr": "Gravitaire", "en": "Gravity"},
    "fer_none":               {"fr": "Aucune", "en": "None"},
    "fer_npk":                {"fr": "Minérale (NPK)", "en": "Mineral (NPK)"},
    "fer_organic":            {"fr": "Organique", "en": "Organic"},
    "fer_mixed":              {"fr": "Mixte", "en": "Mixed"},
    "fer_bio":                {"fr": "Biologique", "en": "Biological"},

    #Page Météo / Weather
    "page_weather_title":     {"fr": "Données météorologiques", "en": "Weather Data"},
    "weather_city_label":     {"fr": "Ville / localisation :", "en": "City / location:"},
    "weather_city_hint":      {"fr": "ex: Douala, Yaoundé, Abidjan…", "en": "e.g. Douala, Yaoundé, Abidjan…"},
    "btn_weather_fetch":      {"fr": "🌦️  Récupérer la météo", "en": "🌦️  Fetch weather"},
    "btn_launch_analysis":    {"fr": "🚀  Lancer l'analyse complète", "en": "🚀  Start Full Analysis"},
    "weather_current":        {"fr": "Météo actuelle", "en": "Current Weather"},
    "weather_forecast_title": {"fr": "Prévisions {n} jours", "en": "{n}-day Forecast"},
    "weather_no_data":        {"fr": "Aucune donnée météo disponible.\nEntrez une ville ci-dessus.",
                               "en": "No weather data available.\nEnter a city above."},
    "weather_agro_stress":    {"fr": "Stress agro-météo", "en": "Agro-weather stress"},
    "weather_offline":        {"fr": "⚠️ Météo indisponible (hors-ligne ou clé manquante)",
                               "en": "⚠️ Weather unavailable (offline or missing key)"},

    # Page Diagnostic
    "page_diag_title":        {"fr": "Rapport de diagnostic complet", "en": "Complete Diagnostic Report"},
    "diag_no_analysis":       {"fr": "ℹ️ Aucune analyse disponible.", "en": "ℹ️ No analysis available."},
    "diag_no_analysis_hint":  {"fr": "Chargez des images puis lancez l'analyse depuis l'onglet Météo.",
                               "en": "Load images then start the analysis from the Weather tab."},
    "diag_cross_title":       {"fr": "Résultat croisé Gemini × OpenAI", "en": "Cross-validated Gemini × OpenAI"},
    "diag_inversion_detected":{"fr": "INVERSION D'IMAGES DÉTECTÉE", "en": "IMAGE INVERSION DETECTED"},
    "diag_inversion_check":   {"fr": "VÉRIFICATION IMAGES RECOMMANDÉE", "en": "IMAGE VERIFICATION RECOMMENDED"},
    "diag_score_label":       {"fr": "Score agronomique global :", "en": "Overall agronomic score:"},
    "diag_plant_section":     {"fr": "🌿 ANALYSE PLANTE", "en": "🌿 PLANT ANALYSIS"},
    "diag_soil_section":      {"fr": "🪨 ANALYSE SOL", "en": "🪨 SOIL ANALYSIS"},
    "diag_pest_section":      {"fr": "🐛 RAVAGEURS", "en": "🐛 PESTS"},
    "diag_recommendations":   {"fr": "💡 RECOMMANDATIONS PRIORITAIRES", "en": "💡 PRIORITY RECOMMENDATIONS"},
    "diag_disease_label":     {"fr": "Diagnostic", "en": "Diagnosis"},
    "diag_crop_detected":     {"fr": "Culture détectée", "en": "Detected crop"},
    "diag_stage_label":       {"fr": "Stade", "en": "Stage"},
    "diag_confidence":        {"fr": "Confiance", "en": "Confidence"},
    "diag_yield_impact":      {"fr": "📉 Impact rendement estimé :", "en": "📉 Estimated yield impact:"},
    "diag_symptoms":          {"fr": "🔍 Symptômes observés :", "en": "🔍 Observed symptoms:"},
    "diag_pheno_notes":       {"fr": "📝 Notes phénologiques :", "en": "📝 Phenological notes:"},
    "diag_alt_diag":          {"fr": "🔄 Diagnostics alternatifs :", "en": "🔄 Alternative diagnoses:"},
    "diag_soil_fields":       {"fr": ["Type de sol","Texture","Matière organique","pH estimé","pH valeur","Drainage","Structure","Couleur"],
                               "en": ["Soil Type","Texture","Organic Matter","Est. pH","pH Value","Drainage","Structure","Color"]},
    "diag_suitable_crops":    {"fr": "🌾 Cultures adaptées :", "en": "🌾 Suitable crops:"},
    "diag_soil_recs":         {"fr": "💡 Recommandations sol :", "en": "💡 Soil recommendations:"},
    "diag_pest_risk":         {"fr": "Risque {level}", "en": "Risk {level}"},
    "diag_pest_heuristic":    {"fr": "🔍 Détection heuristique + analyse IA combinées",
                               "en": "🔍 Heuristic detection + AI analysis combined"},
    "diag_pest_none":         {"fr": "✅ Aucun ravageur suspect détecté sur cette image.",
                               "en": "✅ No suspect pest detected on this image."},
    "diag_pest_count":        {"fr": "⚠️ {n} ravageur(s) suspect(s) :", "en": "⚠️ {n} suspect pest(s):"},
    "diag_pest_urgency":      {"fr": "⏱️ Urgence :", "en": "⏱️ Urgency:"},
    "diag_pest_threshold":    {"fr": "📊 Seuil :", "en": "📊 Threshold:"},
    "diag_pest_signs":        {"fr": "🔍 Signes :", "en": "🔍 Signs:"},
    "diag_pest_priority":     {"fr": "📋 Ravageurs prioritaires pour {crop} :", "en": "📋 Priority pests for {crop}:"},
    "diag_sev_high":          {"fr": "SÉVÈRE", "en": "SEVERE"},
    "diag_sev_medium":        {"fr": "MODÉRÉ", "en": "MODERATE"},
    "diag_sev_low":           {"fr": "LÉGER", "en": "MILD"},

    # Page Traitements / Treatments
    "page_treat_title":       {"fr": "Plan de traitement complet", "en": "Complete Treatment Plan"},
    "treat_urgency_banner":   {"fr": "Traitement immédiat requis — chaque heure compte !",
                               "en": "Immediate treatment required — every hour counts!"},
    "treat_chem":             {"fr": "🧪 Traitement chimique", "en": "🧪 Chemical Treatment"},
    "treat_org":              {"fr": "🌿 Traitement biologique", "en": "🌿 Biological Treatment"},
    "treat_cult":             {"fr": "Pratiques culturales", "en": "Cultural Practices"},
    "treat_soil_title":       {"fr": "Améliorations du sol", "en": "Soil Improvements"},
    "treat_fert_title":       {"fr": "🌿 Plan de fertilisation détaillé", "en": "🌿 Detailed Fertilization Plan"},
    "treat_fert_cols":        {"fr": ["Timing","Produit","Dose","Objectif","Priorité","Note"],
                               "en": ["Timing","Product","Dose","Purpose","Priority","Note"]},
    "treat_calendar_title":   {"fr": "📅 Calendrier de traitement (8 semaines)", "en": "📅 Treatment Calendar (8 weeks)"},
    "treat_cal_cols":         {"fr": ["Sem.","Dates","Action","Détails","Urgence"],
                               "en": ["Wk.","Dates","Action","Details","Urgency"]},
    "treat_no_treat":         {"fr": "✅ Aucun traitement phytosanitaire nécessaire.",
                               "en": "✅ No phytosanitary treatment necessary."},
    "treat_no_data":          {"fr": "Aucune analyse disponible.", "en": "No analysis available."},

    #Page Prédiction / Yield
    "page_pred_title":        {"fr": "Prédiction de rendement", "en": "Yield Prediction"},
    "pred_no_data":           {"fr": "Aucune analyse disponible.", "en": "No analysis available."},
    "pred_current":           {"fr": "Rendement actuel", "en": "Current Yield"},
    "pred_optimized":         {"fr": "Rendement optimisé", "en": "Optimized Yield"},
    "pred_potential":         {"fr": "Potentiel FAO", "en": "FAO Potential"},
    "pred_improvement":       {"fr": "Gap vers potentiel FAO", "en": "Gap to FAO potential"},
    "pred_gain_achievable":   {"fr": "Gain atteignable", "en": "Achievable gain"},
    "pred_total_prod":        {"fr": "Production totale sur {ha} ha", "en": "Total production on {ha} ha"},
    "pred_current_prod":      {"fr": "Actuelle : {val} T", "en": "Current: {val} T"},
    "pred_opt_prod":          {"fr": "Optimisée : {val} T", "en": "Optimized: {val} T"},
    "pred_ci":                {"fr": "Intervalle de confiance : [{lo} — {hi}] T/ha (±{pct}%)",
                               "en": "Confidence interval: [{lo} — {hi}] T/ha (±{pct}%)"},
    "pred_fao_ref":           {"fr": "📊 Référence FAO", "en": "📊 FAO Reference"},
    "pred_fao_base":          {"fr": "Rendement de base FAO", "en": "FAO Baseline Yield"},
    "pred_fao_potential":     {"fr": "Potentiel FAO", "en": "FAO Potential"},
    "pred_fao_gap":           {"fr": "Écart actuel/potentiel", "en": "Current/potential gap"},
    "pred_fao_source":        {"fr": "Source", "en": "Source"},
    "pred_losses_title":      {"fr": "📉 Pertes par facteur (T/ha)", "en": "📉 Losses by factor (T/ha)"},
    "pred_loss_disease":      {"fr": "Maladie", "en": "Disease"},
    "pred_loss_soil":         {"fr": "Sol", "en": "Soil"},
    "pred_loss_ph":           {"fr": "pH", "en": "pH"},
    "pred_loss_irr":          {"fr": "Irrigation", "en": "Irrigation"},
    "pred_loss_fer":          {"fr": "Fertilisation", "en": "Fertilization"},
    "pred_loss_weather":      {"fr": "Météo", "en": "Weather"},
    "pred_key_factors":       {"fr": "🎯 Facteurs clés", "en": "🎯 Key factors"},
    "pred_recs_title":        {"fr": "💡 Recommandations rendement", "en": "💡 Yield Recommendations"},
    "pred_score_label":       {"fr": "Score agronomique", "en": "Agronomic Score"},
    "pred_gain_label":        {"fr": "📈 Gain potentiel :", "en": "📈 Potential gain:"},

    # Page Suivi / Follow-up
    "page_suivi_title":       {"fr": "Plan de suivi 8 semaines", "en": "8-week Follow-up Plan"},
    "suivi_no_data":          {"fr": "Aucune analyse disponible.", "en": "No analysis available."},
    "suivi_week":             {"fr": "Semaine {n}", "en": "Week {n}"},
    "suivi_tasks":            {"fr": "Tâches", "en": "Tasks"},
    "suivi_monitoring":       {"fr": "Indicateurs de suivi", "en": "Monitoring indicators"},
    "suivi_agro_ind":         {"fr": "Indicateurs agro", "en": "Agro indicators"},
    "suivi_export_pdf":       {"fr": "💾 Exporter PDF", "en": "💾 Export PDF"},
    "suivi_export_csv":       {"fr": "📊 Exporter CSV", "en": "📊 Export CSV"},

    # Settings page
    "settings_title":         {"fr": "Paramètres d'apparence", "en": "Appearance Settings"},
    "settings_realtime":      {"fr": "Modifications appliquées en temps réel.",
                               "en": "Changes applied in real time."},
    "settings_lang_block":    {"fr": "🌐  Langue / Language", "en": "🌐  Language / Langue"},
    "settings_lang_hint":     {"fr": "FR : interface complète en français — EN : full English interface",
                               "en": "FR: full French interface — EN: full English interface"},
    "settings_theme_block":   {"fr": "🎨  Thème de couleurs", "en": "🎨  Color Theme"},
    "settings_text_block":    {"fr": "Taille du texte", "en": "Text Size"},
    "settings_sidebar_block": {"fr": "↔️  Largeur du menu latéral", "en": "↔️  Sidebar Width"},
    "settings_accent_block":  {"fr": "Couleur d'accentuation", "en": "Accent Color"},
    "settings_ai_block":      {"fr": "🤖  Configuration IA", "en": "🤖  AI Configuration"},
    "settings_ai_status":     {"fr": "Fournisseur : {prov}  |  Modèle : {model}  |  {status}",
                               "en": "Provider: {prov}  |  Model: {model}  |  {status}"},
    "settings_ai_cross_active":{"fr": "✅ Croisement Gemini×OpenAI actif", "en": "✅ Gemini×OpenAI cross-validation active"},
    "settings_ai_simple":     {"fr": "ℹ️ Mode simple (une seule clé)", "en": "ℹ️ Simple mode (single key)"},
    "settings_ai_cross_hint": {"fr": "Pour activer le croisement : ajoutez GEMINI_API_KEY ET OPENAI_API_KEY dans .env",
                               "en": "To enable cross-validation: add GEMINI_API_KEY AND OPENAI_API_KEY in .env"},
    "settings_csv_block":     {"fr": "💾  Modèles locaux — Chemins CSV d'entraînement",
                               "en": "💾  Local Models — Training CSV Paths"},
    "settings_ai_available":  {"fr": "✅ Disponible", "en": "✅ Available"},
    "settings_ai_unavailable":{"fr": "❌ Non configuré", "en": "❌ Not configured"},
    "settings_reset":         {"fr": "↺  Réinitialiser tous les paramètres", "en": "↺  Reset all settings"},
    "settings_train_btn":     {"fr": "⚙️  Entraîner les modèles locaux (hors ligne)",
                               "en": "⚙️  Train local models (offline)"},
    "settings_train_tooltip": {"fr": "Entraîne les modèles ML RandomForest depuis les CSV configurés.",
                               "en": "Trains ML RandomForest models from configured CSV files."},
    "settings_save_paths":    {"fr": "💾  Enregistrer les chemins", "en": "💾  Save paths"},
    "settings_model_status":  {"fr": "État : Plantes — {plant}  |  Sol — {soil}",
                               "en": "Status: Plant — {plant}  |  Soil — {soil}"},
    "settings_model_loaded":  {"fr": "✅ Modèle chargé", "en": "✅ Model loaded"},
    "settings_model_heuristic":{"fr": "Heuristiques uniquement", "en": "Heuristics only"},

    # Cross-validation banners
    "cross_only_gemini":      {"fr": "Mode simple Gemini (OpenAI indisponible)",
                               "en": "Simple Gemini mode (OpenAI unavailable)"},
    "cross_only_openai":      {"fr": "Mode simple OpenAI (Gemini indisponible)",
                               "en": "Simple OpenAI mode (Gemini unavailable)"},
    "cross_both_failed":      {"fr": "Les deux modèles ont échoué", "en": "Both models failed"},
    "cross_coherence_ok":     {"fr": "✅ Croisement Gemini×OpenAI — Cohérence {pct}%",
                               "en": "✅ Gemini×OpenAI cross-validation — Coherence {pct}%"},
    "cross_coherence_warn":   {"fr": "⚠️ Croisement Gemini×OpenAI — Cohérence modérée {pct}% (désaccords résolus)",
                               "en": "⚠️ Gemini×OpenAI cross-validation — Moderate coherence {pct}% (disagreements resolved)"},

    #  Analyse en cours / loading
    "analysis_running":       {"fr": "⏳ Analyse IA en cours…", "en": "⏳ AI analysis in progress…"},
    "analysis_local":         {"fr": "⏳ Analyse locale en cours…", "en": "⏳ Local analysis in progress…"},
    "analysis_done":          {"fr": "✅ Analyse terminée", "en": "✅ Analysis complete"},
    "analysis_error":         {"fr": "❌ Erreur d'analyse", "en": "❌ Analysis error"},
    "analysis_no_images":     {"fr": "⚠️ Veuillez charger les deux images avant l'analyse.",
                               "en": "⚠️ Please load both images before analysis."},
    "training_done":          {"fr": "✅ Entraînement terminé", "en": "✅ Training complete"},
    "training_error":         {"fr": "❌ Erreur d'entraînement", "en": "❌ Training error"},
    "training_no_data":       {"fr": "⚠️ Aucun CSV configuré.", "en": "⚠️ No CSV configured."},

    # Export
    "export_pdf_success":     {"fr": "PDF enregistré :\n{path}", "en": "PDF saved:\n{path}"},
    "export_csv_success":     {"fr": "CSV :\n{path}", "en": "CSV:\n{path}"},
    "export_no_analysis":     {"fr": "Lancez d'abord une analyse.", "en": "Run an analysis first."},
    "export_missing_lib":     {"fr": "pip install reportlab", "en": "pip install reportlab"},

    # Clés UI manquantes
    "lbl_backend":            {"fr": "Backend :", "en": "Backend:"},
    "lbl_mode":               {"fr": "Mode :", "en": "Mode:"},
    "lbl_loading":            {"fr": "⏳  Chargement…", "en": "⏳  Loading…"},
    "lbl_local_accuracy":     {"fr": "🤖 Précision IA locale", "en": "🤖 Local AI Accuracy"},
    "lbl_preview":            {"fr": "Aperçu :", "en": "Preview:"},
    "btn_aide":               {"fr": "❓  Aide", "en": "❓  Help"},
    "img_click_drop":         {"fr": "Cliquer ou glisser-déposer", "en": "Click or drag & drop"},
    "pred_progress_label":    {"fr": "Progression vers l'optimum :", "en": "Progress toward optimum:"},
    "pred_losses_detail":     {"fr": "📉 ANALYSE DÉTAILLÉE DES PERTES", "en": "📉 DETAILED LOSS ANALYSIS"},
    "pred_scenarios":         {"fr": "📊 COMPARAISON DES SCÉNARIOS", "en": "📊 SCENARIO COMPARISON"},
    "pred_levers":            {"fr": "LEVIERS D'AMÉLIORATION", "en": "IMPROVEMENT LEVERS"},
    "pred_recs_section":      {"fr": "💡 RECOMMANDATIONS RENDEMENT", "en": "💡 YIELD RECOMMENDATIONS"},
    "treat_calendar_intvn":   {"fr": "📅 CALENDRIER D'INTERVENTION", "en": "📅 INTERVENTION CALENDAR"},
    "treat_fert_custom":      {"fr": "🌱 Plan de fertilisation personnalisé", "en": "🌱 Personalized Fertilization Plan"},
    "suivi_situation":        {"fr": "🌿 RÉSUMÉ DE SITUATION", "en": "🌿 SITUATION SUMMARY"},
    "suivi_planning":         {"fr": "📋 PLANNING HEBDOMADAIRE DÉTAILLÉ", "en": "📋 DETAILED WEEKLY PLAN"},
    "suivi_indicators":       {"fr": "📊 INDICATEURS À SURVEILLER", "en": "📊 MONITORING INDICATORS"},
    "suivi_lbl_culture":      {"fr": "🌾 Culture", "en": "🌾 Crop"},
    "suivi_lbl_stade":        {"fr": "📅 Stade", "en": "📅 Stage"},
    "suivi_lbl_diagnostic":   {"fr": "🦠 Diagnostic", "en": "🦠 Diagnosis"},
    "suivi_lbl_sol":          {"fr": "🪨 Sol", "en": "🪨 Soil"},
    "suivi_lbl_rendement":    {"fr": "📈 Rendement", "en": "📈 Yield"},
    "suivi_lbl_objectif":     {"fr": "🎯 Objectif", "en": "🎯 Target"},

    # Navigation sidebar
    "nav_images":             {"fr": "Images",      "en": "Images"},
    "nav_culture":            {"fr": "Culture",     "en": "Crops"},
    "nav_meteo":              {"fr": "Météo",       "en": "Weather"},
    "nav_diagnostic":         {"fr": "Diagnostic",  "en": "Diagnosis"},
    "nav_traitements":        {"fr": "Traitements", "en": "Treatments"},
    "nav_prediction":         {"fr": "Prédiction",  "en": "Prediction"},
    "nav_suivi":              {"fr": "Suivi",        "en": "Follow-up"},
    "nav_reglages":           {"fr": "Réglages",    "en": "Settings"},
    "nav_tip_images":         {"fr": "Charger les images plante et sol",     "en": "Load plant and soil images"},
    "nav_tip_culture":        {"fr": "Paramètres agronomiques",               "en": "Agronomic parameters"},
    "nav_tip_meteo":          {"fr": "Données météorologiques",               "en": "Weather data"},
    "nav_tip_diagnostic":     {"fr": "Résultats de l'analyse IA",             "en": "AI analysis results"},
    "nav_tip_traitements":    {"fr": "Plan de traitement complet",             "en": "Complete treatment plan"},
    "nav_tip_prediction":     {"fr": "Prédiction de rendement",               "en": "Yield prediction"},
    "nav_tip_suivi":          {"fr": "Plan de suivi hebdomadaire réel",        "en": "Weekly follow-up plan"},
    "nav_tip_reglages":       {"fr": "Apparence et configuration",             "en": "Appearance and configuration"},

    # Connexion internet / backend
    "conn_checking":          {"fr": "Vérification…",           "en": "Checking…"},
    "conn_online":            {"fr": "✅  Connecté à Internet",  "en": "✅  Connected to Internet"},
    "conn_offline":           {"fr": "❌  Hors ligne — mode local activé", "en": "❌  Offline — local mode active"},
    "lbl_provider":           {"fr": "Fournisseur : {prov}  |  Modèle : {model}  |  {status}",
                               "en": "Provider: {prov}  |  Model: {model}  |  {status}"},
    "mode_online_active":     {"fr": "🌐 Mode IA en ligne — {prov} ({model}) — Le bouton va lancer l'analyse IA.",
                               "en": "🌐 Online AI mode — {prov} ({model}) — Button will launch AI analysis."},
    "mode_online_no_key":     {"fr": "⚠️ Connecté mais aucune clé IA configurée — le bouton lancera l'analyse locale.",
                               "en": "⚠️ Connected but no AI key configured — button will run local analysis."},
    "mode_offline_ready":     {"fr": "💾 Mode hors-ligne — Modèles ML prêts. Le bouton va analyser directement.",
                               "en": "💾 Offline mode — ML models ready. Button will analyze directly."},
    "mode_offline_train":     {"fr": "💾 Mode hors-ligne — Le bouton va entraîner les modèles ML depuis les CSV puis analyser automatiquement.",
                               "en": "💾 Offline mode — Button will train ML models from CSV files then analyze automatically."},

    # Messages d'analyse
    "analysis_provider":      {"fr": "🌐 Analyse {prov}…",        "en": "🌐 Analyzing with {prov}…"},
    "analysis_local_ml":      {"fr": "💾 Analyse locale (modèles ML)…",  "en": "💾 Local analysis (ML models)…"},
    "analysis_training_first":{"fr": "⚙️ Entraînement des modèles locaux en cours…", "en": "⚙️ Training local models…"},
    "analysis_heuristic":     {"fr": "⚠️ Analyse heuristique (sans modèle ML)", "en": "⚠️ Heuristic analysis (no ML model)"},
    "analysis_heuristic_local":{"fr": "⚠️ Analyse heuristique locale", "en": "⚠️ Local heuristic analysis"},
    "analysis_cross_ok":      {"fr": "✅ Analyse croisée — cohérence {pct}% — {model}", "en": "✅ Cross-validated — coherence {pct}% — {model}"},
    "analysis_fallback_local":{"fr": "⚠️ Analyse en ligne échouée — bascule vers analyse locale…", "en": "⚠️ Online analysis failed — switching to local analysis…"},
    "analysis_invalid_result":{"fr": "Résultat d'analyse invalide",  "en": "Invalid analysis result"},
    "analysis_invalid_local": {"fr": "Résultat local invalide",       "en": "Invalid local result"},
    "analysis_autodetect_ok": {"fr": "✅ Auto-détection ({src}) — {n_fields} champ(s) détectés",
                               "en": "✅ Auto-detected ({src}) — {n_fields} field(s) filled"},
    "analysis_auto_failed":   {"fr": "⚠️ Analyse auto échouée — remplissez manuellement",
                               "en": "⚠️ Auto-detection failed — fill in manually"},
    "analysis_train_then_go": {"fr": "Entraîne les modèles puis lance l'analyse locale.",
                               "en": "Trains models then launches local analysis."},
    "analysis_go_direct":     {"fr": "Lance l'analyse locale directement (modèles déjà prêts).",
                               "en": "Launches local analysis directly (models already ready)."},

    #Entraînement
    "train_preparing":        {"fr": "⏳ Entraînement des modèles locaux...", "en": "⏳ Training local models..."},
    "train_success_title":    {"fr": "✅ Entraînement réussi", "en": "✅ Training successful"},
    "train_failed_title":     {"fr": "⚠️ Entraînement échoué",  "en": "⚠️ Training failed"},
    "train_done_label":       {"fr": "Entraînement local terminé", "en": "Local training complete"},
    "train_error_label":      {"fr": "❌ Erreur : {msg}",  "en": "❌ Error: {msg}"},
    "train_error_full":       {"fr": "❌ Erreur entraînement : {msg}", "en": "❌ Training error: {msg}"},
    "train_fallback_warn":    {"fr": "⚠️ Entraînement échoué — analyse heuristique utilisée.\n",
                               "en": "⚠️ Training failed — heuristic analysis used.\n"},
    "train_heuristic_warn":   {"fr": "⚠️ Entraînement : {msg} — heuristiques utilisées",
                               "en": "⚠️ Training: {msg} — heuristics used"},
    "train_no_csv_msg":       {"fr": "Allez dans Réglages → Modèles locaux pour configurer vos fichiers CSV.",
                               "en": "Go to Settings → Local Models to configure your dataset files."},
    "train_missing_files":    {"fr": "\n\nVérifiez les chemins dans Réglages.",
                               "en": "\n\nCheck the paths in Settings."},
    "train_running_label":    {"fr": "modèles locaux", "en": "local models"},

    #Images
    "img_lbl_plant":          {"fr": "Plante : {name}",  "en": "Plant: {name}"},
    "img_lbl_soil":           {"fr": "Sol : {name}",     "en": "Soil: {name}"},
    "img_missing_title":      {"fr": "Images manquantes", "en": "Missing images"},
    "img_missing_msg":        {"fr": "Chargez une image de PLANTE 🌿 (gauche) et une image de SOL 🪨 (droite).",
                               "en": "Load a PLANT 🌿 image (left) and a SOIL 🪨 image (right)."},
    "img_missing_msg2":       {"fr": "Chargez une image de PLANTE 🌿 et de SOL 🪨 (onglet « Images »).",
                               "en": "Load a PLANT 🌿 and SOIL 🪨 image (Images tab)."},
    "img_invalid_title":      {"fr": "⛔ Images invalides", "en": "⛔ Invalid images"},
    "img_invalid_blocked":    {"fr": "\n\nL'analyse est bloquée jusqu'à ce que vous chargiez les bonnes images.\n",
                               "en": "\n\nAnalysis is blocked until you load the correct images.\n"},
    "img_invalid_msg2":       {"fr": "Deux images du même type détectées.\n",
                               "en": "Two images of the same type detected.\n"},
    "img_invalid_fix":        {"fr": "Retournez à l'onglet Images pour corriger avant de lancer l'analyse.",
                               "en": "Go back to the Images tab to fix this before running the analysis."},
    "img_dialog_filter":      {"fr": "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
                               "en": "Images (*.png *.jpg *.jpeg *.bmp *.webp)"},
    "img_inversion_warn":     {"fr": "⚠️ Vérification des images requise", "en": "⚠️ Image verification required"},
    "img_inversion_msg":      {"fr": "L'analyse a été effectuée mais les résultats peuvent être erronés si les images étaient inversées. Souhaitez-vous continuer vers les résultats ?",
                               "en": "Analysis complete but results may be inaccurate if images were swapped. Do you want to proceed to results?"},
    "img_inversion_ai":       {"fr": "L'IA a détecté une possible inversion des images.\n{note}\n\n",
                               "en": "AI detected a possible image swap.\n{note}\n\n"},
    "img_inversion_check":    {"fr": "Vérifiez l'onglet Images avant de continuer.",
                               "en": "Check the Images tab before continuing."},
    "img_two_plants_err":     {"fr": "🚫 ERREUR — Deux images de PLANTE détectées !\n",
                               "en": "🚫 ERROR — Two PLANT images detected!\n"},
    "img_two_plants_slot_p":  {"fr": "  Slot Plante  : {pct}% plante ",
                               "en": "  Plant slot  : {pct}% plant "},
    "img_two_plants_slot_s":  {"fr": "  Slot Sol     : {pct}% plante — attendu : SOL\n\n",
                               "en": "  Soil slot   : {pct}% plant — expected: SOIL\n\n"},
    "img_two_plants_fix":     {"fr": "➜ Remplacez l'image du slot SOL (droite) par une vraie photo de sol/terre.",
                               "en": "➜ Replace the SOIL slot image (right) with a real soil/ground photo."},
    "img_two_soils_err":      {"fr": "🚫 ERREUR — Deux images de SOL détectées !\n",
                               "en": "🚫 ERROR — Two SOIL images detected!\n"},
    "img_two_soils_slot_p":   {"fr": "  Slot Plante  : {pct}% sol — attendu : PLANTE\n",
                               "en": "  Plant slot  : {pct}% soil — expected: PLANT\n"},
    "img_two_soils_slot_s":   {"fr": "  Slot Sol     : {pct}% sol ",
                               "en": "  Soil slot   : {pct}% soil "},
    "img_two_soils_fix":      {"fr": "➜ Remplacez l'image du slot PLANTE (gauche) par une vraie photo de plante/feuille.",
                               "en": "➜ Replace the PLANT slot image (left) with a real plant/leaf photo."},
    "img_inversion_probable": {"fr": "⚠️ INVERSION probable — l'image de gauche ressemble à du SOL ",
                               "en": "⚠️ Probable SWAP — left image looks like SOIL "},
    "img_inversion_right":    {"fr": "({pct}%) et celle de droite à une PLANTE ",
                               "en": "({pct}%) and right image looks like a PLANT "},
    "img_inversion_tip":      {"fr": "➜ Vérifiez l'ordre : Gauche = Plante, Droite = Sol.",
                               "en": "➜ Check order: Left = Plant, Right = Soil."},

    # Météo
    "weather_enter_city":     {"fr": "☁️  Entrez une ville et cliquez « Récupérer »\n\n",
                               "en": "☁️  Enter a city and click « Fetch »\n\n"},
    "weather_missing_key":    {"fr": "Clé API manquante", "en": "Missing API key"},
    "weather_loading":        {"fr": "⏳ Météo : {city}…",  "en": "⏳ Weather: {city}…"},
    "weather_loaded_ok":      {"fr": "✅  Météo : {city}",   "en": "✅  Weather: {city}"},
    "weather_error_msg":      {"fr": "Erreur météo : {msg}", "en": "Weather error: {msg}"},
    "weather_forecast_n":     {"fr": "📅  Prévisions {n} jours", "en": "📅  {n}-day Forecast"},
    "weather_pressure_lbl":   {"fr": "Pression", "en": "Pressure"},

    # Local AI accuracy labels
    "ai_plant_model_ok":      {"fr": "🌿 Plantes — modèle chargé (précision CV non calculée)",
                               "en": "🌿 Plant — model loaded (CV accuracy not computed)"},
    "ai_plant_heuristic":     {"fr": "🌿 Plantes — mode heuristique colorimétrique",
                               "en": "🌿 Plant — colorimetric heuristic mode"},
    "ai_soil_model_ok":       {"fr": "🪨 Sol — modèle chargé (précision CV non calculée)",
                               "en": "🪨 Soil — model loaded (CV accuracy not computed)"},
    "ai_soil_heuristic":      {"fr": "🪨 Sol — mode heuristique colorimétrique",
                               "en": "🪨 Soil — colorimetric heuristic mode"},

    # Diagnostic page
    "diag_confidence_pct":    {"fr": "Confiance {pct}%",  "en": "Confidence {pct}%"},
    "diag_risk_level":        {"fr": "Risque {level}",    "en": "Risk {level}"},
    "diag_pest_priority_crop":{"fr": "📋 Ravageurs prioritaires pour {crop} :",
                               "en": "📋 Priority pests for {crop}:"},
    "diag_severity_high":     {"fr": "SÉVÈRE",   "en": "SEVERE"},
    "diag_severity_medium":   {"fr": "MODÉRÉ",   "en": "MODERATE"},
    "diag_severity_low":      {"fr": "LÉGER",    "en": "MILD"},
    "diag_conseille":         {"fr": "conseillé", "en": "advised"},
    "diag_elevee":            {"fr": "élevée",    "en": "high"},

    #Traitements page
    "treat_soil_sandy":       {"fr": "Sableux",   "en": "Sandy"},
    "treat_soil_laterite":    {"fr": "Latérite",  "en": "Laterite"},

    #Prédiction page
    "pred_no_params_msg":     {"fr": "La culture ou les paramètres nécessaires n'ont pas encore été définis. Vérifiez l'onglet 'Images / Paramètres' puis cliquez sur 'Recalculer'.",
                               "en": "Crop or required parameters not yet defined. Check the 'Images / Parameters' tab then click 'Recalculate'."},
    "pred_recalc_ok":         {"fr": "✅ Prédiction recalculée avec les paramètres actuels",
                               "en": "✅ Prediction recalculated with current parameters"},
    "pred_recalc_err":        {"fr": "❌ Erreur recalcul : {e}", "en": "❌ Recalculation error: {e}"},
    "pred_invalid_title":     {"fr": "Résultat invalide", "en": "Invalid result"},

    # Suivi page
    "suivi_photo_doc":        {"fr": "📸 Documentation photographique de l'état initial",
                               "en": "📸 Photographic documentation of initial state"},
    "suivi_growth_measure":   {"fr": "📊 Relevé de croissance (hauteur, densité)",
                               "en": "📊 Growth measurement (height, density)"},
    "suivi_week_range":       {"fr": "Semaine {n} ({start}→{end}) : {title}",
                               "en": "Week {n} ({start}→{end}): {title}"},

    # Settings page
    "settings_lang_fr":       {"fr": "Français", "en": "French"},
    "settings_theme_ocean":   {"fr": "🌊 Océan",     "en": "🌊 Ocean"},
    "settings_theme_forest":  {"fr": "Vert forêt",   "en": "Forest Green"},
    "settings_theme_default": {"fr": "↺ Défaut",     "en": "↺ Default"},
    "settings_loading":       {"fr": "Mode IA en cours de chargement", "en": "AI mode loading"},
    "settings_model_loaded2": {"fr": "✅ Modèle chargé", "en": "✅ Model loaded"},
    "settings_model_status2": {"fr": "État : Plantes — {plant}  |  Sol — {soil}",
                               "en": "Status: Plant — {plant}  |  Soil — {soil}"},
    "settings_csv_desc":      {"fr": "Configurez vos datasets d'entraînement pour le mode hors-ligne.\n"
                                     "📂 Formats supportés : CSV, TSV, XLSX, JSON, JSONL, Parquet, ImageFolder\n"
                                     "📋 Structure CSV attendue : colonne 'label'/'disease'/'soil_type' + colonne 'image_path' (optionnel)\n"
                                     "🖼️  ImageFolder : un sous-dossier par classe (ex: malade/, sain/, latérite/, …)\n"
                                     "🔍 Le dialogue de sélection de colonnes s'ouvre automatiquement si nécessaire.\n",
                               "en": "Configure your training datasets for offline mode.\n"
                                     "📂 Supported formats: CSV, TSV, XLSX, JSON, JSONL, Parquet, ImageFolder\n"
                                     "📋 Expected CSV structure: 'label'/'disease'/'soil_type' column + 'image_path' column (optional)\n"
                                     "🖼️  ImageFolder: one subfolder per class (e.g. diseased/, healthy/, laterite/, …)\n"
                                     "🔍 Column selection dialog opens automatically if needed.\n"},
    "settings_train_offline": {"fr": "⚙️  Entraîner les modèles locaux (hors ligne)",
                               "en": "⚙️  Train local models (offline)"},
    "settings_train_tooltip2":{"fr": "Requis pour l'analyse hors-ligne. Durée : 30s à 2min selon la taille des données.",
                               "en": "Required for offline analysis. Duration: 30s to 2min depending on data size."},
    "settings_paths_saved":   {"fr": "💾 Chemins enregistrés", "en": "💾 Paths saved"},
    "settings_paths_title":   {"fr": "Chemins CSV enregistrés", "en": "CSV paths saved"},

    # CSV/Dataset dialog
    "csv_dialog_filter_all":  {"fr": "Tous les datasets (*.csv *.tsv *.txt *.xlsx *.xls *.json *.jsonl *.parquet);;",
                               "en": "All datasets (*.csv *.tsv *.txt *.xlsx *.xls *.json *.jsonl *.parquet);;"},
    "csv_dialog_filter_any":  {"fr": "Tous les fichiers (*)", "en": "All files (*)"},
    "csv_error_title":        {"fr": "Erreur CSV", "en": "CSV Error"},
    "csv_col_image_lbl":      {"fr": "🖼️  Colonne IMAGE (chemins vers images, laisser vide si CSV numérique)",
                               "en": "🖼️  IMAGE column (paths to images, leave empty if numeric CSV)"},
    "csv_col_none":           {"fr": "(aucune — dataset numérique/catégoriel)",
                               "en": "(none — numeric/categorical dataset)"},
    "csv_folder_lbl":         {"fr": "📁  Dossier des images (si chemin relatif dans CSV)",
                               "en": "📁  Images folder (if relative paths in CSV)"},
    "csv_folder_browse_tip":  {"fr": "Permet de sélectionner un dossier ImageFolder ou un dossier d'images.",
                               "en": "Select an ImageFolder or images folder."},
    "csv_folder_dialog":      {"fr": "Choisir le dossier des images", "en": "Select images folder"},

    # Export / PDF
    "export_pdf_saved":       {"fr": "PDF enregistré :\n{path}",  "en": "PDF saved:\n{path}"},
    "export_no_analysis2":    {"fr": "Lancez d'abord une analyse.", "en": "Run an analysis first."},
    "export_error_title":     {"fr": "Erreur", "en": "Error"},
    "export_no_analysis_title":{"fr": "Aucune analyse", "en": "No analysis"},
    "export_coherence":       {"fr": "Cohérence", "en": "Coherence"},

    # Rapport / status bar
    "report_ref":             {"fr": "Référence : {ref}",   "en": "Reference: {ref}"},
    "report_culture_area":    {"fr": "Culture : {crop} — Superficie : {area} ha",
                               "en": "Crop: {crop} — Area: {area} ha"},
    "report_cross_coherence": {"fr": "✅ Résultat croisé Gemini × OpenAI — Cohérence {pct}%",
                               "en": "✅ Cross-validated Gemini × OpenAI — Coherence {pct}%"},
    "report_disease":         {"fr": "Maladie : {d}",   "en": "Disease: {d}"},
    "report_severity":        {"fr": "Sévérité : {s}",  "en": "Severity: {s}"},
    "report_confidence":      {"fr": "Confiance : {c}", "en": "Confidence: {c}"},
    "report_crop_detected":   {"fr": "Culture détectée : {c}", "en": "Detected crop: {c}"},
    "report_growth_stage":    {"fr": "Stade phénologique : {s}", "en": "Growth stage: {s}"},
    "report_symptoms":        {"fr": "Symptômes observés :", "en": "Observed symptoms:"},
    "report_organic_matter":  {"fr": "Matière organique : {v}", "en": "Organic matter: {v}"},
    "report_yield_current":   {"fr": "Rendement actuel : {v} T/ha",    "en": "Current yield: {v} T/ha"},
    "report_yield_opt":       {"fr": "Rendement optimisé : {v} T/ha",  "en": "Optimized yield: {v} T/ha"},
    "report_yield_potential": {"fr": "Gap vers potentiel FAO : {v}% restant", "en": "Gap to FAO potential: {v}% remaining"},
    "report_ready":           {"fr": "Prêt", "en": "Ready"},
    "report_images_status":   {"fr": "Images : {status}", "en": "Images: {status}"},
    "report_soil_status":     {"fr": "Sol : {status}", "en": "Soil: {status}"},

    # ── Auto-fill culture / stages ─────────────────────────────────────────────
    "autofill_no_match":      {"fr": "ℹ️ Culture détectée '{crop}' — pas de correspondance dans la liste",
                               "en": "ℹ️ Detected crop '{crop}' — no match found in list"},
    "autofill_no_fields":     {"fr": "ℹ️ Aucun champ auto-rempli — vérifiez la détection ou remplissez manuellement",
                               "en": "ℹ️ No fields auto-filled — check detection or fill manually"},
    "autofill_error":         {"fr": "⚠️ Erreur auto-fill : {e}", "en": "⚠️ Auto-fill error: {e}"},
    "autofill_unknown":       {"fr": "non déterminé", "en": "undetermined"},
    "crop_default":           {"fr": "Maïs",               "en": "Maize"},
    "severity_default":       {"fr": "Aucune",             "en": "None"},
    "stage_default":          {"fr": "Croissance végétative", "en": "Vegetative Growth"},

    # ── Stage mapping keywords ────────────────────────────────────────────────
    "stage_kw_germination":   {"fr": "Germination",     "en": "Germination"},
    "stage_kw_levee":         {"fr": "levée",           "en": "emergence"},
    "stage_kw_vegetative":    {"fr": "végétatif",       "en": "vegetative"},
    "stage_kw_flowering":     {"fr": "anthèse",         "en": "anthesis"},
    "stage_kw_maturity":      {"fr": "maturité",        "en": "maturity"},
    "stage_kw_harvest":       {"fr": "récolte",         "en": "harvest"},

    # ── Fertilization plan (treatment page strings) ────────────────────────────
    "fert_soil_sandy_lat":    {"fr": "Sableux ou Latérite", "en": "Sandy or Laterite"},
    "fert_priority_high":     {"fr": "élevée",  "en": "high"},
    # ── Batch page (ajouts v4.2) ──────────────────────────────────────────────
    "batch_scan_folder":      {"fr": "📂  Scanner le dossier",       "en": "📂  Scan folder"},
    "batch_load_csv":         {"fr": "📋  Charger CSV",              "en": "📋  Load CSV"},
    "batch_scan_lbl":         {"fr": "Dossier à analyser :",         "en": "Folder to analyze:"},
    "batch_browse_lbl":       {"fr": "Ou charger un CSV manifest :", "en": "Or load a CSV manifest:"},
    "batch_crop_lbl":         {"fr": "Culture par défaut :",         "en": "Default crop:"},
    "batch_scan_btn":         {"fr": "🔍  Scanner",                  "en": "🔍  Scan"},
    "batch_no_jobs":          {"fr": "Aucune paire trouvée.",        "en": "No pairs found."},
    "batch_jobs_found":       {"fr": "{n} paire(s) trouvée(s) — prêtes à analyser.", "en": "{n} pair(s) found — ready to analyze."},
    "batch_running":          {"fr": "⏳ Analyse en lot en cours…",  "en": "⏳ Batch analysis running…"},
    "batch_result_lbl":       {"fr": "Résultats :",                  "en": "Results:"},
    "batch_total":            {"fr": "Total : {n}",                  "en": "Total: {n}"},
    "batch_success":          {"fr": "Réussis : {n}",                "en": "Succeeded: {n}"},
    "batch_diseased":         {"fr": "Malades : {n}",                "en": "Diseased: {n}"},
    "batch_avg_yield":        {"fr": "Rendement moyen : {v} T/ha",   "en": "Average yield: {v} T/ha"},

    # ── Prediction page (ajouts v4.2) ─────────────────────────────────────────
    "pred_loss_irr":          {"fr": "Irrigation",   "en": "Irrigation"},
    "pred_loss_fer":          {"fr": "Fertilisation","en": "Fertilization"},

    # ── Suivi calendar keys ───────────────────────────────────────────────────
    "cal_emergency":          {"fr": "Traitement d'urgence",         "en": "Emergency treatment"},
    "cal_treatment":          {"fr": "traitement",                   "en": "treatment"},
    "cal_organic":            {"fr": "Renforcement biologique",      "en": "Biological reinforcement"},
    "cal_1st_treat":          {"fr": "Évaluation 1er traitement",    "en": "1st treatment evaluation"},
    "cal_irr_adj":            {"fr": "Ajustement irrigation",        "en": "Irrigation adjustment"},
    "cal_photodoc":           {"fr": "Documentation photographique", "en": "Photo documentation"},
    "cal_midseason":          {"fr": "Bilan mi-saison",              "en": "Mid-season assessment"},
    "cal_organic2":           {"fr": "Amendement organique",         "en": "Organic amendment"},

    # ── Suivi indicators ──────────────────────────────────────────────────────
    "ind_soil_moisture":      {"fr": "Humidité sol",                 "en": "Soil moisture"},
    "ind_moisture_tip":       {"fr": "Chaque 3 jours",               "en": "Every 3 days"},
    "ind_growth":             {"fr": "Croissance",                   "en": "Growth"},
    "ind_growth_tip":         {"fr": "Hauteur plante / semaine",     "en": "Plant height / week"},

    # ── Various missing keys ──────────────────────────────────────────────────
    "cross_active":           {"fr": "🔀 Croisement actif",            "en": "🔀 Cross-validation active"},
    "btn_prev_crop":          {"fr": "← Culture",                    "en": "← Crops"},
    "btn_launch_full":        {"fr": "Lancer l'analyse complète",    "en": "Start Full Analysis"},
    "error_analyze_failed":   {"fr": "Analyse échouée",              "en": "Analysis failed"},



# ── v4.5 patch ──
"img_click_drag":         {"fr": "Cliquer ou glisser-déposer",          "en": "Click or drag & drop"},
"img_choose_dialog":      {"fr": "Choisir une image",                   "en": "Choose an image"},
"btn_clear":              {"fr": "Effacer",                             "en": "Clear"},
"img_tips_title":         {"fr": "💡 Conseils pour de meilleures analyses", "en": "💡 Tips for better analyses"},
"img_tip1":               {"fr": "📸  Tenir l'appareil stable — distance 20-30 cm", "en": "📸  Hold device steady — 20-30 cm from plant or soil"},
"img_tip2":               {"fr": "Bonne lumière naturelle — évitez l'ombre et le flash direct", "en": "Good natural light — avoid shadow and direct flash"},
"img_tip3":               {"fr": "Cadrer la zone affectée (feuilles malades ou sol découvert)", "en": "Frame the affected area (diseased leaves or bare soil)"},
"img_tip4":               {"fr": "Attendre la mise au point automatique avant de déclencher",   "en": "Wait for auto-focus before shooting"},
"btn_skip_auto":          {"fr": "→ Passer directement (sans analyse auto)", "en": "→ Skip auto-detection"},
"img_params_hint":        {"fr": "Ces champs peuvent être remplis automatiquement après analyse des images.", "en": "These fields can be auto-filled after image analysis."},
"btn_recalc_tip":         {"fr": "Recalcule la prédiction avec les paramètres actuels", "en": "Recalculate prediction with current parameters"},
"weather_key_missing":    {"fr": "⚠️  Clé OpenWeatherMap absente.", "en": "⚠️  OpenWeatherMap key missing. Analysis will work without weather data."},
"btn_weather_get":        {"fr": "🔍  Récupérer",  "en": "🔍  Fetch"},
"weather_no_data_avg":    {"fr": "Sans données météo, l'analyse fonctionne avec des valeurs moyennes.", "en": "Without weather data, analysis uses average values."},
"mode_online_lbl":        {"fr": "🌐 En ligne",    "en": "🌐 Online"},
"mode_offline_lbl":       {"fr": "💾 Local",       "en": "💾 Offline"},
"cal_today":              {"fr": "AUJOURD'HUI — Immédiat",  "en": "TODAY — Immediate"},
"cal_treatment_lbl":      {"fr": "Traitement","en": "Treatment"},
"cal_imm_treat":          {"fr": "Application immédiate du traitement phytosanitaire adapté", "en": "Immediate application of appropriate phytosanitary treatment"},
"cal_organic_urgent":     {"fr": "Amendement organique urgent", "en": "Urgent organic amendment"},
"cal_compost":            {"fr": "Apport compost/fumier 15-20 T/ha avant la prochaine pluie", "en": "Apply compost/manure 15-20 T/ha before next rain"},
"cal_wk12":               {"fr": "SEMAINES 1-2",   "en": "WEEKS 1-2"},
"cal_wk34":               {"fr": "SEMAINES 3-4",   "en": "WEEKS 3-4"},
"cal_wk57":               {"fr": "SEMAINES 5-7",   "en": "WEEKS 5-7"},
"cal_wk812":              {"fr": "SEMAINES 8-12",  "en": "WEEKS 8-12"},
"cal_ph_correct":         {"fr": "Correction pH — Chaulage",  "en": "pH Correction — Liming"},
"cal_lime":               {"fr": "Apport 1.5-2 T/ha de chaux agricole", "en": "Apply 1.5-2 T/ha agricultural lime"},
"cal_init_fert":          {"fr": "Fertilisation initiale", "en": "Initial fertilization"},
"cal_2nd_treat":          {"fr": "2ème traitement de confirmation", "en": "2nd confirmatory treatment"},
"cal_repeat":             {"fr": "Répéter traitement si symptômes persistent", "en": "Repeat treatment if symptoms persist"},
"cal_followup":           {"fr": "Inspection de suivi",    "en": "Follow-up inspection"},
"cal_followup_det":       {"fr": "Évaluer l'efficacité du traitement — noter l'évolution", "en": "Assess treatment effectiveness — note progress"},
"cal_irr_det":            {"fr": "Adapter l'apport en eau selon stade phénologique", "en": "Adapt water supply to growth stage"},
"cal_monitoring":         {"fr": "Surveillance hebdomadaire", "en": "Weekly monitoring"},
"cal_monitoring_det":     {"fr": "Inspection 2×/semaine — noter nouvelles lésions", "en": "Inspect 2×/week — note new lesions"},
"cal_nitrogen":           {"fr": "Apport azoté de couverture", "en": "Top-dressing nitrogen application"},
"cal_nitrogen_det":       {"fr": "Urée 46% : 50 kg/ha selon stade et vigueur",  "en": "Urea 46%: 50 kg/ha based on stage and vigor"},
"cal_photo_det":          {"fr": "Photographier la progression pour ajuster le plan", "en": "Photograph progression to adjust the plan"},
"cal_midseason_det":      {"fr": "Évaluation complète — efficacité traitements et état cultures", "en": "Full evaluation — treatment effectiveness and crop condition"},
"cal_harvest_prep":       {"fr": "Préparation récolte", "en": "Harvest preparation"},
"cal_harvest_det":        {"fr": "Arrêt traitements J-21 avant récolte — vérifier délais", "en": "Stop treatments D-21 before harvest — check withdrawal periods"},
"cal_mulch":              {"fr": "Paillage conservatoire pour maintenir l'humidité", "en": "Conservation mulching to maintain moisture"},
"img_swapped_warn":       {"fr": "⚠️ Images potentiellement inversées — résultats à vérifier", "en": "⚠️ Images potentially swapped — verify results"},
"sum_crop":               {"fr": "🌱 Culture",       "en": "🌱 Crop"},
"sum_soil":               {"fr": "🪨 Sol",           "en": "🪨 Soil"},
"sum_disease":            {"fr": "🦠 Maladie",       "en": "🦠 Disease"},
"sum_irrigation":         {"fr": "💧 Irrigation",    "en": "💧 Irrigation"},
"sum_fertilisation":      {"fr": "🌿 Fertilisation", "en": "🌿 Fert."},
"sum_score":              {"fr": "🏆 Score",         "en": "🏆 Score"},
"sum_fao_src":            {"fr": "📡 Source FAO",    "en": "📡 FAO source"},
"pred_gap_fao":           {"fr": "gap FAO",          "en": "FAO gap"},
"pred_base_fao":          {"fr": "Base FAO",         "en": "FAO Base"},
"pred_regional_ref":      {"fr": "Référence régionale", "en": "Regional reference"},
"pred_progress":          {"fr": "Progression vers l'optimum :", "en": "Progress toward optimum:"},
"pred_ci_lbl":            {"fr": "Intervalle confiance", "en": "Confidence interval"},
"pred_source_lbl":        {"fr": "Source",           "en": "Source"},
"suivi_run_first":        {"fr": "ℹ️ Lancez d'abord une analyse pour générer le plan de suivi.", "en": "ℹ️ Run an analysis first to generate the follow-up plan."},
"ind_temperature":        {"fr": "Température",      "en": "Temperature"},
"ind_temp_tip":           {"fr": "Surveiller les pics > 35°C en floraison", "en": "Monitor peaks > 35°C during flowering"},
"ind_disease":            {"fr": "Évolution maladie","en": "Disease progress"},
"ind_leaf_color":         {"fr": "Couleur feuilles", "en": "Leaf color"},
"ind_leaf_tip":           {"fr": "Surveiller chlorose ou nouveaux symptômes", "en": "Monitor chlorosis or new symptoms"},
"ind_pests":              {"fr": "Ravageurs",        "en": "Pests"},
"ind_pests_tip":          {"fr": "Inspection face inférieure feuilles 2×/semaine", "en": "Inspect leaf underside 2×/week"},
"btn_export_pdf_plan":    {"fr": "📄  Exporter plan PDF",  "en": "📄  Export PDF plan"},
"btn_export_csv_suivi":   {"fr": "📊  Exporter CSV",       "en": "📊  Export CSV"},
"wk1_title":              {"fr": "Traitement initial & observations",      "en": "Initial treatment & observations"},
"wk2_title":              {"fr": "Contrôle & fertilisation initiale",      "en": "Control & initial fertilization"},
"wk3_title":              {"fr": "Confirmation traitement & contrôle ravageurs", "en": "Treatment confirmation & pest control"},
"wk4_title":              {"fr": "Bilan intermédiaire & ajustements",      "en": "Intermediate review & adjustments"},
"wk5_title":              {"fr": "Surveillance active & entretien",        "en": "Active monitoring & maintenance"},
"wk6_title":              {"fr": "Bilan mi-saison & cap sur la récolte",   "en": "Mid-season review & heading to harvest"},
"wk_irr_adj":             {"fr": "Ajustement irrigation selon stade",      "en": "Irrigation adjustment by growth stage"},
"wk_npk":                 {"fr": "NPK 15-15-15 : 100-150 kg/ha sur sol humide", "en": "NPK 15-15-15: 100-150 kg/ha on moist soil"},
"wk_cultural":            {"fr": "Pratique culturale",  "en": "Cultural practice"},
"wk_effectiveness":       {"fr": "Mesure de l'efficacité du traitement (% surface guérie)", "en": "Treatment effectiveness measurement (% healed area)"},
"wk_2nd_app":             {"fr": "2ème application si persistance des symptômes", "en": "2nd application if symptoms persist"},
"wk_irr_weather":         {"fr": "Irrigation ajustée selon météo et besoins",    "en": "Irrigation adjusted to weather and needs"},
"wk_pest_inspect":        {"fr": "Inspection ravageurs — face inférieure des feuilles", "en": "Pest inspection — leaf underside"},
"wk_intermediate":        {"fr": "Bilan intermédiaire — état sanitaire vs semaine 1", "en": "Intermediate review — health status vs week 1"},
"wk_bio_prev":            {"fr": "Traitement préventif biologique si remission", "en": "Preventive biological treatment if in remission"},
"wk_growth_measure":      {"fr": "Mesure de croissance — comparer à normes stade", "en": "Growth measurement — compare to stage norms"},
"wk_urea":                {"fr": "Apport urée 46% : 30-50 kg/ha si vigueur insuffisante", "en": "Urea 46%: 30-50 kg/ha if vigor insufficient"},
"wk_monitoring":          {"fr": "Surveillance hebdomadaire 2×/semaine",   "en": "Weekly monitoring 2×/week"},
"wk_irr_opt":             {"fr": "Irrigation optimisée selon stade phénologique", "en": "Irrigation optimized by growth stage"},
"wk_soil_check":          {"fr": "Vérifier état sol — compaction, mauvaises herbes", "en": "Check soil condition — compaction, weeds"},
"wk_doc":                 {"fr": "Documentation — comparer à photos semaine 1", "en": "Documentation — compare to week 1 photos"},
"wk_mulch":               {"fr": "Paillage pour conserver l'humidité",     "en": "Mulching to retain moisture"},
"wk_midseason":           {"fr": "Bilan complet mi-saison",                "en": "Full mid-season review"},
"wk_dev_eval":            {"fr": "Évaluation développement versus objectif rendement", "en": "Development evaluation vs yield target"},
"wk_target":              {"fr": "Objectif",  "en": "Target"},
"wk_correction":          {"fr": "Correction si écart > 20% des objectifs", "en": "Correction if gap > 20% of targets"},
"wk_harvest_plan":        {"fr": "Planification récolte — estimation date maturité", "en": "Harvest planning — estimated maturity date"},
"wk_treat_eval":          {"fr": "Évaluation 1er traitement",              "en": "1st treatment evaluation"},
"wk_health_monitor":      {"fr": "🔍 Surveillance état sanitaire",         "en": "🔍 Health monitoring"},
"suivi_from":             {"fr": "📅 Du ",   "en": "📅 From "},
"suivi_to":               {"fr": " au ",     "en": " to "},
"theme_dark":             {"fr": "Sombre",   "en": "Dark"},
"theme_light":            {"fr": "Clair",    "en": "Light"},
"new_analysis_ready":     {"fr": "Nouvelle analyse — prête", "en": "New analysis — ready"},
"btn_browse":             {"fr": "Parcourir", "en": "Browse"},
"csv_label_col":          {"fr": "📌  Colonne LABEL (classes/maladies/types)", "en": "📌  LABEL column (classes/diseases/types)"},
"settings_text_content":  {"fr": "Texte de contenu", "en": "Content text"},
"ind_disease_assess":     {"fr": "Évaluer régression/progression", "en": "Assess regression/progression"},

    # ── Patch bilingue complet — clés manquantes ──────────────────────────────
    "total_label":            {"fr": "Total",                              "en": "Total"},
    "ci_label":               {"fr": "Intervalle confiance",               "en": "Confidence interval"},
    "source_label":           {"fr": "Source",                             "en": "Source"},
    "ai_online_label":        {"fr": "IA en ligne",                        "en": "AI Online"},
    "help_title":             {"fr": "Aide",                               "en": "Help"},
    "wk_first_treat":         {"fr": "🧪 1er traitement",                  "en": "🧪 1st treatment"},
    "wk_bio_label":           {"fr": "🌿 Biologique",                      "en": "🌿 Biological"},
    "wk_lime":                {"fr": "⚗️ Épandage chaux agricole (1.5 T/ha)",
                               "en": "⚗️ Agricultural lime application (1.5 T/ha)"},
    "wk_compost":             {"fr": "🪴 Apport compost 10 T/ha",
                               "en": "🪴 Compost application 10 T/ha"},
    "wk_badge_prefix":        {"fr": "S",                                  "en": "W"},
    "organic_matter_low":     {"fr": "FAIBLE",                             "en": "LOW"},
    "urgency_urgent":         {"fr": "urgent",                             "en": "urgent"},
    "urgency_important":      {"fr": "important",                          "en": "important"},
    "urgency_normale":        {"fr": "normale",                            "en": "normal"},
    "urgency_faible":         {"fr": "faible",                             "en": "low"},
    "urgency_critique":       {"fr": "critique",                           "en": "critical"},
    "urgency_elevee":         {"fr": "élevée",                             "en": "high"},
    "help_step1_title":       {"fr": "📷 Étape 1 — Images",               "en": "📷 Step 1 — Images"},
    "help_step2_title":       {"fr": "🌱 Étape 2 — Culture",              "en": "🌱 Step 2 — Crop"},
    "help_step3_title":       {"fr": "🌦️ Étape 3 — Météo",               "en": "🌦️ Step 3 — Weather"},
    "help_results_title":     {"fr": "🔬 Résultats",                       "en": "🔬 Results"},
    "help_offline_title":     {"fr": "💾 Mode hors-ligne",                 "en": "💾 Offline Mode"},
    "help_step1_body":        {"fr": "Chargez une photo de plante (feuille, tige) et une photo du sol.<br><b>Conseils :</b> distance 20-30 cm, bonne lumière naturelle, attendre la mise au point.<br>Cliquez <b>« Analyser automatiquement »</b> pour que l'IA remplisse les champs culture.",
                               "en": "Load a plant photo (leaf, stem) and a soil photo.<br><b>Tips:</b> 20-30 cm distance, good natural light, wait for auto-focus.<br>Click <b>« Auto-detect crop »</b> to let the AI fill in crop fields."},
    "help_step2_body":        {"fr": "Vérifiez et ajustez les champs auto-remplis : type de culture, sol, pH, superficie...",
                               "en": "Check and adjust the auto-filled fields: crop type, soil, pH, area..."},
    "help_step3_body":        {"fr": "Entrez votre ville pour récupérer la météo réelle.<br>Puis cliquez <b>« Lancer l'analyse complète »</b>.",
                               "en": "Enter your city to fetch real weather data.<br>Then click <b>« Start Full Analysis »</b>."},
    "help_results_body":      {"fr": "Consultez les onglets <b>Diagnostic</b>, <b>Traitements</b>, <b>Prédiction</b> et <b>Suivi</b>.",
                               "en": "Browse the <b>Diagnosis</b>, <b>Treatments</b>, <b>Prediction</b> and <b>Follow-up</b> tabs."},
    "help_offline_body":      {"fr": "Sans Internet, le bouton <b>« Analyser automatiquement »</b> :<br>• <b>Si les modèles sont déjà entraînés</b> : lance l'analyse ML directement.<br>• <b>Première utilisation</b> : entraîne d'abord les modèles ML depuis vos CSV<br>  configurez vos datasets dans <b>Réglages → Modèles locaux</b>.<br>Formats supportés : <b>CSV, TSV, XLSX, JSON, JSONL, Parquet, ImageFolder</b>.",
                               "en": "Without internet, the <b>« Auto-detect crop »</b> button:<br>• <b>If models are already trained</b>: runs ML analysis directly.<br>• <b>First use</b>: trains ML models from your CSV files first,<br>  configure your datasets in <b>Settings → Local Models</b>.<br>Supported formats: <b>CSV, TSV, XLSX, JSON, JSONL, Parquet, ImageFolder</b>."},
    "chatbot_unavailable":    {"fr": "Module AgroBot non disponible.\nVérifiez que agro_chatbot.py et chatbot_widget.py sont présents.",
                               "en": "AgroBot module not available.\nPlease ensure agro_chatbot.py and chatbot_widget.py are present."},

    "img_greenery_pct": {"fr": "(verdure : {pct}%)", "en": "(greenery: {pct}%)"},
    "img_brown_pct": {"fr": "(brun : {pct}%)", "en": "(brown: {pct}%)"},
    "img_plant_ph": {"fr": "Image de plante / feuille", "en": "Plant image / leaf"},
    "img_soil_ph": {"fr": "Image du sol / terrain", "en": "Soil image / terrain"},

}

# ══════════════════════════════════════════════════════════════════════════════
#  Gestionnaire de traduction
# ══════════════════════════════════════════════════════════════════════════════

class I18n:
    """Gestionnaire de traduction léger et stateful."""

    SUPPORTED_LANGUAGES = {
        "fr": "Français",
        "en": "English",
    }

    _instance: "I18n | None" = None
    _current_lang: str = "fr"

    def __new__(cls) -> "I18n":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def set_language(cls, lang: str) -> None:
        """Change la langue courante (fr|en)."""
        if lang not in cls.SUPPORTED_LANGUAGES:
            raise ValueError(f"Langue non supportée : {lang}. "
                             f"Disponibles : {list(cls.SUPPORTED_LANGUAGES)}")
        cls._current_lang = lang

    @classmethod
    def get_language(cls) -> str:
        return cls._current_lang

    @classmethod
    def t(cls, key: str, **kwargs) -> str:
        """
        Traduit une clé dans la langue courante.
        Supporte le formatage : I18n.t("batch_progress", n=5, total=20)
        """
        translations = _TRANSLATIONS.get(key)
        if translations is None:
            return key
        text = translations.get(cls._current_lang, translations.get("fr", key))
        if kwargs:
            try:
                text = text.format(**kwargs)
            except (KeyError, ValueError):
                pass
        return text

    @classmethod
    def t_disease(cls, disease_key: str) -> str:
        """Traduit un nom de maladie (Healthy → Sain / Healthy)."""
        disease_map = {
            "Healthy":             {"fr": "Sain",                    "en": "Healthy"},
            "Bacterial_spot":      {"fr": "Tache bactérienne",       "en": "Bacterial Spot"},
            "Early_blight":        {"fr": "Alternariose",            "en": "Early Blight"},
            "Late_blight":         {"fr": "Mildiou",                 "en": "Late Blight"},
            "Leaf_rust":           {"fr": "Rouille foliaire",        "en": "Leaf Rust"},
            "Powdery_mildew":      {"fr": "Oïdium",                  "en": "Powdery Mildew"},
            "Downy_mildew":        {"fr": "Mildiou duveteux",        "en": "Downy Mildew"},
            "Black_rot":           {"fr": "Pourriture noire",        "en": "Black Rot"},
            "Cercospora":          {"fr": "Cercosporiose",           "en": "Cercospora"},
            "Anthracnose":         {"fr": "Anthracnose",             "en": "Anthracnose"},
            "Mosaic_virus":        {"fr": "Virus mosaïque",          "en": "Mosaic Virus"},
            "Yellow_vein":         {"fr": "Veine jaune",             "en": "Yellow Vein"},
            "Septoria":            {"fr": "Septoriose",              "en": "Septoria"},
            "Fusarium":            {"fr": "Fusariose",               "en": "Fusarium Wilt"},
            "Root_rot":            {"fr": "Pourriture des racines",  "en": "Root Rot"},
            "Nutrient_deficiency": {"fr": "Carence nutritive",       "en": "Nutrient Deficiency"},
        }
        d = disease_map.get(disease_key, {})
        return d.get(cls._current_lang, d.get("fr", disease_key))

    @classmethod
    def t_soil(cls, soil_key: str) -> str:
        """Traduit un type de sol."""
        soil_map = {
            "Argileux":   {"fr": "Argileux",   "en": "Clay"},
            "Sableux":    {"fr": "Sableux",    "en": "Sandy"},
            "Limoneux":   {"fr": "Limoneux",   "en": "Loamy"},
            "Latérite":   {"fr": "Latérite",   "en": "Laterite"},
            "Tourbeux":   {"fr": "Tourbeux",   "en": "Peaty"},
            "Calcaire":   {"fr": "Calcaire",   "en": "Calcareous"},
            "Humifère":   {"fr": "Humifère",   "en": "Humus-rich"},
            "Volcanique": {"fr": "Volcanique", "en": "Volcanic"},
        }
        d = soil_map.get(soil_key, {})
        return d.get(cls._current_lang, d.get("fr", soil_key))

    @classmethod
    def t_crop(cls, crop_fr: str) -> str:
        """Traduit un nom de culture (FR → EN)."""
        crop_map = {
            "Maïs": "Maize", "Riz": "Rice", "Sorgho": "Sorghum",
            "Millet": "Millet", "Arachide": "Groundnut", "Soja": "Soybean",
            "Haricot": "Bean", "Niébé": "Cowpea", "Manioc": "Cassava",
            "Igname": "Yam", "Patate douce": "Sweet Potato", "Café": "Coffee",
            "Cacao": "Cocoa", "Coton": "Cotton", "Canne à sucre": "Sugarcane",
            "Sésame": "Sesame", "Banane": "Banana", "Plantain": "Plantain",
            "Ananas": "Pineapple", "Pastèque": "Watermelon", "Tomate": "Tomato",
            "Oignon": "Onion", "Piment": "Chilli Pepper", "Gombo": "Okra",
            "Moringa": "Moringa", "Autre": "Other",
        }
        if cls._current_lang == "en":
            return crop_map.get(crop_fr, crop_fr)
        return crop_fr

    @classmethod
    def crop_list(cls) -> list:
        """Retourne la liste des cultures dans la langue courante."""
        crops_fr = [
            "Maïs", "Riz", "Sorgho", "Millet",
            "Arachide", "Soja", "Haricot", "Niébé",
            "Manioc", "Igname", "Patate douce",
            "Café", "Cacao", "Coton", "Canne à sucre", "Sésame",
            "Banane", "Plantain", "Ananas", "Pastèque",
            "Tomate", "Oignon", "Piment", "Gombo",
            "Moringa", "Autre",
        ]
        if cls._current_lang == "en":
            return [cls.t_crop(c) for c in crops_fr]
        return crops_fr

    @classmethod
    def soil_list(cls) -> list:
        """Retourne la liste des types de sol dans la langue courante."""
        soils_fr = ["Argileux", "Sableux", "Limoneux", "Latérite",
                    "Tourbeux", "Calcaire", "Humifère", "Volcanique"]
        if cls._current_lang == "en":
            return [cls.t_soil(s) for s in soils_fr]
        return soils_fr

    @classmethod
    def stage_list(cls) -> list:
        """Retourne la liste des stades phénologiques dans la langue courante."""
        stages = {
            "fr": ["Germination", "Croissance végétative", "Tallage/Ramification",
                   "Floraison", "Fructification", "Maturité", "Récolte"],
            "en": ["Germination", "Vegetative Growth", "Tillering/Branching",
                   "Flowering", "Fruiting", "Maturity", "Harvest"],
        }
        return stages.get(cls._current_lang, stages["fr"])

    @classmethod
    def get_api_language(cls) -> str:
        """
        Retourne la langue à utiliser pour les prompts API Gemini/OpenAI.
        Si langue = 'en', les requêtes et réponses IA doivent être en anglais.
        """
        return cls._current_lang

    @classmethod
    def build_analysis_prompt_suffix(cls) -> str:
        """
        Suffixe à ajouter à chaque prompt API pour forcer la langue de réponse.
        Quand l'utilisateur a activé l'anglais, l'IA répond en anglais.
        """
        if cls._current_lang == "en":
            return (
                "\n\nIMPORTANT: Respond ENTIRELY in English. "
                "All field names, disease names, soil types, recommendations "
                "and explanations must be written in English."
            )
        return (
            "\n\nIMPORTANT: Répondez ENTIÈREMENT en français. "
            "Tous les noms de maladies, types de sol, recommandations "
            "et explications doivent être en français."
        )

    @classmethod
    def build_gemini_system_instruction(cls) -> str:
        """Instruction système pour Gemini selon la langue active."""
        if cls._current_lang == "en":
            return (
                "You are AgroCam AI, an expert agricultural assistant specialized in "
                "sub-Saharan Africa. Always respond in English. Provide precise, "
                "actionable advice for smallholder farmers."
            )
        return (
            "Tu es AgroCam IA, un assistant agricole expert spécialisé pour "
            "l'Afrique sub-saharienne. Réponds toujours en français. Fournis "
            "des conseils précis et actionnables pour les petits agriculteurs."
        )

    @classmethod
    def translate_api_response_fields(cls, result: dict) -> dict:
        """
        Traduit les champs de résultat API qui sont en français vers l'anglais
        si la langue courante est 'en'. Utilisé comme post-traitement des
        réponses Gemini/OpenAI qui retourneraient du français.
        """
        if cls._current_lang != "en":
            return result  # Pas de traduction nécessaire

        # Traduire primary_disease
        if "primary_disease" in result:
            result["primary_disease"] = cls.t_disease(result["primary_disease"])

        # Traduire soil_type
        if "soil_type" in result:
            result["soil_type"] = cls.t_soil(result["soil_type"])

        # Traduire severity
        sev_map = {"faible": "low", "moyen": "medium", "élevé": "high",
                   "aucune": "none", "modéré": "medium", "sévère": "high"}
        if "severity" in result and isinstance(result["severity"], str):
            result["severity"] = sev_map.get(result["severity"].lower(),
                                             result["severity"])

        # Traduire crop_type si présent
        if "crop_type" in result and isinstance(result["crop_type"], str):
            result["crop_type"] = cls.t_crop(result["crop_type"])

        return result

    @classmethod
    def get_search_language_hint(cls) -> str:
        """
        Indication de langue à inclure dans les requêtes/recherches.
        En anglais : termes de recherche en anglais pour meilleurs résultats.
        """
        if cls._current_lang == "en":
            return "en"
        return "fr"




# Singleton accessible globalement
_i18n = I18n()
tl = I18n.get_language


def setup_language(lang: str = "fr") -> None:
    """Initialise la langue depuis les préférences utilisateur."""
    I18n.set_language(lang)