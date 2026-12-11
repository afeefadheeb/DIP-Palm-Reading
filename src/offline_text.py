"""
Fixed sentences used by the OFFLINE report and OFFLINE chatbot (no AI model needed).
English, Tamil (ta) and Sinhala (si). The Tamil and Sinhala texts were written during the
project repair and should be checked by a native speaker before the demo.
Missing keys fall back to English.
"""

LANG_CODE = {"English": "en", "Tamil": "ta", "Sinhala": "si"}


def lang_code(language):
    """Accept 'English'/'Tamil'/'Sinhala' or 'en'/'ta'/'si'. Unknown values -> 'en'."""
    if language in ("en", "ta", "si"):
        return language
    return LANG_CODE.get(language, "en")


TEXT = {
    "banner": {
        "en": "> The AI model is not used, so this is a basic report built only from the knowledge base.",
        "ta": "> AI மாதிரி பயன்படுத்தப்படவில்லை; எனவே இது அறிவுத் தளத்திலிருந்து மட்டும் உருவாக்கப்பட்ட அடிப்படை அறிக்கை.",
        "si": "> AI ආකෘතිය භාවිතා නොකෙරේ; එබැවින් මෙය දැනුම් පදනමෙන් පමණක් සාදන ලද මූලික වාර්තාවකි.",
    },
    "h_found": {
        "en": "## 1. What the image analysis found (computer measurements)",
        "ta": "## 1. பட ஆய்வில் கண்டறியப்பட்டவை (கணினி அளவீடுகள்)",
        "si": "## 1. රූප විශ්ලේෂණයෙන් සොයාගත් දේ (පරිගණක මිනුම්)",
    },
    "h_trad": {
        "en": "## 2. What traditional palmistry says (cultural belief, not science)",
        "ta": "## 2. பாரம்பரிய கைரேகை சாஸ்திரம் கூறுவது (கலாச்சார நம்பிக்கை, அறிவியல் அல்ல)",
        "si": "## 2. සම්ප්‍රදායික හස්ත රේඛා ශාස්ත්‍රය කියන දේ (සංස්කෘතික විශ්වාසය, විද්‍යාව නොවේ)",
    },
    "h_compare": {
        "en": "## 3. Left palm vs right palm",
        "ta": "## 3. இடது உள்ளங்கை - வலது உள்ளங்கை",
        "si": "## 3. වම් අත්ල සහ දකුණු අත්ල",
    },
    "h_limits": {
        "en": "## 4. Limits of this reading",
        "ta": "## 4. இந்த வாசிப்பின் வரம்புகள்",
        "si": "## 4. මෙම කියවීමේ සීමාවන්",
    },
    "palm_left": {"en": "Left palm", "ta": "இடது உள்ளங்கை", "si": "වම් අත්ල"},
    "palm_right": {"en": "Right palm", "ta": "வலது உள்ளங்கை", "si": "දකුණු අත්ල"},
    "quality": {"en": "image quality", "ta": "பட தரம்", "si": "රූපයේ ගුණාත්මකභාවය"},
    "q_acceptable": {"en": "acceptable", "ta": "ஏற்கத்தக்கது", "si": "පිළිගත හැකිය"},
    "q_poor": {"en": "poor", "ta": "குறைந்த தரம்", "si": "අඩු ගුණාත්මක"},
    "confidence": {"en": "confidence", "ta": "நம்பகத்தன்மை", "si": "විශ්වාසනීයත්වය"},
    "c_medium": {"en": "medium", "ta": "நடுத்தரம்", "si": "මධ්‍යම"},
    "c_low": {"en": "low", "ta": "குறைவு", "si": "අඩු"},
    "candidate": {
        "en": "candidate label (estimated from position and direction, not verified)",
        "ta": "சாத்தியமான பெயர் (இடம், திசையிலிருந்து மதிப்பிடப்பட்டது; உறுதிப்படுத்தப்படவில்லை)",
        "si": "හැකි නම (පිහිටීම සහ දිශාව අනුව ඇස්තමේන්තු කළ; තහවුරු කර නැත)",
    },
    "uncertain": {
        "en": "not reliable, not interpreted",
        "ta": "நம்பகமானதல்ல, விளக்கப்படவில்லை",
        "si": "විශ්වාසදායක නැත, අර්ථකථනය කර නැත",
    },
    "no_lines": {
        "en": "No palm lines were detected clearly.",
        "ta": "உள்ளங்கைக் கோடுகள் எதுவும் தெளிவாகக் கண்டறியப்படவில்லை.",
        "si": "අත්ල රේඛා කිසිවක් පැහැදිලිව හඳුනාගෙන නැත.",
    },
    "name_heart": {"en": "heart line", "ta": "இதயக் கோடு", "si": "හදවත් රේඛාව"},
    "name_head": {"en": "head line", "ta": "தலைக் கோடு", "si": "හිස් රේඛාව"},
    "name_life": {"en": "life line", "ta": "வாழ்க்கைக் கோடு", "si": "ජීවන රේඛාව"},
    "region_upper": {
        "en": "upper palm (below the fingers)",
        "ta": "உள்ளங்கையின் மேல் பகுதி (விரல்களுக்குக் கீழே)",
        "si": "අත්ලේ ඉහළ කොටස (ඇඟිලිවලට පහළින්)",
    },
    "region_middle": {"en": "middle of the palm", "ta": "உள்ளங்கையின் நடுப்பகுதி", "si": "අත්ලේ මැද කොටස"},
    "region_lower": {
        "en": "lower palm (near the wrist)",
        "ta": "உள்ளங்கையின் கீழ்ப் பகுதி (மணிக்கட்டுக்கு அருகில்)",
        "si": "අත්ලේ පහළ කොටස (මැණික් කටුවට ආසන්නව)",
    },
    "dir_horizontal": {"en": "mostly horizontal", "ta": "பெரும்பாலும் கிடைமட்டம்", "si": "බොහෝවිට තිරස්"},
    "dir_vertical": {
        "en": "mostly vertical / curved",
        "ta": "பெரும்பாலும் செங்குத்து / வளைவு",
        "si": "බොහෝවිට සිරස් / වක්‍ර",
    },
    "no_trad": {
        "en": "No line was detected clearly enough to read, so no traditional meaning is given. Please try a clearer photo.",
        "ta": "படிக்கும் அளவுக்குத் தெளிவான கோடு எதுவும் கண்டறியப்படவில்லை; எனவே பாரம்பரிய விளக்கம் தரப்படவில்லை. தெளிவான படத்தை முயற்சிக்கவும்.",
        "si": "කියවීමට තරම් පැහැදිලි රේඛාවක් හඳුනාගෙන නැත; එබැවින් සම්ප්‍රදායික අර්ථයක් ලබා නොදේ. කරුණාකර වඩා පැහැදිලි ඡායාරූපයක් උත්සාහ කරන්න.",
    },
    "compare_one": {
        "en": "Only the {side} palm was analysed, so a left-right comparison is not possible.",
        "ta": "{side} உள்ளங்கை மட்டுமே ஆய்வு செய்யப்பட்டது; எனவே இடது-வலது ஒப்பீடு சாத்தியமில்லை.",
        "si": "{side} අත්ල පමණක් විශ්ලේෂණය කළ බැවින් වම්-දකුණු සැසඳීමක් කළ නොහැක.",
    },
    "compare_both": {
        "en": "Both palms were analysed. The line results for each palm are listed in section 1; the notes above describe how palmists traditionally compare two hands.",
        "ta": "இரு உள்ளங்கைகளும் ஆய்வு செய்யப்பட்டன. ஒவ்வொரு உள்ளங்கையின் கோடு முடிவுகள் பகுதி 1-இல் உள்ளன; இரு கைகளையும் கைரேகை நிபுணர்கள் பாரம்பரியமாக எவ்வாறு ஒப்பிடுகிறார்கள் என்பதை மேலுள்ள குறிப்புகள் விளக்குகின்றன.",
        "si": "අත්ල් දෙකම විශ්ලේෂණය කරන ලදී. එක් එක් අත්ලේ රේඛා ප්‍රතිඵල 1 වන කොටසේ ඇත; හස්ත රේඛා ශාස්ත්‍රඥයන් අත් දෙක සම්ප්‍රදායිකව සසඳන ආකාරය ඉහත සටහන්වල විස්තර කර ඇත.",
    },
    "side_left": {"en": "left", "ta": "இடது", "si": "වම්"},
    "side_right": {"en": "right", "ta": "வலது", "si": "දකුණු"},
    "limits_default": {
        "en": "Palmistry is traditional and not scientific. The line names are estimates from a simple computer program.",
        "ta": "கைரேகை ஒரு பாரம்பரிய நம்பிக்கை; அறிவியல் அல்ல. கோடுகளின் பெயர்கள் ஒரு எளிய கணினி நிரலின் மதிப்பீடுகள்.",
        "si": "හස්ත රේඛා ශාස්ත්‍රය සම්ප්‍රදායික විශ්වාසයක් මිස විද්‍යාවක් නොවේ. රේඛා නම් සරල පරිගණක වැඩසටහනක ඇස්තමේන්තු වේ.",
    },
    "no_analysis": {
        "en": "## No report available\nNo accepted palm analysis exists yet. Upload at least one clear palm photo and run the analysis first.",
        "ta": "## அறிக்கை இல்லை\nஏற்கப்பட்ட உள்ளங்கை ஆய்வு எதுவும் இல்லை. குறைந்தது ஒரு தெளிவான உள்ளங்கைப் படத்தை பதிவேற்றி முதலில் ஆய்வு செய்யவும்.",
        "si": "## වාර්තාවක් නොමැත\nපිළිගත් අත්ල විශ්ලේෂණයක් තවම නොමැත. අවම වශයෙන් එක් පැහැදිලි අත්ල ඡායාරූපයක් උඩුගත කර මුලින් විශ්ලේෂණය කරන්න.",
    },
    "ai_failed": {
        "en": "The AI service could not be used, so the offline report is shown instead.",
        "ta": "AI சேவையைப் பயன்படுத்த முடியவில்லை; எனவே இணையமற்ற (offline) அறிக்கை காட்டப்படுகிறது.",
        "si": "AI සේවාව භාවිතා කළ නොහැකි විය; එබැවින් නොබැඳි (offline) වාර්තාව පෙන්වයි.",
    },
    "not_detected_note": {
        "en": "(This line was not clearly detected in your image, so this is general knowledge only, not a reading of your palm.)",
        "ta": "(இந்தக் கோடு உங்கள் படத்தில் தெளிவாகக் கண்டறியப்படவில்லை; எனவே இது பொதுவான தகவல் மட்டுமே, உங்கள் உள்ளங்கையின் வாசிப்பு அல்ல.)",
        "si": "(මෙම රේඛාව ඔබේ රූපයේ පැහැදිලිව හඳුනාගෙන නැත; එබැවින් මෙය සාමාන්‍ය දැනුම පමණි, ඔබේ අත්ල කියවීමක් නොවේ.)",
    },
    # ---- chatbot ----
    "chat_banner": {
        "en": "(AI model not available. This answer comes only from the knowledge base.)",
        "ta": "(AI மாதிரி கிடைக்கவில்லை. இந்தப் பதில் அறிவுத் தளத்திலிருந்து மட்டுமே வருகிறது.)",
        "si": "(AI ආකෘතිය නොමැත. මෙම පිළිතුර දැනුම් පදනමෙන් පමණක් ලැබේ.)",
    },
    "chat_nothing": {
        "en": "The AI model is not available, and I could not find a matching note in the knowledge base. Please try a question about palm lines, or try again later.",
        "ta": "AI மாதிரி கிடைக்கவில்லை, அறிவுத் தளத்திலும் பொருத்தமான குறிப்பு கிடைக்கவில்லை. உள்ளங்கைக் கோடுகள் பற்றிய கேள்வியைக் கேளுங்கள், அல்லது பிறகு முயற்சிக்கவும்.",
        "si": "AI ආකෘතිය නොමැත, දැනුම් පදනමේද ගැළපෙන සටහනක් සොයාගත නොහැකි විය. කරුණාකර අත්ල රේඛා ගැන ප්‍රශ්නයක් අසන්න, නැතහොත් පසුව නැවත උත්සාහ කරන්න.",
    },
}


def tx(key, lang="en", **fmt):
    """Get a fixed sentence in the language (falls back to English, then to the key)."""
    lang = lang_code(lang)
    entry = TEXT.get(key, {})
    text = entry.get(lang) or entry.get("en") or key
    return text.format(**fmt) if fmt else text
