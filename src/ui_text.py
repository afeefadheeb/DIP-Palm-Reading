"""
Translations for the app interface (English, Tamil, Sinhala).
Native speakers should check Tamil and Sinhala before the demo.
"""

LANGUAGES = {
    "English": "en",
    "தமிழ் (Tamil)": "ta",
    "සිංහල (Sinhala)": "si",
}

# Language name sent to the LLM
LLM_LANGUAGE = {"en": "English", "ta": "Tamil", "si": "Sinhala"}

TEXT = {
    "title": {
        "en": "🖐️ AI-Powered Palm Reading",
        "ta": "🖐️ AI கைரேகை ஜோதிடம்",
        "si": "🖐️ AI අත්ලේ රේඛා කියවීම",
    },
    "caption": {
        "en": "For entertainment only. Palmistry cannot predict health, money or your future.",
        "ta": "பொழுதுபோக்கிற்காக மட்டும். கைரேகை சாஸ்திரம் அறிவியல் அல்ல; உங்கள் ஆரோக்கியம், பணம் அல்லது எதிர்காலத்தை கணிக்க முடியாது.",
        "si": "විනෝදය සඳහා පමණි. හස්ත රේඛා ශාස්ත්‍රය විද්‍යාත්මක නොවේ; ඔබේ සෞඛ්‍යය, මුදල් හෝ අනාගතය පුරෝකථනය කළ නොහැක.",
    },
    "upload_left": {
        "en": "Upload LEFT palm",
        "ta": "இடது உள்ளங்கையை பதிவேற்றவும்",
        "si": "වම් අත්ල උඩුගත කරන්න",
    },
    "upload_right": {
        "en": "Upload RIGHT palm",
        "ta": "வலது உள்ளங்கையை பதிவேற்றவும்",
        "si": "දකුණු අත්ල උඩුගත කරන්න",
    },
    "preview_left": {
        "en": "Left palm preview",
        "ta": "இடது உள்ளங்கை முன்னோட்டம்",
        "si": "වම් අත්ල පෙරදසුන",
    },
    "preview_right": {
        "en": "Right palm preview",
        "ta": "வலது உள்ளங்கை முன்னோட்டம்",
        "si": "දකුණු අත්ල පෙරදසුන",
    },
    "analyze": {
        "en": "Analyze palms",
        "ta": "உள்ளங்கைகளை ஆய்வு செய்",
        "si": "අත්ල් විශ්ලේෂණය කරන්න",
    },
    "spinner_process": {
        "en": "Processing images...",
        "ta": "படங்களை செயலாக்குகிறது...",
        "si": "රූප සකසමින්...",
    },
    "tab_img": {
        "en": "1. Image analysis",
        "ta": "1. பட ஆய்வு",
        "si": "1. රූප විශ්ලේෂණය",
    },
    "tab_report": {
        "en": "2. Palm report",
        "ta": "2. கைரேகை அறிக்கை",
        "si": "2. අත්ල් රේඛා වාර්තාව",
    },
    "tab_chat": {
        "en": "3. Chatbot",
        "ta": "3. அரட்டை",
        "si": "3. චැට්බොට්",
    },
    "left_palm": {"en": "Left palm", "ta": "இடது உள்ளங்கை", "si": "වම් අත්ල"},
    "right_palm": {"en": "Right palm", "ta": "வலது உள்ளங்கை", "si": "දකුණු අත්ල"},
    "side_left": {"en": "LEFT", "ta": "இடது", "si": "වම්"},
    "side_right": {"en": "RIGHT", "ta": "வலது", "si": "දකුණු"},
    "size": {"en": "Size (px)", "ta": "அளவு (px)", "si": "ප්‍රමාණය (px)"},
    "sharpness": {"en": "Sharpness", "ta": "தெளிவு", "si": "පැහැදිලි බව"},
    "brightness": {"en": "Brightness", "ta": "ஒளிர்வு", "si": "දීප්තිය"},
    "quality_ok": {
        "en": "Image quality: acceptable",
        "ta": "பட தரம்: ஏற்கத்தக்கது",
        "si": "රූපයේ ගුණාත්මකභාවය: පිළිගත හැකිය",
    },
    "stages": {
        "en": "Image processing stages",
        "ta": "பட செயலாக்க படிகள்",
        "si": "රූප සැකසුම් පියවර",
    },
    "accepted": {
        "en": "✅ Palm accepted",
        "ta": "✅ உள்ளங்கை ஏற்கப்பட்டது",
        "si": "✅ අත්ල පිළිගන්නා ලදී",
    },
    "method": {
        "en": "Palm detection method",
        "ta": "உள்ளங்கை கண்டறியும் முறை",
        "si": "අත්ල හඳුනාගැනීමේ ක්‍රමය",
    },
    "decided": {
        "en": "Program decided",
        "ta": "நிரல் முடிவு",
        "si": "වැඩසටහනේ තීරණය",
    },
    "not_palm": {
        "en": "❌ NOT A PALM: This does not look like a palm image. Please upload a photo of an OPEN hand: palm side facing the camera, fingers spread and pointing up, plain background, good light.",
        "ta": "❌ இது உள்ளங்கை படம் அல்ல. கேமராவை நோக்கி உள்ளங்கை, விரல்கள் விரிந்து மேலே இருக்கும்படி, சாதாரண பின்னணியில், நல்ல வெளிச்சத்தில் திறந்த கையின் படத்தை பதிவேற்றவும்.",
        "si": "❌ මෙය අත්ල රූපයක් නොවේ. කැමරාවට අත්ල මුහුණලා, ඇඟිලි විහිදී ඉහළට සිටින, සාමාන්‍ය පසුබිමක්, හොඳ ආලෝකයක් සහිත විවෘත අතක රූපයක් උඩුගත කරන්න.",
    },
    "blurry_image": {
        "en": "❌ IMAGE TOO BLURRY: The palm lines cannot be analysed reliably. Please retake the photo with the camera focused on the palm and keep your hand still.",
        "ta": "❌ படம் மிகவும் மங்கலாக உள்ளது: உள்ளங்கை கோடுகளை நம்பகமாக ஆய்வு செய்ய முடியாது. கேமராவை உள்ளங்கையில் தெளிவாகக் குவித்து, கையை அசைக்காமல் மீண்டும் படம் எடுக்கவும்.",
        "si": "❌ රූපය ඉතා බොඳයි: අත්ලේ රේඛා විශ්වාසදායකව විශ්ලේෂණය කළ නොහැක. කැමරාව අත්ලට නාභිගත කර අත නිශ්චලව තබා නැවත ඡායාරූපයක් ගන්න.",
    },
    "back_of_hand": {
        "en": "❌ BACK OF HAND DETECTED: This appears to show the back of the hand, not the palm. Turn your hand over so the palm lines face the camera, then upload the photo again.",
        "ta": "❌ கையின் பின்புறம் கண்டறியப்பட்டது: இது உள்ளங்கை அல்ல, கையின் பின்புறம் போல் தெரிகிறது. உள்ளங்கை கோடுகள் கேமராவை நோக்கும்படி கையைத் திருப்பி மீண்டும் பதிவேற்றவும்.",
        "si": "❌ අතේ පිටුපස හඳුනාගෙන ඇත: මෙය අත්ල නොව අතේ පිටුපස ලෙස පෙනේ. අත්ලේ රේඛා කැමරාවට මුහුණලා සිටින ලෙස අත හරවා නැවත උඩුගත කරන්න.",
    },
    "wrong_hand": {
        "en": "❌ WRONG HAND: This looks like a {other} palm, but it was uploaded as {slot}. Please upload the correct hand. Tip: palm side to the camera, fingers up, use the back camera.",
        "ta": "❌ தவறான கை: இது {other} உள்ளங்கை போல் தெரிகிறது, ஆனால் {slot} என்று பதிவேற்றப்பட்டது. சரியான கையை பதிவேற்றவும். குறிப்பு: உள்ளங்கை கேமராவை நோக்கி, விரல்கள் மேலே, பின் கேமரா பயன்படுத்தவும்.",
        "si": "❌ වැරදි අත: මෙය {other} අත්ලක් ලෙස පෙනේ, නමුත් {slot} ලෙස උඩුගත කර ඇත. නිවැරදි අත උඩුගත කරන්න. ඉඟිය: අත්ල කැමරාවට මුහුණලා, ඇඟිලි ඉහළට, පිටුපස කැමරාව භාවිතා කරන්න.",
    },
    "not_verified": {
        "en": "Left/right hand could not be verified for this photo. Please make sure the hand is in the correct slot.",
        "ta": "இந்தப் படத்தில் இடது/வலது கையை உறுதிப்படுத்த முடியவில்லை. கை சரியான இடத்தில் உள்ளதா என சரிபார்க்கவும்.",
        "si": "මෙම රූපයේ වම්/දකුණු අත තහවුරු කළ නොහැක. අත නිවැරදි ස්ථානයේ ඇත්දැයි පරීක්ෂා කරන්න.",
    },
    "roi": {
        "en": "Palm region (ROI)",
        "ta": "உள்ளங்கைப் பகுதி (ROI)",
        "si": "අත්ල කලාපය (ROI)",
    },
    "linemap": {
        "en": "Detected line map",
        "ta": "கண்டறியப்பட்ட கோடுகள்",
        "si": "හඳුනාගත් රේඛා",
    },
    "annotated": {
        "en": "Annotated palm",
        "ta": "குறிக்கப்பட்ட உள்ளங்கை",
        "si": "සලකුණු කළ අත්ල",
    },
    "detected": {
        "en": "Detected features",
        "ta": "கண்டறியப்பட்ட அம்சங்கள்",
        "si": "හඳුනාගත් ලක්ෂණ",
    },
    "no_line": {
        "en": "No line was detected with enough confidence.",
        "ta": "போதுமான நம்பிக்கையுடன் எந்த கோடும் கண்டறியப்படவில்லை.",
        "si": "ප්‍රමාණවත් විශ්වාසයකින් කිසිදු රේඛාවක් හඳුනාගත නොහැකි විය.",
    },
    "uncertain": {
        "en": "Uncertain / not detected",
        "ta": "உறுதியற்றவை / கண்டறியப்படாதவை",
        "si": "අවිනිශ්චිත / හඳුනාගත නොහැකි",
    },
    "minor": {
        "en": "Minor creases found",
        "ta": "கண்டறியப்பட்ட சிறு கோடுகள்",
        "si": "හඳුනාගත් කුඩා රේඛා",
    },
    "data_llm": {
        "en": "Data sent to the LLM",
        "ta": "LLM-க்கு அனுப்பப்படும் தரவு",
        "si": "LLM වෙත යවන දත්ත",
    },
    "both_needed": {
        "en": "At least one palm must be accepted before a report can be made. Check the red messages above, fix the photo, and press Analyze again.",
        "ta": "அறிக்கை உருவாக்குவதற்கு முன் குறைந்தது ஒரு உள்ளங்கை ஏற்கப்பட வேண்டும். மேலே உள்ள சிவப்பு செய்திகளைப் பார்த்து, படத்தை சரிசெய்து, மீண்டும் 'உள்ளங்கைகளை ஆய்வு செய்' அழுத்தவும்.",
        "si": "වාර්තාවක් සෑදීමට පෙර අවම වශයෙන් එක් අත්ලක් පිළිගත යුතුය. ඉහත රතු පණිවිඩ බලා, ඡායාරූපය නිවැරදි කර, නැවත 'අත්ල් විශ්ලේෂණය කරන්න' ඔබන්න.",
    },
    "gen_report": {
        "en": "Generate palm report",
        "ta": "அறிக்கையை உருவாக்கு",
        "si": "වාර්තාව සාදන්න",
    },
    "writing": {
        "en": "Writing the report...",
        "ta": "அறிக்கை எழுதப்படுகிறது...",
        "si": "වාර්තාව ලියමින්...",
    },
    "ai_failed": {
        "en": "The AI model failed, so a basic report is shown. Reason",
        "ta": "AI மாதிரி தோல்வியடைந்ததால் அடிப்படை அறிக்கை காட்டப்படுகிறது. காரணம்",
        "si": "AI ආකෘතිය අසාර්ථක වූ නිසා මූලික වාර්තාවක් පෙන්වයි. හේතුව",
    },
    "report_lang_changed": {
        "en": "This report is in another language. Press 'Generate palm report' to get it in the new language.",
        "ta": "இந்த அறிக்கை வேறு மொழியில் உள்ளது. புதிய மொழியில் பெற 'அறிக்கையை உருவாக்கு' அழுத்தவும்.",
        "si": "මෙම වාර්තාව වෙනත් භාෂාවකින් ඇත. නව භාෂාවෙන් ලබා ගැනීමට 'වාර්තාව සාදන්න' ඔබන්න.",
    },
    "knowledge_used": {
        "en": "Knowledge entries used (RAG sources)",
        "ta": "பயன்படுத்தப்பட்ட அறிவுக் குறிப்புகள் (RAG மூலங்கள்)",
        "si": "භාවිතා කළ දැනුම් සටහන් (RAG මූලාශ්‍ර)",
    },
    "mode": {"en": "Mode", "ta": "முறை", "si": "ක්‍රමය"},
    "gen_first": {
        "en": "Generate the palm report first (tab 2). The chatbot uses it as context.",
        "ta": "முதலில் அறிக்கையை உருவாக்கவும் (தாவல் 2). அரட்டை அதை அடிப்படையாகக் கொள்ளும்.",
        "si": "මුලින් වාර්තාව සාදන්න (ටැබ් 2). චැට්බොට් එය පදනම් කර ගනී.",
    },
    "chat_hint": {
        "en": "Ask a question about your report. Example: What does my heart line say?",
        "ta": "உங்கள் அறிக்கையைப் பற்றி கேளுங்கள். எ.கா: என் இதயக் கோடு என்ன சொல்கிறது?",
        "si": "ඔබේ වාර්තාව ගැන අසන්න. උදා: මගේ හදවත් රේඛාව කුමක් කියයිද?",
    },
    "chat_input": {
        "en": "Ask about your palm reading...",
        "ta": "உங்கள் கைரேகை அறிக்கை பற்றி கேளுங்கள்...",
        "si": "ඔබේ අත්ල් වාර්තාව ගැන අසන්න...",
    },
    "thinking": {"en": "Thinking...", "ta": "யோசிக்கிறது...", "si": "සිතමින්..."},
    "status": {
        "en": "System status",
        "ta": "கணினி நிலை",
        "si": "පද්ධති තත්ත්වය",
    },
    "key_found": {
        "en": "LLM: API key found",
        "ta": "LLM: API key கிடைத்தது",
        "si": "LLM: API key හමු විය",
    },
    "key_missing": {
        "en": "LLM: no API key. Offline mode (knowledge base only).",
        "ta": "LLM: API key இல்லை. ஆஃப்லைன் முறை.",
        "si": "LLM: API key නැත. ඕෆ්ලයින් ක්‍රමය.",
    },
    "kb_loaded": {
        "en": "Knowledge entries loaded",
        "ta": "ஏற்றப்பட்ட அறிவுக் குறிப்புகள்",
        "si": "පූරණය කළ දැනුම් සටහන්",
    },
    "disclaimer": {
        "en": "Palmistry is traditional and NOT scientific. For entertainment only.",
        "ta": "கைரேகை சாஸ்திரம் பாரம்பரியமானது, அறிவியல் அல்ல. பொழுதுபோக்கிற்கு மட்டும்.",
        "si": "හස්ත රේඛා ශාස්ත්‍රය සාම්ප්‍රදායික වන අතර විද්‍යාත්මක නොවේ. විනෝදය සඳහා පමණි.",
    },
    "language": {"en": "Language", "ta": "மொழி", "si": "භාෂාව"},
    "background": {
        "en": "Show background image",
        "ta": "பின்னணி படத்தைக் காட்டு",
        "si": "පසුබිම් රූපය පෙන්වන්න",
    },
    "not_valid_image": {
        "en": "This file is not a valid image.",
        "ta": "இந்தக் கோப்பு சரியான படம் அல்ல.",
        "si": "මෙම ගොනුව වලංගු රූපයක් නොවේ.",
    },
    "one_palm_note": {
        "en": "Only one palm was accepted. The report still works, but a left-vs-right comparison is not possible.",
        "ta": "ஒரு உள்ளங்கை மட்டுமே ஏற்கப்பட்டது. அறிக்கை உருவாக்கலாம், ஆனால் இடது-வலது ஒப்பீடு சாத்தியமில்லை.",
        "si": "එක් අත්ලක් පමණක් පිළිගන්නා ලදී. වාර්තාව සෑදිය හැකි නමුත් වම්-දකුණු සැසඳීමක් කළ නොහැක.",
    },
    "upload_hint": {
        "en": "Upload at least one palm photo. Upload both for a left-vs-right comparison.",
        "ta": "குறைந்தது ஒரு உள்ளங்கைப் படத்தை பதிவேற்றவும். இடது-வலது ஒப்பீட்டிற்கு இரண்டையும் பதிவேற்றவும்.",
        "si": "අවම වශයෙන් එක් අත්ල ඡායාරූපයක් උඩුගත කරන්න. වම්-දකුණු සැසඳීමට දෙකම උඩුගත කරන්න.",
    },
    "not_uploaded": {
        "en": "No photo was uploaded for this hand.",
        "ta": "இந்தக் கைக்கு எந்தப் படமும் பதிவேற்றப்படவில்லை.",
        "si": "මෙම අත සඳහා ඡායාරූපයක් උඩුගත කර නැත.",
    },
    "file_too_big": {
        "en": "This file is too large (maximum 20 MB). Please use a smaller photo.",
        "ta": "இந்தக் கோப்பு மிகப் பெரியது (அதிகபட்சம் 20 MB). சிறிய படத்தைப் பயன்படுத்தவும்.",
        "si": "මෙම ගොනුව ඉතා විශාලයි (උපරිම 20 MB). කරුණාකර කුඩා ඡායාරූපයක් භාවිතා කරන්න.",
    },
    "fallback_warning": {
        "en": "The backup skin-colour detector was used instead of MediaPipe. It is less reliable, so check the result carefully.",
        "ta": "MediaPipe-க்கு பதிலாக காப்பு தோல்நிற கண்டறிதல் பயன்படுத்தப்பட்டது. இது நம்பகத்தன்மை குறைவானது; முடிவை கவனமாகச் சரிபார்க்கவும்.",
        "si": "MediaPipe වෙනුවට උපස්ථ සම වර්ණ හඳුනාගැනීම භාවිතා කරන ලදී. එය අඩු විශ්වාසදායකය; ප්‍රතිඵලය ප්‍රවේශමෙන් පරීක්ෂා කරන්න.",
    },
    "candidate_note": {
        "en": "Line names are estimates from position and direction. They are candidates, not proven identification.",
        "ta": "கோடுகளின் பெயர்கள் இடம் மற்றும் திசையிலிருந்து செய்யப்பட்ட மதிப்பீடுகள். அவை சாத்தியமான பெயர்கள் மட்டுமே; உறுதிப்படுத்தப்பட்ட அடையாளம் அல்ல.",
        "si": "රේඛා නම් පිහිටීම සහ දිශාව අනුව කළ ඇස්තමේන්තු වේ. ඒවා හැකි නම් පමණි; තහවුරු කළ හඳුනාගැනීම් නොවේ.",
    },
    "detector_unavailable": {
        "en": "The MediaPipe hand model could not start. The less reliable backup detector will be used.",
        "ta": "MediaPipe கை மாதிரியைத் தொடங்க முடியவில்லை. நம்பகத்தன்மை குறைவான காப்பு கண்டறிதல் பயன்படுத்தப்படும்.",
        "si": "MediaPipe අත් ආකෘතිය ආරම්භ කළ නොහැකි විය. අඩු විශ්වාසදායක උපස්ථ හඳුනාගැනීම භාවිතා කරනු ඇත.",
    },
    "analysis_failed": {
        "en": "The image could not be analysed. Please try another photo.",
        "ta": "படத்தை ஆய்வு செய்ய முடியவில்லை. வேறு படத்தை முயற்சிக்கவும்.",
        "si": "රූපය විශ්ලේෂණය කළ නොහැකි විය. කරුණාකර වෙනත් ඡායාරූපයක් උත්සාහ කරන්න.",
    },
}


def t(key, lang="en"):
    """Get a text in the chosen language. Falls back to English."""
    entry = TEXT.get(key, {})
    return entry.get(lang) or entry.get("en") or key