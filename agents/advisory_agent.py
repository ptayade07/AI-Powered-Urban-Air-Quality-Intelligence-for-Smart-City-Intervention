"""Citizen Health Risk Advisory Agent.

Owns exactly one job: turn an attributed, forecast-aware risk assessment
into citizen-facing messaging. Consumes the attribution and forecast
agents' output; produces plain-language advisories in English and the
ward's regional language, then renders those into the three channels the
problem statement names explicitly — mobile push, public display board,
and an IVR call script — framed against the forecast peak, not just the
current reading.
"""

LOCAL_PHRASES = {
    "Kannada": {
        "vehicular_traffic": "ವಾಹನ ದಟ್ಟಣೆಯಿಂದಾಗಿ ಗಾಳಿಯ ಗುಣಮಟ್ಟ ಕಳಪೆಯಾಗಿದೆ. ಹೊರಾಂಗಣ ಚಟುವಟಿಕೆಗಳನ್ನು ಕಡಿಮೆ ಮಾಡಿ.",
        "construction_dust": "ನಿರ್ಮಾಣ ಧೂಳಿನಿಂದಾಗಿ ಗಾಳಿಯ ಗುಣಮಟ್ಟ ಹದಗೆಟ್ಟಿದೆ. ಮಾಸ್ಕ್ ಧರಿಸಿ ಮತ್ತು ಕಿಟಕಿಗಳನ್ನು ಮುಚ್ಚಿ.",
        "industrial_emissions": "ಕೈಗಾರಿಕಾ ಹೊರಸೂಸುವಿಕೆಯಿಂದಾಗಿ ಗಾಳಿ ವಿಷಪೂರಿತವಾಗಿದೆ. ಸೂಕ್ಷ್ಮ ಗುಂಪುಗಳು ಹೊರಗೆ ಹೋಗುವುದನ್ನು ತಪ್ಪಿಸಿ.",
        "mixed_regional_transport": "ಪ್ರಾದೇಶಿಕ ಮಾಲಿನ್ಯ ಮತ್ತು ಸ್ಥಳೀಯ ಮೂಲಗಳ ಮಿಶ್ರಣದಿಂದ ಗಾಳಿ ಕಳಪೆಯಾಗಿದೆ. ಎಚ್ಚರಿಕೆಯಿಂದಿರಿ.",
    },
    "Tamil": {
        "vehicular_traffic": "வாகன நெரிசலால் காற்றின் தரம் மோசமடைந்துள்ளது. வெளியே செல்வதை குறைக்கவும்.",
        "construction_dust": "கட்டுமான தூசியால் காற்றின் தரம் பாதிக்கப்பட்டுள்ளது. முகக்கவசம் அணியவும், ஜன்னல்களை மூடவும்.",
        "industrial_emissions": "தொழிற்சாலை உமிழ்வால் காற்று விஷமயமாக உள்ளது. குழந்தைகள், முதியோர் வெளியே செல்வதை தவிர்க்கவும்.",
        "mixed_regional_transport": "பிராந்திய மாசு மற்றும் உள்ளூர் ஆதாரங்களின் கலவையால் காற்று மோசமாக உள்ளது. எச்சரிக்கையாக இருங்கள்.",
    },
    "Hindi": {
        "vehicular_traffic": "वाहनों की भीड़भाड़ के कारण हवा की गुणवत्ता खराब है। बाहर जाना कम करें।",
        "construction_dust": "निर्माण धूल के कारण हवा की गुणवत्ता बिगड़ गई है। मास्क पहनें और खिड़कियां बंद रखें।",
        "industrial_emissions": "औद्योगिक उत्सर्जन के कारण हवा जहरीली हो गई है। संवेदनशील समूह बाहर जाने से बचें।",
        "mixed_regional_transport": "क्षेत्रीय प्रदूषण और स्थानीय स्रोतों के मिश्रण से हवा खराब है। सतर्क रहें।",
    },
    "Marathi": {
        "vehicular_traffic": "वाहनांच्या गर्दीमुळे हवेची गुणवत्ता खालावली आहे. बाहेर जाणे कमी करा.",
        "construction_dust": "बांधकामाच्या धुळीमुळे हवेची गुणवत्ता बिघडली आहे. मास्क घाला आणि खिडक्या बंद ठेवा.",
        "industrial_emissions": "औद्योगिक उत्सर्जनामुळे हवा विषारी झाली आहे. संवेदनशील गटांनी बाहेर जाणे टाळावे.",
        "mixed_regional_transport": "प्रादेशिक प्रदूषण आणि स्थानिक स्रोतांच्या मिश्रणामुळे हवा खराब आहे. सावध रहा.",
    },
    "Bengali": {
        "vehicular_traffic": "যানবাহনের ভিড়ের কারণে বাতাসের মান খারাপ হয়েছে। বাইরে যাওয়া কমান।",
        "construction_dust": "নির্মাণ ধুলোর কারণে বাতাসের মান খারাপ হয়েছে। মাস্ক পরুন এবং জানালা বন্ধ রাখুন।",
        "industrial_emissions": "শিল্প নির্গমনের কারণে বাতাস বিষাক্ত হয়ে উঠেছে। সংবেদনশীল গোষ্ঠীগুলি বাইরে যাওয়া এড়িয়ে চলুন।",
        "mixed_regional_transport": "আঞ্চলিক দূষণ এবং স্থানীয় উৎসের মিশ্রণে বাতাস খারাপ। সতর্ক থাকুন।",
    },
    "Telugu": {
        "vehicular_traffic": "వాహన రద్దీ కారణంగా గాలి నాణ్యత క్షీణించింది. బయటకు వెళ్లడం తగ్గించండి.",
        "construction_dust": "నిర్మాణ ధూళి కారణంగా గాలి నాణ్యత దెబ్బతింది. మాస్క్ ధరించండి మరియు కిటికీలు మూసివేయండి.",
        "industrial_emissions": "పారిశ్రామిక ఉద్గారాల కారణంగా గాలి విషపూరితంగా మారింది. సున్నితమైన సమూహాలు బయటకు వెళ్లడం మానుకోవాలి.",
        "mixed_regional_transport": "ప్రాంతీయ కాలుష్యం మరియు స్థానిక వనరుల మిశ్రమం వల్ల గాలి నాణ్యత తక్కువగా ఉంది. జాగ్రత్తగా ఉండండి.",
    },
}


class CitizenAdvisoryAgent:
    """Input: merged attribution + forecast fields for one ward. Output: advisory fields."""

    def base_advisory(self, ward_context: dict) -> tuple[str, str]:
        zone, aqi, category = ward_context["zone"], ward_context["aqi"], ward_context["category"]
        top_source = ward_context["top_source"]
        advisory_en = (
            f"Air quality in {zone} is '{category}' (AQI {aqi}), driven mainly by {top_source.replace('_', ' ')}. "
            + (
                "Sensitive groups (children, elderly, respiratory patients) should avoid outdoor exposure and use "
                "masks outdoors."
                if aqi > 150
                else "General population can continue normal activity; sensitive groups should monitor symptoms."
            )
        )
        advisory_local = LOCAL_PHRASES.get(ward_context["language"], {}).get(top_source, advisory_en)
        return advisory_en, advisory_local

    def channel_variants(self, ward_context: dict, advisory_en: str, advisory_local: str) -> dict:
        zone, aqi, category = ward_context["zone"], ward_context["aqi"], ward_context["category"]
        peak, peak_hour = ward_context["forecast_peak"], ward_context["forecast_peak_hour"]
        peak_note = f"Expected to peak around {peak} AQI near {peak_hour:02d}:00."
        return {
            "mobile_push": f"[Air Quality Alert] {zone}: AQI {aqi} ({category}) now. {peak_note}",
            "public_display": f"{zone} — AQI {aqi} ({category}) | 24h peak {peak}",
            "ivr_script_en": (
                f"This is an automated air quality advisory for {zone}. "
                f"Current air quality index is {aqi}, classified as {category}. {peak_note} {advisory_en}"
            ),
            "ivr_script_local": advisory_local,
        }

    def run(self, ward_context: dict) -> dict:
        advisory_en, advisory_local = self.base_advisory(ward_context)
        return {
            "advisory_en": advisory_en,
            "advisory_local": advisory_local,
            "citizen_channels": self.channel_variants(ward_context, advisory_en, advisory_local),
        }
