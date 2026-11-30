"""Multilingual conversational prompts and summaries in English, Hindi, and Telugu."""

from __future__ import annotations

from typing import Any

FIELD_QUESTIONS: dict[str, dict[str, str]] = {
    "existing_vehicle_number": {
        "en": "Please tell me your broken-down truck's registration number (for example, TS09 AB 1234).",
        "hi": "कृपया अपनी खराब हुई गाड़ी का रजिस्ट्रेशन नंबर बताएं (उदाहरण: TS09 AB 1234)।",
        "te": "దయచేసి పాడైన మీ లారీ రిజిస్ట్రేషన్ నంబర్ చెప్పండి (ఉదాహరణ: TS09 AB 1234).",
    },
    "replacement_vehicle_number": {
        "en": "What is the replacement vehicle's registration number?",
        "hi": "दूसरी (रिप्लेसमेंट) गाड़ी का रजिस्ट्रेशन नंबर क्या है?",
        "te": "సరుకు మార్చే కొత్త వాహనం రిజిస్ట్రేషన్ నంబర్ ఏమిటి?",
    },
    "ewb_number": {
        "en": "Please share your 12-digit E-Way Bill number.",
        "hi": "कृपया अपना 12 अंकों का ई-वे बिल नंबर बताएं।",
        "te": "దయచేసి మీ 12 అంకెల ఈ-వే బిల్ నంబర్ చెప్పండి.",
    },
    "location": {
        "en": "Where did the breakdown happen? Please mention the nearest town, toll plaza, or highway.",
        "hi": "गाड़ी कहां खराब हुई है? कृपया नजदीकी शहर, टोल प्लाजा या हाईवे बताएं।",
        "te": "వాహనం ఎక్కడ పాడైంది? దయచేసి సమీప పట్టణం, టోల్ ప్లాజా లేదా హైవే పేరు చెప్పండి.",
    },
    "breakdown_reason": {
        "en": "What caused the breakdown? (e.g., tyre damage, engine issue, mechanical failure, traffic delay)",
        "hi": "खराबी का कारण क्या है? (जैसे टायर पंचर, इंजन समस्या, मैकेनिकल खराबी, ट्रैफिक जाम)",
        "te": "బ్రేక్‌డౌన్‌కు కారణం ఏమిటి? (ఉదా: టైర్ పంక్చర్, ఇంజిన్ సమస్య, మెకానికల్ లోపం, ట్రాఫిక్ జామ్)",
    },
    "remaining_distance_km": {
        "en": "Approximately how many kilometers remain to the destination?",
        "hi": "मंज़िल तक लगभग कितने किलोमीटर की दूरी बाकी है?",
        "te": "గమ్యస్థానానికి ఇంకా సుమారు ఎన్ని కిలోమీటర్ల దూరం ఉంది?",
    },
}

REASON_LABELS: dict[str, dict[str, str]] = {
    "mechanical_failure": {"en": "Mechanical Failure", "hi": "मैकेनिकल खराबी", "te": "మెకానికల్ లోపం"},
    "tyre_damage": {"en": "Tyre Damage", "hi": "टायर क्षति / पंचर", "te": "టైర్ దెబ్బతినడం / పంక్చర్"},
    "engine_issue": {"en": "Engine Issue", "hi": "इंजन समस्या", "te": "ఇంజిన్ సమస్య"},
    "accident": {"en": "Accident", "hi": "दुर्घटना", "te": "ప్రమాదం"},
    "traffic_delay": {"en": "Traffic Delay", "hi": "ट्रैफिक जाम", "te": "ట్రాఫిక్ ఆలస్యం"},
    "natural_calamity": {"en": "Natural Calamity", "hi": "प्राकृतिक आपदा", "te": "ప్రకృతి వైపరీత్యం"},
    "other": {"en": "Other Breakdown", "hi": "अन्य कारण", "te": "ఇతర కారణం"},
}


def _lang(language: str) -> str:
    return language if language in ("en", "hi", "te") else "en"


def question_for_field(field_name: str, language: str = "en") -> str:
    lang = _lang(language)
    return FIELD_QUESTIONS.get(field_name, {}).get(lang, FIELD_QUESTIONS["existing_vehicle_number"][lang])


def clarification_message(field_name: str, reason: str, language: str = "en") -> str:
    lang = _lang(language)
    q = question_for_field(field_name, lang)
    if lang == "hi":
        return f"जानकारी स्पष्ट नहीं है ({reason})। {q}"
    if lang == "te":
        return f"వివరాలు స్పష్టంగా లేవు ({reason}). {q}"
    return f"I could not verify that detail ({reason}). {q}"


def confirmation_prompt(case_data: dict[str, Any], language: str = "en") -> str:
    lang = _lang(language)
    reason_key = str(case_data.get("breakdown_reason") or "other")
    reason_label = REASON_LABELS.get(reason_key, REASON_LABELS["other"])[lang]
    ev = case_data.get("existing_vehicle_number") or "-"
    rv = case_data.get("replacement_vehicle_number") or "-"
    ewb = case_data.get("ewb_number") or "-"
    loc = case_data.get("location") or "-"
    dist = case_data.get("remaining_distance_km")
    dist_str = f"{dist:g} km" if dist is not None else "-"

    if lang == "hi":
        return (
            f"कृपया विवरण की पुष्टि करें: पुरानी गाड़ी {ev}, नई गाड़ी {rv}, ई-वे बिल {ewb}, "
            f"स्थान {loc}, कारण {reason_label}, बाकी दूरी {dist_str}। क्या यह सब सही है? (यह सिमुलेटेड कार्यवाही है।)"
        )
    if lang == "te":
        return (
            f"దయచేసి వివరాలను నిర్ధారించండి: పాత వాహనం {ev}, కొత్త వాహనం {rv}, ఈ-వే బిల్ {ewb}, "
            f"ప్రదేశం {loc}, కారణం {reason_label}, మిగిలిన దూరం {dist_str}. ఈ వివరాలు సరైనవేనా? (ఇది సిమ్యులేటెడ్ ప్రక్రియ.)"
        )
    return (
        f"Please confirm these details: existing vehicle {ev}, replacement vehicle {rv}, "
        f"E-Way Bill {ewb}, location {loc}, reason {reason_label}, remaining distance {dist_str}. "
        f"Are these details correct? (Next step is a simulated workflow, not submitted to GSTN.)"
    )


def cancelled_message(language: str = "en") -> str:
    lang = _lang(language)
    if lang == "hi":
        return "यह वर्कफ़्लो रद्द कर दिया गया है। कोई भी कार्यवाही नहीं की गई।"
    if lang == "te":
        return "ఈ వర్క్‌ఫ్లో రద్దు చేయబడింది. ఎలాంటి చర్య తీసుకోలేదు."
    return "This workflow has been cancelled. No simulated action was executed."


def rejected_message(language: str = "en") -> str:
    lang = _lang(language)
    if lang == "hi":
        return "ठीक है, कृपया बताएं कि आप कौन-सी जानकारी बदलना चाहते हैं (गाड़ी नंबर, नई गाड़ी, ई-वे बिल या स्थान)।"
    if lang == "te":
        return "సరే, మీరు ఏ వివరాలను మార్చాలనుకుంటున్నారో చెప్పండి (వాహనం నంబర్, కొత్త వాహనం, ఈ-వే బిల్ లేదా ప్రదేశం)."
    return "Understood. Please tell me which detail you would like to correct (vehicle number, replacement vehicle, E-Way Bill, location, reason, or distance)."


def confirmed_ready_message(language: str = "en") -> str:
    lang = _lang(language)
    if lang == "hi":
        return "विवरण की पुष्टि हो गई है। अब आप सिमुलेटेड ई-वे बिल अपडेट चला सकते हैं।"
    if lang == "te":
        return "వివరాలు నిర్ధారించబడ్డాయి. ఇప్పుడు మీరు సిమ్యులేటెడ్ ఈ-వే బిల్ అప్‌డేట్‌ను అమలు చేయవచ్చు."
    return "Details confirmed. You can now execute the simulated E-Way Bill workflow."


def unknown_message(next_field: str | None, language: str = "en") -> str:
    lang = _lang(language)
    if next_field:
        q = question_for_field(next_field, lang)
        if lang == "hi":
            return f"क्षमा करें, मैं समझ नहीं पाया। {q}"
        if lang == "te":
            return f"క్షమించండి, నాకు అర్థం కాలేదు. {q}"
        return f"Sorry, I did not catch that clearly. {q}"
    if lang == "hi":
        return "कृपया अपनी गाड़ी की खराबी के बारे में बताएं या विवरण साझा करें।"
    if lang == "te":
        return "దయచేసి మీ వాహనం బ్రేక్‌డౌన్ వివరాలను చెప్పండి."
    return "Please describe your vehicle breakdown or share the required details."
