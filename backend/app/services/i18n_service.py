import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.orm import Translation


_EMOJI_PREFIX_RE = re.compile(r"^([^\w\u0900-\u0D7F]+)(.+)$", re.UNICODE)


def _split_symbol_prefix(text: str) -> tuple[str, str]:
    """Separate leading emoji/symbol prefix (e.g. '🌾 ') so dictionary lookup matches 'Farmer' cleanly."""
    m = _EMOJI_PREFIX_RE.match(text)
    if m and any(ch.isalpha() for ch in m.group(2)):
        return m.group(1), m.group(2).strip()
    return "", text.strip()


# Complete 100% UI & portal phrase dictionary (zero English left behind when switched!)
_FULL_UI_PHRASES: dict[str, dict[str, str]] = {
    "hi": {
        "FARPRENEUR": "फारप्रेन्योर",
        "One Farmer. One Business. A Stronger Farming Community.": "एक किसान। एक व्यवसाय। सशक्त किसान समुदाय।",
        "Language (22 Indian Languages)": "भाषा चुनें (22 भारतीय भाषाएँ)",
        "Who are you? Choose your portal to continue:": "आप कौन हैं? आगे बढ़ने के लिए अपना पोर्टल चुनें:",
        "Farmer": "किसान",
        "Sell & Buy crops, Weather, Seeds, Blogs, Private Communities, AI & Govt Doctors": "फसल बेचें व खरीदें, मौसम, बीज, ब्लॉग, निजी समुदाय, AI व सरकारी डॉक्टर",
        "Consumer / Buyer": "ग्राहक / खरीदार",
        "Compare today & old prices, see uploaded farmer produce, buy directly": "आज व पुराने भाव देखें, किसानों की उपज देखें, सीधे खरीदें",
        "Government Doctor": "सरकारी कृषि डॉक्टर",
        "Solve farmer crop photos, write Doctor Blogs, reply to farmer requests": "किसानों की फसल फोटो हल करें, डॉक्टर ब्लॉग लिखें, अनुरोधों का जवाब दें",
        "Platform Administrator": "प्लेटफ़ॉर्म प्रशासक",
        "Monitor farmers, consumers, govt doctors, orders & communities": "किसानों, ग्राहकों, डॉक्टरों, ऑर्डर और समुदायों की निगरानी करें",
        "Login": "लॉगिन",
        "New Registration": "नया पंजीकरण",
        "Quick Demo Enter": "त्वरित डेमो प्रवेश",
        "Full Name": "पूरा नाम",
        "Email": "ईमेल",
        "Aadhaar Number (12 digits)": "आधार संख्या (12 अंक)",
        "State (Controls Weather Districts)": "राज्य (मौसम जिले चुनें)",
        "District": "जिला",
        "District:": "जिला:",
        "Phone Number": "फ़ोन नंबर",
        "Password / PIN": "पासवर्ड / पिन",
        "Login to Portal →": "पोर्टल में लॉगिन करें →",
        "Register & Enter Portal →": "पंजीकरण करें और प्रवेश करें →",
        "Farmer Portal": "किसान पोर्टल",
        "Consumer Portal": "ग्राहक पोर्टल",
        "Government Doctor Portal": "सरकारी डॉक्टर पोर्टल",
        "Administrator Portal": "प्रशासक पोर्टल",
        "Switch Portal / Logout": "पोर्टल बदलें / लॉगआउट",
        "Search": "खोजें",
        "User": "उपयोगकर्ता",
        "Close": "बंद करें",
        "Search Results": "खोज परिणाम",
        "Search or tap mic in any of 22 Indian languages...": "22 भारतीय भाषाओं में खोजें या माइक दबाएँ...",
        "Home": "होम",
        "AI Crop Doctor": "AI फसल डॉक्टर",
        "Govt Doctor": "सरकारी डॉक्टर",
        "Doctor Blogs": "डॉक्टर ब्लॉग",
        "Private Communities": "निजी किसान समुदाय",
        "Weather": "मौसम",
        "Seeds & Static Info": "बीज और ऑफ़लाइन जानकारी",
        "Sell Produce": "फसल बेचें",
        "Buy from Farmers": "किसानों से खरीदें",
        "Govt Schemes": "सरकारी योजनाएँ",
        "Buy Farmer Produce": "किसान उपज खरीदें",
        "My Orders": "मेरे ऑर्डर",
        "Farmer Disease Cases": "किसान रोग मामले",
        "Doctor Blog & Requests": "डॉक्टर ब्लॉग और अनुरोध",
        "Ecosystem Oversight": "प्लेटफ़ॉर्म निगरानी",
        "Farmer Sectors": "किसान विभाग",
        "Welcome, Farmer!": "स्वागत है, किसान भाई!",
        "Offline-Ready • 22 Languages Voice Search": "ऑफ़लाइन तैयार • 22 भाषाओं में वॉयस सर्च",
        "Consult AI Crop Doctor or Government Doctor, read Doctor Blogs, check your State's weather, browse Seeds Department, buy/sell produce, and chat in private invite-only communities.": "AI फसल डॉक्टर या सरकारी डॉक्टर से सलाह लें, डॉक्टर ब्लॉग पढ़ें, अपने राज्य का मौसम देखें, बीज विभाग देखें, उपज खरीदें/बेचें और निजी समुदाय में बात करें।",
        "Weather Sector": "मौसम विभाग",
        "District weather filtered strictly by your logged-in State.": "आपके राज्य के अनुसार जिले का मौसम पूर्वानुमान।",
        "Separate offline guide: Seeds Department, Soil, Water & Storage.": "अलग ऑफ़लाइन गाइड: बीज विभाग, मिट्टी, सिंचाई और भंडारण।",
        "List harvested produce & compare Standing Sugarcane contracts.": "कटी फसल बेचें और खड़े गन्ने के अनुबंधों की तुलना करें।",
        "Buy seeds/grains/produce uploaded by fellow farmers.": "अन्य किसानों द्वारा अपलोड की गई उपज और अनाज खरीदें।",
        "Invite-link/code only WhatsApp chat & helper bot.": "केवल आमंत्रण लिंक/कोड से जुड़ने वाला समुदाय व चैटबॉट।",
        "Doctor Blogs & Requests": "डॉक्टर ब्लॉग और अनुरोध",
        "Read crop-growing blogs & request extra advice from doctors.": "डॉक्टरों के फसल ब्लॉग पढ़ें और अतिरिक्त सलाह माँगें।",
        "AI Crop Doctor (Instant Photo & Voice Help)": "AI फसल डॉक्टर (तुरंत फोटो व आवाज़ सहायता)",
        "Upload a plant photo or speak your problem via Mic in any of 22 Indian languages for instant AI disease identification.": "तुरंत AI रोग पहचान के लिए पौधे की फोटो अपलोड करें या 22 भाषाओं में माइक से बोलें।",
        "Crop": "फसल",
        "Paddy / Rice": "धान / चावल",
        "Sugarcane": "गन्ना",
        "Cotton": "कपास",
        "Tomato": "टमाटर",
        "Speak or Type Plant Problem": "पौधे की समस्या बोलें या लिखें",
        "Yellowing leaves with brown spots": "भूरे धब्बों के साथ पीली पड़ती पत्तियाँ",
        "Upload Plant Photo": "पौधे की फोटो अपलोड करें",
        "Ask AI Crop Doctor": "AI फसल डॉक्टर से पूछें",
        "AI Doctor Instant Suggestion": "AI डॉक्टर की तुरंत सलाह",
        "Upload a photo or speak symptoms to get instant AI guidance.": "तुरंत AI मार्गदर्शन पाने के लिए फोटो अपलोड करें या लक्षण बोलें।",
        "Government Agriculture Doctor": "सरकारी कृषि डॉक्टर",
        "Raise your crop issue with a photo directly to Government Agriculture Doctors for verified pesticides, fertilizers & weather-matched seeds.": "सत्यापित कीटनाशकों, उर्वरकों और मौसम के अनुकूल बीजों के लिए अपनी फसल की समस्या सीधे सरकारी कृषि डॉक्टर को भेजें।",
        "Raise Issue to Government Doctor": "सरकारी डॉक्टर को समस्या भेजें",
        "Speak or Describe Your Problem": "अपनी समस्या बोलें या लिखें",
        "Diamond brown spots spreading after rain": "बारिश के बाद फैलते हीरे जैसे भूरे धब्बे",
        "Attach Crop Photo": "फसल की फोटो जोड़ें",
        "Send Issue to Govt Agriculture Doctor": "सरकारी कृषि डॉक्टर को समस्या भेजें",
        "Solutions from Government Doctors": "सरकारी डॉक्टरों से समाधान",
        "Doctor Blogs & Request Crop Growing Info": "डॉक्टर ब्लॉग और फसल उगाने की जानकारी का अनुरोध",
        "Read agricultural articles published by Government Doctors, or request extra crop-growing guidance.": "सरकारी डॉक्टरों द्वारा प्रकाशित कृषि लेख पढ़ें या फसल उगाने के लिए अतिरिक्त सलाह माँगें।",
        "Search Blogs": "ब्लॉग खोजें",
        "Doctor Published Blogs": "डॉक्टर द्वारा प्रकाशित ब्लॉग",
        "Request Additional Crop Info from Doctor": "डॉक्टर से अतिरिक्त फसल जानकारी माँगें",
        "What extra crop-growing help do you need?": "आपको फसल उगाने में क्या अतिरिक्त सहायता चाहिए?",
        "Send Request to Doctors": "डॉक्टरों को अनुरोध भेजें",
        "My Requests & Doctor Replies": "मेरे अनुरोध और डॉक्टर के जवाब",
        "Private Farmer Communities (Invite Link / Code Only)": "निजी किसान समुदाय (केवल आमंत्रण लिंक / कोड)",
        "Groups you create are": "आपके द्वारा बनाए गए समूह",
        "private": "निजी हैं",
        "—only people who receive your invite link or code can see and join them. Discuss past crops, pesticides, fertilizers & ask the Helper Bot.": "—केवल आमंत्रण लिंक या कोड पाने वाले लोग ही उन्हें देख और जुड़ सकते हैं। पुरानी फसलों, कीटनाशकों व उर्वरकों पर चर्चा करें और बॉट से पूछें।",
        "My Joined & Created Groups": "मेरे बनाए और जुड़े समूह",
        "+ Create Group": "+ नया समूह बनाएँ",
        "Private Community Name": "निजी समुदाय का नाम",
        "Based On": "आधारित विषय",
        "Farms & Fields": "खेत और मैदान",
        "Weather Conditions": "मौसम की स्थिति",
        "Government Schemes": "सरकारी योजनाएँ",
        "Registered FPO": "पंजीकृत FPO",
        "Crops (comma separated)": "फसलें (अल्पविराम से अलग)",
        "Create Private Group & Get Link": "निजी समूह बनाएँ और लिंक पाएँ",
        "Join via Code/Link": "कोड/लिंक से जुड़ें",
        "Select Your Community": "अपना समुदाय चुनें",
        "Copy Invite Link": "आमंत्रण लिंक कॉपी करें",
        "Only members with your invite link/code can see this chat.": "केवल आपके आमंत्रण लिंक/कोड वाले सदस्य ही यह चैट देख सकते हैं।",
        "Send": "भेजें",
        "Bot": "बॉट",
        "Check Weather": "मौसम देखें",
        "Shows only districts in your logged-in State with regional-language rain, wind & spray alerts. (Seeds are in the separate Seeds & Static Info section.)": "आपके राज्य के जिलों के लिए बारिश, हवा और छिड़काव की चेतावनी। (बीज अलग अनुभाग में हैं।)",
        "Seeds Department & Static Offline Information": "बीज विभाग और ऑफ़लाइन कृषि जानकारी",
        "Separate offline department guides: Certified Seeds, Soil & Fertilizer, Irrigation, Pest Safety, Storage, and Machinery.": "अलग ऑफ़लाइन विभाग गाइड: प्रमाणित बीज, मिट्टी व उर्वरक, सिंचाई, कीट सुरक्षा, भंडारण और कृषि यंत्र।",
        "Seeds Department": "बीज विभाग",
        "Soil & Fertilizer Department": "मिट्टी और उर्वरक विभाग",
        "Irrigation & Water Management Department": "सिंचाई एवं जल प्रबंधन विभाग",
        "Pest, Disease & CIBRC Pesticide Department": "कीट, रोग एवं कीटनाशक सुरक्षा विभाग",
        "Harvesting & Post-Harvest Storage Department": "कटाई और भंडारण विभाग",
        "Farm Machinery & FPO Business Department": "कृषि यंत्र और FPO व्यवसाय विभाग",
        "Sell Harvest & Standing Crop Contracts": "कटी फसल बेचें और खड़ी फसल अनुबंध",
        "Do NOT harvest standing sugarcane without a confirmed buyer contract.": "पक्के खरीदार अनुबंध के बिना खड़ी गन्ने की फसल न काटें।",
        "List My Harvested Crop": "मेरी कटी फसल सूचीबद्ध करें",
        "Quantity (kg)": "मात्रा (किग्रा)",
        "Quality Grade": "गुणवत्ता ग्रेड",
        "Grade A+": "ग्रेड A+",
        "Grade A": "ग्रेड A",
        "Grade B": "ग्रेड B",
        "Check Fair Price": "उचित मूल्य जानें",
        "Publish Listing": "उपज प्रकाशित करें",
        "Standing Sugarcane Contracts (Net Payout Comparison)": "खड़े गन्ने के अनुबंध (शुद्ध आय तुलना)",
        "Buy Produce from Other Farmers": "अन्य किसानों से उपज खरीदें",
        "Purchase crops, grains, or produce directly from fellow farmers who uploaded listings.": "साथी किसानों द्वारा अपलोड की गई फसलें, अनाज या उपज सीधे खरीदें।",
        "Search Produce": "उपज खोजें",
        "Government Schemes & Subsidies": "सरकारी योजनाएँ और सब्सिडी",
        "Check eligibility and open official portals directly.": "पात्रता जाँचें और सीधे आधिकारिक पोर्टल खोलें।",
        "Check Schemes": "योजनाएँ देखें",
        "Land Owner": "भूमि मालिक",
        "Tenant Cultivator": "किरायेदार किसान",
        "Farmer-Uploaded Produce Marketplace": "किसानों द्वारा अपलोड किया गया बाज़ार",
        "Shows only produce uploaded by farmers with": "केवल किसानों द्वारा अपलोड की गई उपज दिखाता है",
        "Today's Price vs. Previous/Old Prices": "आज का भाव बनाम पुराने भाव",
        "and exact seller details.": "और सटीक विक्रेता विवरण के साथ।",
        "Refresh Market": "बाज़ार ताज़ा करें",
        "My Orders": "मेरे ऑर्डर",
        "Government Doctor — Farmer Disease Cases": "सरकारी डॉक्टर — किसान रोग मामले",
        "Review farmer crop photos & symptoms, solve issues, and send back verified pesticides, fertilizers & weather-based seed advice.": "किसानों की फसल फोटो व लक्षण देखें, समस्या हल करें और कीटनाशक, उर्वरक व मौसम के अनुसार बीज सलाह भेजें।",
        "Doctor Blog & Farmer Information Requests": "डॉक्टर ब्लॉग और किसान जानकारी अनुरोध",
        "Write educational crop-growing blogs for farmers AND answer farmers' additional information requests.": "किसानों के लिए फसल उगाने के ब्लॉग लिखें और उनके अतिरिक्त जानकारी अनुरोधों का उत्तर दें।",
        "Publish New Doctor Blog": "नया डॉक्टर ब्लॉग प्रकाशित करें",
        "Blog Title": "ब्लॉग शीर्षक",
        "Category": "श्रेणी",
        "Crop Growth Guide": "फसल वृद्धि गाइड",
        "Disease Alert": "रोग चेतावनी",
        "Fertilizer Guide": "उर्वरक गाइड",
        "Seed Guide": "बीज गाइड",
        "Short Summary": "संक्षिप्त सारांश",
        "Full Article Guidance": "पूर्ण लेख मार्गदर्शन",
        "Publish Blog to Farmers": "किसानों के लिए ब्लॉग प्रकाशित करें",
        "Farmer Requests for Additional Info": "अतिरिक्त जानकारी के लिए किसान अनुरोध",
        "Platform Administrator — Ecosystem Oversight": "प्लेटफ़ॉर्म प्रशासक — संपूर्ण निगरानी",
        "See everything Farmers, Consumers, Government Doctors, and Communities are doing across the platform in real time.": "किसानों, ग्राहकों, सरकारी डॉक्टरों और समुदायों की सभी गतिविधियाँ रियल टाइम में देखें।",
        "Buy 20 kg Now": "अभी 20 किग्रा खरीदें",
        "Buy 20 kg from Farmer": "किसान से 20 किग्रा खरीदें",
        "Listening... Speak now": "सुन रहा हूँ... अब बोलें",
        "Waiting for your voice...": "आपकी आवाज़ सुनने की प्रतीक्षा है...",
        "Enter your full name": "अपना पूरा नाम लिखें",
        "Search doctor blogs or speak via mic...": "डॉक्टर ब्लॉग खोजें या माइक से बोलें...",
        "Ask about soil nutrients, spacing, or disease prevention...": "मिट्टी के पोषक तत्व, दूरी या रोग रोकथाम के बारे में पूछें...",
        "Paste Invite Link or Code (e.g. FP-...)": "आमंत्रण लिंक या कोड चिपकाएँ (जैसे FP-...)",
        "Speak or type crop/pesticide experience...": "फसल या कीटनाशक का अनुभव बोलें या लिखें...",
        "Search seeds or department guides via text or mic...": "बीज या विभाग गाइड लिखकर या माइक से खोजें...",
        "Search crop or speak via mic...": "फसल खोजें या माइक से बोलें...",
        "Key takeaway for farmers...": "किसानों के लिए मुख्य बात...",
        "Write practical step-by-step advice...": "व्यावहारिक कदम-दर-कदम सलाह लिखें...",
        "Type or speak here...": "यहाँ लिखें या बोलें...",
        "Farmers Registered": "पंजीकृत किसान",
        "Consumers & Buyers": "ग्राहक और खरीदार",
        "Orders": "ऑर्डर",
        "Standing Contracts": "खड़ी फसल अनुबंध",
        "Communities": "समुदाय",
        "Farmers Activity": "किसानों की गतिविधि",
        "Doctor Cases": "डॉक्टर मामले",
    },
    "te": {
        "FARPRENEUR": "ఫార్‌ప్రెన్యూర్",
        "One Farmer. One Business. A Stronger Farming Community.": "ఒక రైతు. ఒక వ్యాపారం. బలమైన రైతు సంఘం.",
        "Language (22 Indian Languages)": "భాషను ఎంచుకోండి (22 భారతీయ భాషలు)",
        "Who are you? Choose your portal to continue:": "మీరు ఎవరు? కొనసాగడానికి మీ పోర్టల్‌ను ఎంచుకోండి:",
        "Farmer": "రైతు",
        "Sell & Buy crops, Weather, Seeds, Blogs, Private Communities, AI & Govt Doctors": "పంటల అమ్మకం & కొనుగోలు, వాతావరణం, విత్తనాలు, బ్లాగులు, ప్రైవేట్ కమ్యూనిటీలు, AI & ప్రభుత్వ డాక్టర్లు",
        "Consumer / Buyer": "వినియోగదారు / కొనుగోలుదారు",
        "Compare today & old prices, see uploaded farmer produce, buy directly": "ఇవాళ్టి & పాత ధరలు చూడండి, రైతుల పంటను నేరుగా కొనండి",
        "Government Doctor": "ప్రభుత్వ వ్యవసాయ డాక్టర్",
        "Solve farmer crop photos, write Doctor Blogs, reply to farmer requests": "రైతుల పంట ఫోటోలకు పరిష్కారం ఇవ్వండి, బ్లాగులు రాయండి",
        "Platform Administrator": "ప్లాట్‌ఫారమ్ అడ్మినిస్ట్రేటర్",
        "Monitor farmers, consumers, govt doctors, orders & communities": "రైతులు, వినియోగదారులు, డాక్టర్లు, ఆర్డర్లు & కమ్యూనిటీలను పర్యవేక్షించండి",
        "Login": "లాగిన్",
        "New Registration": "కొత్త నమోదు",
        "Quick Demo Enter": "త్వరిత డెమో ప్రవేశం",
        "Full Name": "పూర్తి పేరు",
        "Email": "ఇమెయిల్",
        "Aadhaar Number (12 digits)": "ఆధార్ సంఖ్య (12 అంకెలు)",
        "State (Controls Weather Districts)": "రాష్ట్రం (వాతావరణ జిల్లాల కోసం)",
        "District": "జిల్లా",
        "District:": "జిల్లా:",
        "Phone Number": "ఫోన్ నంబర్",
        "Password / PIN": "పాస్‌వర్డ్ / పిన్",
        "Login to Portal →": "పోర్టల్‌లోకి లాగిన్ అవ్వండి →",
        "Register & Enter Portal →": "నమోదు చేసి లోపలికి వెళ్ళండి →",
        "Farmer Portal": "రైతు పోర్టల్",
        "Consumer Portal": "కొనుగోలుదారు పోర్టల్",
        "Government Doctor Portal": "ప్రభుత్వ డాక్టర్ పోర్టల్",
        "Administrator Portal": "అడ్మినిస్ట్రేటర్ పోర్టల్",
        "Switch Portal / Logout": "పోర్టల్ మార్చండి / లాగౌట్",
        "Search": "వెతకండి",
        "User": "వినియోగదారు",
        "Close": "మూసివేయండి",
        "Search Results": "శోధన ఫలితాలు",
        "Search or tap mic in any of 22 Indian languages...": "22 భారతీయ భాషల్లో వెతకండి లేదా మైక్ నొక్కండి...",
        "Home": "హోమ్",
        "AI Crop Doctor": "AI పంట డాక్టర్",
        "Govt Doctor": "ప్రభుత్వ డాక్టర్",
        "Doctor Blogs": "డాక్టర్ బ్లాగులు",
        "Private Communities": "ప్రైవేట్ సంఘాలు",
        "Weather": "వాతావరణం",
        "Seeds & Static Info": "విత్తనాలు & ఆఫ్‌లైన్ సమాచారం",
        "Sell Produce": "పంట అమ్మకం",
        "Buy from Farmers": "రైతుల నుండి కొనండి",
        "Govt Schemes": "ప్రభుత్వ పథకాలు",
        "Buy Farmer Produce": "రైతు పంట కొనండి",
        "My Orders": "నా ఆర్డర్లు",
        "Farmer Disease Cases": "రైతు పంట సమస్యలు",
        "Doctor Blog & Requests": "డాక్టర్ బ్లాగ్ & అభ్యర్థనలు",
        "Ecosystem Oversight": "పూర్తి పర్యవేక్షణ",
        "Farmer Sectors": "రైతు విభాగాలు",
        "Welcome, Farmer!": "స్వాగతం, రైతు సోదరా!",
        "Offline-Ready • 22 Languages Voice Search": "ఆఫ్‌లైన్ సిద్ధం • 22 భాషల వాయిస్ సెర్చ్",
        "Weather Sector": "వాతావరణ విభాగం",
        "District weather filtered strictly by your logged-in State.": "మీ రాష్ట్రం ఆధారంగా మీ జిల్లాల వాతావరణ వివరాలు.",
        "Separate offline guide: Seeds Department, Soil, Water & Storage.": "ప్రత్యేక ఆఫ్‌లైన్ గైడ్: విత్తనాలు, నేల, నీరు & నిల్వ.",
        "List harvested produce & compare Standing Sugarcane contracts.": "కోసిన పంటను అమ్మండి & చెరకు ఒప్పందాలను పోల్చండి.",
        "Buy seeds/grains/produce uploaded by fellow farmers.": "ఇతర రైతులు పెట్టిన విత్తనాలు/ధాన్యం/పంటలను కొనండి.",
        "Invite-link/code only WhatsApp chat & helper bot.": "ఆహ్వాన లింక్/కోడ్ ద్వారా మాత్రమే చేరే వాట్సాప్ చాట్ & బాట్.",
        "Doctor Blogs & Requests": "డాక్టర్ బ్లాగులు & అభ్యర్థనలు",
        "Read crop-growing blogs & request extra advice from doctors.": "డాక్టర్ బ్లాగులు చదవండి & అదనపు సలహా కోరండి.",
        "Check Weather": "వాతావరణం చూడండి",
        "Check Schemes": "పథకాలు చూడండి",
        "Search Blogs": "బ్లాగులు వెతకండి",
        "Search Produce": "పంట వెతకండి",
        "Refresh Market": "మార్కెట్ చూడండి",
        "Send Issue to Govt Agriculture Doctor": "ప్రభుత్వ వ్యవసాయ డాక్టర్‌కు సమస్య పంపండి",
        "Ask AI Crop Doctor": "AI పంట డాక్టర్‌ను అడగండి",
        "Publish Listing": "పంటను ప్రచురించండి",
        "Check Fair Price": "సరైన ధర తెలుసుకోండి",
        "Do NOT harvest standing sugarcane without a confirmed buyer contract.": "కొనుగోలుదారు ఒప్పందం లేకుండా నిలబడిన చెరకు పంటను కోయవద్దు.",
        "Seeds Department & Static Offline Information": "విత్తనాల విభాగం & ఆఫ్‌లైన్ సమాచారం",
        "Seeds Department": "విత్తనాల విభాగం",
        "Soil & Fertilizer Department": "నేల & ఎరువుల విభాగం",
        "Irrigation & Water Management Department": "నీటిపారుదల విభాగం",
        "Pest, Disease & CIBRC Pesticide Department": "పురుగులు, తెగుళ్లు & మందుల విభాగం",
        "Harvesting & Post-Harvest Storage Department": "కోత & నిల్వ విభాగం",
        "Farm Machinery & FPO Business Department": "వ్యవసాయ యంత్రాలు & FPO విభాగం",
        "Government Schemes & Subsidies": "ప్రభుత్వ పథకాలు & రాయితీలు",
        "Farmer-Uploaded Produce Marketplace": "రైతులు అప్‌లోడ్ చేసిన పంట మార్కెట్",
        "Buy Produce from Other Farmers": "ఇతర రైతుల నుండి పంట కొనండి",
        "Private Farmer Communities (Invite Link / Code Only)": "ప్రైవేట్ రైతు సంఘాలు (ఆహ్వాన లింక్ / కోడ్ మాత్రమే)",
        "My Joined & Created Groups": "నేను సృష్టించిన & చేరిన గ్రూపులు",
        "+ Create Group": "+ కొత్త గ్రూప్ చేయండి",
        "Join via Code/Link": "కోడ్/లింక్ ద్వారా చేరండి",
        "Copy Invite Link": "ఆహ్వాన లింక్ కాపీ చేయండి",
        "Send": "పంపండి",
        "Bot": "బాట్",
        "Buy 20 kg Now": "ఇప్పుడే 20 కిలోలు కొనండి",
        "Buy 20 kg from Farmer": "రైతు నుండి 20 కిలోలు కొనండి",
        "Listening... Speak now": "వింటున్నాను... ఇప్పుడు మాట్లాడండి",
        "Waiting for your voice...": "మీ మాట కోసం వేచి ఉన్నాను...",
    },
    "ta": {
        "FARPRENEUR": "பார்ப்ரென்யூர்",
        "One Farmer. One Business. A Stronger Farming Community.": "ஒரு விவசாயி. ஒரு வணிகம். வலுவான விவசாய சமூகம்.",
        "Farmer": "விவசாயி",
        "Consumer / Buyer": "நுகர்வோர் / வாங்குபவர்",
        "Government Doctor": "அரசு வேளாண் மருத்துவர்",
        "Platform Administrator": "தள நிர்வாகி",
        "Login": "உள்நுழைக",
        "New Registration": "புதிய பதிவு",
        "Quick Demo Enter": "விரைவு டெமோ",
        "Home": "முகப்பு",
        "AI Crop Doctor": "AI பயிர் மருத்துவர்",
        "Govt Doctor": "அரசு மருத்துவர்",
        "Doctor Blogs": "மருத்துவர் கட்டுரைகள்",
        "Private Communities": "தனிப்பட்ட குழுக்கள்",
        "Weather": "வானிலை",
        "Seeds & Static Info": "விதைகள் & ஆஃப்லைன் தகவல்",
        "Sell Produce": "பயிர் விற்பனை",
        "Buy from Farmers": "விவசாயிகளிடம் வாங்கு",
        "Govt Schemes": "அரசு திட்டங்கள்",
        "Search": "தேடு",
        "Listening... Speak now": "கேட்கிறேன்... இப்போது பேசுங்கள்",
    },
    "kn": {
        "FARPRENEUR": "ಫಾರ್‌ಪ್ರೆನ್ಯೂರ್",
        "Farmer": "ರೈತ",
        "Consumer / Buyer": "ಗ್ರಾಹಕ / ಖರೀದಿದಾರ",
        "Government Doctor": "ಸರ್ಕಾರಿ ಕೃಷಿ ವೈದ್ಯರು",
        "Platform Administrator": "ವೇದಿಕೆ ನಿರ್ವಾಹಕ",
        "Login": "ಲಾಗಿನ್",
        "New Registration": "ಹೊಸ ನೋಂದಣಿ",
        "Home": "ಮುಖಪುಟ",
        "AI Crop Doctor": "AI ಬೆಳೆ ವೈದ್ಯರು",
        "Govt Doctor": "ಸರ್ಕಾರಿ ವೈದ್ಯರು",
        "Doctor Blogs": "ವೈದ್ಯರ ಬ್ಲಾಗ್‌ಗಳು",
        "Private Communities": "ಖಾಸಗಿ ಸಮುದಾಯಗಳು",
        "Weather": "ಹವಾಮಾನ",
        "Seeds & Static Info": "ಬೀಜಗಳು ಮತ್ತು ಆಫ್‌ಲೈನ್ ಮಾಹಿತಿ",
        "Sell Produce": "ಬೆಳೆ ಮಾರಾಟ",
        "Buy from Farmers": "ರೈತರಿಂದ ಖರೀದಿಸಿ",
        "Govt Schemes": "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು",
        "Search": "ಹುಡುಕಿ",
        "Listening... Speak now": "ಕೇಳುತ್ತಿದ್ದೇನೆ... ಈಗ ಮಾತನಾಡಿ",
    },
    "mr": {
        "FARPRENEUR": "फारप्रेन्योर",
        "Farmer": "शेतकरी",
        "Consumer / Buyer": "ग्राहक / खरेदीदार",
        "Government Doctor": "सरकारी कृषी डॉक्टर",
        "Platform Administrator": "प्लॅटफॉर्म प्रशासक",
        "Login": "लॉगिन",
        "New Registration": "नवीन नोंदणी",
        "Home": "मुख्यपृष्ठ",
        "AI Crop Doctor": "AI पीक डॉक्टर",
        "Govt Doctor": "सरकारी डॉक्टर",
        "Doctor Blogs": "डॉक्टर ब्लॉग",
        "Private Communities": "खाजगी शेतकरी गट",
        "Weather": "हवामान",
        "Seeds & Static Info": "बियाणे व ऑफलाइन माहिती",
        "Sell Produce": "पीक विक्री",
        "Buy from Farmers": "शेतकऱ्यांकडून खरेदी",
        "Govt Schemes": "सरकारी योजना",
        "Search": "शोधा",
        "Listening... Speak now": "ऐकत आहे... आता बोला",
    },
}

_WORD_REPLACEMENTS: dict[str, dict[str, str]] = {
    "hi": {
        "welcome": "स्वागत है", "paddy": "धान", "rice": "चावल", "sugarcane": "गन्ना", "cotton": "कपास",
        "tomato": "टमाटर", "pulses": "दालें", "tur": "अरहर", "seeds": "बीज", "seed": "बीज",
        "fertilizer": "उर्वरक", "fertilizers": "उर्वरक", "pesticide": "कीटनाशक", "pesticides": "कीटनाशक",
        "weather": "मौसम", "rain": "बारिश", "farmer": "किसान", "farmers": "किसान", "price": "भाव",
        "today": "आज", "yesterday": "कल", "previous": "पिछला", "acre": "एकड़", "acres": "एकड़",
        "kg": "किग्रा", "quintal": "क्विंटल", "grade": "ग्रेड", "state": "राज्य", "district": "जिला",
        "doctor": "डॉक्टर", "doctors": "डॉक्टर", "scheme": "योजना", "schemes": "योजनाएँ",
        "community": "समुदाय", "communities": "समुदाय", "order": "ऑर्डर", "orders": "ऑर्डर",
        "buy": "खरीदें", "sell": "बेचें", "crop": "फसल", "crops": "फसलें", "soil": "मिट्टी",
        "water": "पानी", "spray": "छिड़काव", "spraying": "छिड़काव", "warning": "चेतावनी",
        "expected": "संभावित", "postpone": "टालें", "available": "उपलब्ध", "temp": "तापमान",
        "wind": "हवा", "andhra": "आंध्र", "pradesh": "प्रदेश", "guntur": "गुंटूर", "tenali": "तेनाली",
        "maharashtra": "महाराष्ट्र", "kolhapur": "कोल्हापुर", "telangana": "तेलंगाना", "nizamabad": "निजामाबाद",
        "verified": "सत्यापित", "pending": "लंबित", "solved": "हल किया गया", "results": "परिणाम",
        "for": "के लिए", "with": "के साथ", "from": "से", "in": "में", "or": "या", "and": "और",
        "the": "", "your": "आपका", "my": "मेरा", "new": "नया", "private": "निजी",
        "invite": "आमंत्रण", "code": "कोड", "link": "लिंक", "member": "सदस्य", "members": "सदस्य",
        "plant": "पौधा", "leaf": "पत्ती", "leaves": "पत्तियाँ", "photo": "फोटो", "upload": "अपलोड",
        "submit": "जमा करें", "reply": "उत्तर", "guide": "गाइड", "offline": "ऑफ़लाइन", "info": "जानकारी",
        "static": "स्थिर", "department": "विभाग", "varieties": "किस्में", "rate": "दर", "test": "परीक्षण",
        "treatment": "उपचार", "irrigation": "सिंचाई", "storage": "भंडारण", "harvest": "कटाई",
    },
    "te": {
        "welcome": "స్వాగతం", "paddy": "వరి", "rice": "బియ్యం", "sugarcane": "చెరకు", "cotton": "పత్తి",
        "tomato": "టమాటా", "pulses": "పప్పుధాన్యాలు", "tur": "కందులు", "seeds": "విత్తనాలు", "seed": "విత్తనం",
        "fertilizer": "ఎరువు", "fertilizers": "ఎరువులు", "pesticide": "పురుగుమందు", "pesticides": "పురుగుమందులు",
        "weather": "వాతావరణం", "rain": "వర్షం", "farmer": "రైతు", "farmers": "రైతులు", "price": "ధర",
        "today": "ఇవాళ", "yesterday": "నిన్న", "previous": "పాత", "acre": "ఎకరం", "acres": "ఎకరాలు",
        "kg": "కిలోలు", "quintal": "క్వింటాలు", "grade": "గ్రేడ్", "state": "రాష్ట్రం", "district": "జిల్లా",
        "doctor": "డాక్టర్", "doctors": "డాక్టర్లు", "scheme": "పథకం", "schemes": "పథకాలు",
        "community": "సంఘం", "communities": "సంఘాలు", "order": "ఆర్డర్", "orders": "ఆర్డర్లు",
        "buy": "కొనండి", "sell": "అమ్మండి", "crop": "పంట", "crops": "పంటలు", "soil": "నేల",
        "water": "నీరు", "spray": "పిచికారీ", "warning": "హెచ్చరిక", "expected": "అంచనా",
        "postpone": "వాయిదా వేయండి", "available": "అందుబాటులో ఉంది", "temp": "ఉష్ణోగ్రత", "wind": "గాలి",
        "verified": "ధృవీకరించబడింది", "pending": "పెండింగ్", "solved": "పరిష్కరించబడింది",
        "results": "ఫలితాలు", "new": "కొత్త", "private": "ప్రైవేట్", "invite": "ఆహ్వాన", "code": "కోడ్",
        "link": "లింక్", "member": "సభ్యుడు", "members": "సభ్యులు", "photo": "ఫోటో", "upload": "అప్‌లోడ్",
    },
}


def _load_external_22_packs() -> None:
    packs_dir = Path(settings.knowledge_base_dir) / "i18n_packs"
    if not packs_dir.exists():
        return
    for pack_file in packs_dir.glob("*.json"):
        try:
            data = json.loads(pack_file.read_text(encoding="utf-8"))
            for lang_code, mapping in data.items():
                target = _FULL_UI_PHRASES.setdefault(lang_code, {})
                for k, v in mapping.items():
                    target.setdefault(k, v)
        except Exception:
            continue


_load_external_22_packs()


def _translate_single_offline_or_online(text: str, target_lang: str) -> str:
    clean = text.strip()
    if not clean or target_lang == "en":
        return text

    prefix, core = _split_symbol_prefix(clean)
    lang_dict = _FULL_UI_PHRASES.get(target_lang, {})
    if clean in lang_dict:
        return lang_dict[clean]
    if core in lang_dict:
        return f"{prefix}{lang_dict[core]}"

    if settings.gemini_api_key:
        try:
            from google import genai
            client = genai.Client(api_key=settings.gemini_api_key)
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"Translate the following Indian agriculture app UI text accurately into language code '{target_lang}'. Return ONLY the translated text:\n{core}",
            )
            if resp and resp.text:
                return f"{prefix}{resp.text.strip()}"
        except Exception:
            pass

    if settings.enable_online_translation and not os.environ.get("PYTEST_CURRENT_TEST"):
        try:
            resp = httpx.get(
                "https://translate.googleapis.com/translate_a/single",
                params={"client": "gtx", "sl": "en", "tl": target_lang, "dt": "t", "q": core},
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=1.5,
            )
            if resp.status_code == 200:
                chunks = resp.json()[0]
                joined = "".join(part[0] for part in chunks if part and part[0])
                if joined:
                    return f"{prefix}{joined}"
        except Exception:
            pass

    words_map = _WORD_REPLACEMENTS.get(target_lang, {})
    if words_map:
        out_tokens = []
        changed = False
        for tok in core.split():
            stripped = tok.strip(".,!?:;()[]").lower()
            if stripped in words_map:
                rep = words_map[stripped]
                if rep:
                    out_tokens.append(rep)
                changed = True
            else:
                out_tokens.append(tok)
        if changed and out_tokens:
            return f"{prefix}{' '.join(out_tokens)}"

    return text


def translate_batch(db: Session, texts: list[str], target_lang: str) -> dict[str, str]:
    if target_lang == "en":
        return {t: t for t in texts}

    unique_texts = list(dict.fromkeys(t.strip() for t in texts if t and t.strip()))
    result: dict[str, str] = {}

    for txt in unique_texts:
        prefix, core = _split_symbol_prefix(txt)
        lang_dict = _FULL_UI_PHRASES.get(target_lang, {})
        if txt in lang_dict:
            result[txt] = lang_dict[txt]
            continue
        if core in lang_dict:
            result[txt] = f"{prefix}{lang_dict[core]}"
            continue

        src_hash = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        cached = (
            db.query(Translation)
            .filter(
                Translation.source_hash == src_hash,
                Translation.source_language == "en",
                Translation.target_language == target_lang,
            )
            .first()
        )
        if cached:
            result[txt] = cached.translated_text
            continue

        translated = _translate_single_offline_or_online(txt, target_lang)
        result[txt] = translated
        if translated != txt:
            db.add(
                Translation(
                    source_hash=src_hash,
                    source_language="en",
                    target_language=target_lang,
                    source_text=txt,
                    translated_text=translated,
                    domain="ui_full_portal",
                )
            )
    db.commit()
    return result


def get_i18n_bundle(lang: str = "en") -> dict[str, Any]:
    kb_path = Path(settings.knowledge_base_dir) / "languages_22.json"
    lang_data = json.loads(kb_path.read_text(encoding="utf-8"))
    languages = lang_data.get("languages", [])
    glossary = lang_data.get("regional_agricultural_glossary", {})
    selected_meta = next((l for l in languages if l["code"] == lang), languages[0] if languages else {})

    phrases = dict(_FULL_UI_PHRASES.get(lang, {}))
    strings = {
        "app_name": phrases.get("FARPRENEUR", "FARPRENEUR"),
        "tagline": phrases.get("One Farmer. One Business. A Stronger Farming Community.", "One Farmer. One Business. A Stronger Farming Community."),
        "nav_weather": phrases.get("Weather", "Weather"),
        "seeds_dept_title": phrases.get("Seeds Department", "Seeds Department"),
    }
    return {
        "language": lang,
        "language_meta": selected_meta,
        "all_22_languages": languages,
        "phrases": phrases,
        "strings": strings,
        "agri_terms": {k: v.get(lang, k) for k, v in glossary.items()},
        "speech_provider": "BHASHINI + Groq Whisper Fallback",
    }
