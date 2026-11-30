"""Shop-talk words in each language, written the way people say them.

nlu.py and dialog.py ask for a concept ("yes", "credit", "reminder"...) and get
the Hindi/Hinglish/English words plus the words of the language the shopkeeper
picked, all folded to the same Latin form the parsers compare.

Native-script phrases are run through the same transliterator as speech, so
"ઉધાર" here matches "ઉધાર" from the recogniser. Please have a native speaker
review a language's lines before a pilot in that state.
"""
from functools import lru_cache

from . import langs
from .text import tokens

# Hindi, Hinglish and English: heard in every language (shop talk mixes them).
BASE = {
    "yes": ["haan", "han", "ha", "haa", "hanji", "ji haan", "theek", "thik", "thik hai", "sahi",
            "likho", "likh do", "yes", "yeah", "ok", "okay", "done", "bilkul", "pakka", "bhejo",
            "bhej do", "kar do", "save", "confirm", "correct", "right", "ho gaya", "ji"],
    "no": ["nahi", "nahin", "nai", "na", "no", "galat", "mat", "cancel", "mat bhejo", "rehne do",
           "wrong", "nope", "ruko", "chhodo"],
    "no_strict": ["nahi", "nahin", "nai", "no", "mat", "galat"],
    "skip": ["skip", "bina number", "number nahi", "nahi pata", "baad mein", "chhodo"],
    "reminder": ["yad dila", "yad dilao", "yad dilana", "yad karao", "remind", "reminder", "tagada", "takaja"],
    "undo": ["galat tha", "galat ho gaya", "hata do", "hatao", "undo", "cancel karo", "last vala galat",
             "pichla galat", "mita do", "vapas lo", "was wrong", "remove the last", "remove last",
             "delete last", "undo last"],
    "summary": ["aj ka hisab", "aj ka hisaab", "hisab batao", "summary", "aj ka total", "din ka hisab",
                "today", "aj kitna", "todays"],
    "opening_first": ["old balance", "purana baki", "purane baki"],
    "balance": ["kitna baki", "kitne baki", "kitna hai", "kitna dena", "balance", "kitana baki", "kitana",
                "kitna", "how much", "kitne", "hisab dikhao", "owe", "owes"],
    "opening": ["purana", "purane", "pichla baki", "register se", "kagaj se", "opening", "old balance"],
    "payment": ["jama", "received", "paid", "payment", "mile", "mila", "chukaye", "chukaya", "vapas kiye",
                "lauta", "lautaye"],
    "credit": ["udhar", "udhaar", "credit", "likh do", "likho", "khate me", "baki likh", "par likh", "pe likh"],
    "gave": ["diya", "diye", "die", "de gaye", "de gya", "de gaya", "de diye", "gave", "given", "give", "have given", "giving", "gev", "giv", "givan"],
    # which way the money went, when the kind itself isn't clear
    # (side_own: the verb alone says it was me, "gave 1000"; the other side_to verbs need maine / ko)
    "side_own": ["gave", "given", "lent", "gev", "givan"],
    "side_me": ["mujhe", "mujhko", "humko", "hume", "hame", "hamein", "mereko", "mere ko", "gave me", "given me", "gave us", "paid me", "give me", "to me", "to us"],
    "side_to": ["diya", "diye", "die", "de diye", "gave", "given", "give", "lent", "udhar diya", "udhar diye", "bheja", "bheje", "gev", "givan"],
    "side_from": ["mila", "mile", "mili", "aaya", "aaye", "aye", "got", "received", "receive", "jama", "liya", "liye"],
    "took": ["liya", "liye", "lie", "le gaye", "le gaya", "le gya", "took"],
    "to": ["ko"],            # "Sharma ji KO 340 diya": he got goods (credit)
    "from": ["ne"],          # "Verma ji NE 500 diye": he paid
    "hold": ["ruko", "baad me", "bad me", "later", "hold"],
    "cancel": ["chhodo", "chodo", "cancel", "rehne do", "rahne do"],
    "new": ["naya", "new", "nayi"],
    "first": ["pehla", "pahla", "first"],
    "second": ["dusra", "second"],
    "units": [],
    # money that isn't for goods: loans, paying out, loans coming back
    "me": ["maine", "main", "mai", "mene", "i", "we", "humne", "hamne", "ai gev", "ai giv"],
    "loan": ["udhar", "udhaar", "loan", "karz", "karj", "karza", "karja", "rin", "len den"],
    "returned": ["lautaya", "lautaye", "lautai", "lauta diya", "lauta diye", "vapas kiya", "vapas kiye", "vapas kar diya",
                 "vapas kar diye", "vapas diya", "vapas diye", "returned", "return kiya", "repaid", "paid back", "chuka diya",
                 "chuka diye", "chukta"],
    "borrowed": ["udhar liya", "udhar liye", "udhar le liya", "loan liya", "loan liye", "karz liya", "karj liya",
                 "borrowed", "took a loan", "took loan", "loan from", "se udhar", "se loan", "se karz", "se liye", "se liya"],
    "lent": ["nakad udhar", "nakd udhar", "cash udhar", "paise udhar", "rupaye udhar", "loan diya", "loan diye",
             "karz diya", "karj diya", "lent", "gave a loan", "gave loan", "cash loan"],
    "paid_out": ["maine payment", "payment kiya", "payment kiye", "payment ki", "pement kiya", "pement ki", "pement kar diya",
                 "bhugtan", "i paid", "paid to", "we paid",
                 "maine bhar diye", "maine chukaye"],
}

# Each language's own words, in its own script.
NATIVE = {
    "mr": {
        "side_me": ["मला", "आम्हाला"],
        "side_to": ["दिले", "दिला", "दिली"],
        "side_from": ["मिळाले", "आले", "घेतले"],
        "yes": ["हो", "होय", "बरोबर", "ठीक आहे", "चालेल", "लिहा", "हो लिहा"],
        "no": ["नाही", "नको", "चूक", "चुकीचं"],
        "no_strict": ["नाही", "नको", "चूक"],
        "skip": ["वगळा", "नंबर नाही", "राहू द्या"],
        "reminder": ["आठवण करून द्या", "आठवण", "आठवण करा"],
        "undo": ["शेवटचं चुकलं", "चुकीचं होतं", "काढून टाका", "रद्द करा"],
        "summary": ["आजचा हिशोब", "आजचा हिशेब", "आजचं"],
        "opening_first": ["जुनी बाकी", "मागची बाकी"],
        "balance": ["किती बाकी", "किती येणे", "किती आहे", "किती"],
        "opening": ["जुनी", "जुने", "वहीतून"],
        "payment": ["जमा", "भरले", "परत दिले", "पैसे दिले"],
        "credit": ["उधार", "उधारी", "नावावर", "खात्यात लिहा", "लिहून ठेवा"],
        "gave": ["दिले", "दिला", "दिली"],
        "took": ["घेतले", "नेले", "घेतला"],
        "to": ["ला", "ना"],
        "from": ["नी", "ने"],
        "hold": ["थांबा", "नंतर"],
        "cancel": ["रद्द", "सोडा"],
        "new": ["नवीन", "नवा"],
        "first": ["पहिले", "पहिला"],
        "second": ["दुसरे", "दुसरा"],
        "units": ["किलो", "लिटर", "पाकीट", "नग"],
        "me": ["मी", "आम्ही"],
        "loan": ["कर्ज", "उधार", "उसने"],
        "returned": ["परत केले", "परत दिले", "फेडले", "परतफेड"],
        "borrowed": ["उधार घेतले", "कर्ज घेतले", "उसने घेतले", "कडून घेतले"],
        "lent": ["उसने दिले", "कर्ज दिले", "रोख उधार"],
        "paid_out": ["मी दिले", "मी पैसे दिले", "पेमेंट केले"],
    },
    "gu": {
        "side_me": ["મને", "અમને"],
        "side_to": ["આપ્યા", "આપ્યું", "આપી"],
        "side_from": ["મળ્યા", "આવ્યા", "લીધા"],
        "yes": ["હા", "હાં", "બરાબર", "સાચું", "ઠીક છે", "લખો", "હા લખો"],
        "no": ["ના", "નહીં", "નથી", "ખોટું"],
        "no_strict": ["ના", "નહીં", "ખોટું"],
        "skip": ["છોડો", "નંબર નથી", "રહેવા દો"],
        "reminder": ["યાદ અપાવો", "યાદ કરાવો", "ઉઘરાણી"],
        "undo": ["છેલ્લું ખોટું હતું", "ખોટું હતું", "કાઢી નાખો", "રદ કરો"],
        "summary": ["આજનો હિસાબ", "આજનું"],
        "opening_first": ["જૂનું બાકી", "જૂની બાકી"],
        "balance": ["કેટલા બાકી", "કેટલું બાકી", "કેટલા", "કેટલું"],
        "opening": ["જૂનું", "જૂના", "ચોપડામાંથી"],
        "payment": ["જમા", "ચૂકવ્યા", "ભર્યા", "પૈસા આપ્યા", "આપી ગયા"],
        "credit": ["ઉધાર", "ખાતે લખો", "ખાતામાં લખો", "લખી દો"],
        "gave": ["આપ્યા", "આપ્યું", "આપી"],
        "took": ["લીધું", "લઈ ગયા", "લીધા"],
        "to": ["ને"],        # Gujarati "ને" means "to" (Hindi को), not Hindi "ने"
        "from": ["એ"],
        "hold": ["થોભો", "પછી"],
        "cancel": ["રદ", "રહેવા દો"],
        "new": ["નવું", "નવા"],
        "first": ["પહેલા", "પહેલું"],
        "second": ["બીજા", "બીજું"],
        "units": ["કિલો", "લિટર", "પેકેટ"],
        "me": ["મેં", "હું", "અમે"],
        "loan": ["લોન", "ઉછીના", "ઉધાર"],
        "returned": ["પાછા આપ્યા", "પરત આપ્યા", "ચૂકવી દીધા", "પરત કર્યા"],
        "borrowed": ["ઉધાર લીધા", "લોન લીધી", "ઉછીના લીધા", "પાસેથી લીધા"],
        "lent": ["ઉછીના આપ્યા", "લોન આપી", "રોકડ ઉધાર"],
        "paid_out": ["મેં આપ્યા", "મેં ચૂકવ્યા", "પેમેન્ટ કર્યું"],
    },
    "bn": {
        "side_own": ["দিলাম", "দিয়েছি"],
        "side_me": ["আমাকে", "আমাদের"],
        "side_to": ["দিলাম", "দিয়েছি"],
        "side_from": ["দিলেন", "দিয়েছেন", "পেলাম", "পেয়েছি", "এসেছে", "নিলাম"],
        "yes": ["হ্যাঁ", "হ্যা", "হাঁ", "ঠিক আছে", "ঠিক", "লেখো", "হ্যাঁ লেখো"],
        "no": ["না", "ভুল", "নয়", "নাহ"],
        "no_strict": ["না", "ভুল"],
        "skip": ["বাদ দাও", "নম্বর নেই", "থাক"],
        "reminder": ["মনে করিয়ে দাও", "তাগাদা", "মনে করাও"],
        "undo": ["শেষেরটা ভুল", "ভুল ছিল", "মুছে দাও", "বাতিল করো"],
        "summary": ["আজকের হিসাব", "আজকের হিসেব", "আজকে কত"],
        "opening_first": ["পুরনো বাকি", "পুরোনো বাকি"],
        "balance": ["কত বাকি", "কত টাকা বাকি", "কত"],
        "opening": ["পুরনো", "পুরোনো", "খাতা থেকে"],
        "payment": ["জমা", "শোধ", "টাকা দিল", "টাকা দিয়েছে", "টাকা দিলেন", "দিয়ে গেছে"],
        "credit": ["ধার", "বাকিতে", "বাকি লেখো", "খাতায় লেখো", "লিখে রাখো"],
        "gave": ["দিলাম", "দিয়েছি"],
        "took": ["নিল", "নিয়েছে", "নিলেন", "নিয়ে গেছে"],
        "to": ["কে"],
        "from": [],
        "hold": ["দাঁড়াও", "পরে"],
        "cancel": ["বাতিল", "থাক"],
        "new": ["নতুন"],
        "first": ["প্রথম"],
        "second": ["দ্বিতীয়"],
        "units": ["কেজি", "কিলো", "লিটার", "প্যাকেট"],
        "me": ["আমি", "আমরা"],
        "loan": ["লোন", "ধার", "ঋণ"],
        "returned": ["ফেরত দিল", "ফেরত দিয়েছে", "ফেরত দিলাম", "শোধ করল", "শোধ করলাম"],
        "borrowed": ["ধার নিলাম", "ধার নিয়েছি", "লোন নিলাম", "থেকে নিলাম"],
        "lent": ["ধার দিলাম", "লোন দিলাম", "নগদ ধার"],
        "paid_out": ["আমি দিলাম", "আমি টাকা দিলাম", "পেমেন্ট করলাম"],
    },
    "kn": {
        "side_own": ["ಕೊಟ್ಟೆ", "ಕೊಟ್ಟಿದ್ದೇನೆ"],
        "side_me": ["ನನಗೆ", "ನಮಗೆ"],
        "side_to": ["ಕೊಟ್ಟೆ", "ಕೊಟ್ಟಿದ್ದೇನೆ"],
        "side_from": ["ಕೊಟ್ಟರು", "ಕೊಟ್ಟಿದ್ದಾರೆ", "ಬಂತು", "ಸಿಕ್ಕಿತು", "ಪಡೆದೆ"],
        "yes": ["ಹೌದು", "ಸರಿ", "ಹಾ", "ಆಯ್ತು", "ಓಕೆ", "ಬರೆಯಿರಿ"],
        "no": ["ಇಲ್ಲ", "ಬೇಡ", "ತಪ್ಪು"],
        "no_strict": ["ಇಲ್ಲ", "ಬೇಡ", "ತಪ್ಪು"],
        "skip": ["ಬಿಡಿ", "ನಂಬರ್ ಇಲ್ಲ", "ಸ್ಕಿಪ್"],
        "reminder": ["ನೆನಪಿಸಿ", "ನೆನಪು ಮಾಡಿ", "ಜ್ಞಾಪಿಸಿ"],
        "undo": ["ಕೊನೆಯದು ತಪ್ಪು", "ತಪ್ಪಾಗಿತ್ತು", "ತೆಗೆದುಹಾಕಿ", "ರದ್ದು ಮಾಡಿ"],
        "summary": ["ಇವತ್ತಿನ ಲೆಕ್ಕ", "ಇಂದಿನ ಲೆಕ್ಕ", "ಇವತ್ತು ಎಷ್ಟು"],
        "opening_first": ["ಹಳೆ ಬಾಕಿ", "ಹಳೆಯ ಬಾಕಿ"],
        "balance": ["ಎಷ್ಟು ಬಾಕಿ", "ಎಷ್ಟು ಕೊಡಬೇಕು", "ಎಷ್ಟು"],
        "opening": ["ಹಳೆ", "ಹಳೆಯ", "ಪುಸ್ತಕದಿಂದ"],
        "payment": ["ಜಮಾ", "ಕೊಟ್ಟರು", "ಕೊಟ್ಟಿದ್ದಾರೆ", "ಪಾವತಿ", "ಕಟ್ಟಿದರು", "ಹಣ ಕೊಟ್ಟರು"],
        "credit": ["ಸಾಲ", "ಉದ್ರಿ", "ಖಾತೆಗೆ ಬರೆ", "ಬರೆದುಕೊಳ್ಳಿ", "ಬಾಕಿ ಬರೆ"],
        "gave": ["ಕೊಟ್ಟೆ", "ಕೊಟ್ಟಿದ್ದೇನೆ"],
        "took": ["ತಗೊಂಡರು", "ತೆಗೆದುಕೊಂಡರು"],
        "to": [],
        "from": [],
        "hold": ["ಸ್ವಲ್ಪ ತಡೆ", "ಆಮೇಲೆ"],
        "cancel": ["ರದ್ದು", "ಬೇಡ ಬಿಡಿ"],
        "new": ["ಹೊಸ", "ಹೊಸದು"],
        "first": ["ಮೊದಲ", "ಮೊದಲನೇ"],
        "second": ["ಎರಡನೇ"],
        "units": ["ಕೆಜಿ", "ಕಿಲೋ", "ಲೀಟರ್", "ಪ್ಯಾಕೆಟ್"],
        "me": ["ನಾನು", "ನಾವು"],
        "loan": ["ಸಾಲ", "ಲೋನ್"],
        "returned": ["ವಾಪಸ್ ಕೊಟ್ಟರು", "ವಾಪಸ್ ಕೊಟ್ಟೆ", "ತೀರಿಸಿದರು", "ತೀರಿಸಿದೆ", "ಹಿಂದಿರುಗಿಸಿದೆ"],
        "borrowed": ["ಸಾಲ ತಗೊಂಡೆ", "ಸಾಲ ಪಡೆದೆ", "ಲೋನ್ ತಗೊಂಡೆ", "ಇಂದ ತಗೊಂಡೆ"],
        "lent": ["ಸಾಲ ಕೊಟ್ಟೆ", "ಲೋನ್ ಕೊಟ್ಟೆ", "ನಗದು ಸಾಲ"],
        "paid_out": ["ನಾನು ಕೊಟ್ಟೆ", "ನಾನು ಪಾವತಿಸಿದೆ", "ಪೇಮೆಂಟ್ ಮಾಡಿದೆ"],
    },
}
# Concepts where a language's own words replace the Hindi ones instead of adding to them.
_REPLACE = {"gu": {"to", "from"}, "bn": {"from"}}

# Grocery words in each language -> the item name the ledger stores.
ITEMS_NATIVE = {
    "mr": {"पीठ": "atta", "कणिक": "atta", "साखर": "cheeni", "तांदूळ": "chawal", "डाळ": "dal",
           "साबण": "sabun", "चहा": "chai", "मीठ": "namak", "तूप": "ghee", "अंडी": "anda", "दही": "dahi"},
    "gu": {"લોટ": "atta", "ખાંડ": "cheeni", "ચોખા": "chawal", "દાળ": "dal", "સાબુ": "sabun",
           "ચા": "chai", "મીઠું": "namak", "ઘી": "ghee", "દૂધ": "doodh", "તેલ": "tel", "ઈંડા": "anda"},
    "bn": {"আটা": "atta", "চিনি": "cheeni", "চাল": "chawal", "ডাল": "dal", "সাবান": "sabun",
           "চা": "chai", "নুন": "namak", "লবণ": "namak", "ঘি": "ghee", "দুধ": "doodh", "তেল": "tel", "ডিম": "anda"},
    "kn": {"ಹಿಟ್ಟು": "atta", "ಸಕ್ಕರೆ": "cheeni", "ಅಕ್ಕಿ": "chawal", "ಬೇಳೆ": "dal", "ಸೋಪು": "sabun",
           "ಸಾಬೂನು": "sabun", "ಟೀ": "chai", "ಉಪ್ಪು": "namak", "ತುಪ್ಪ": "ghee", "ಹಾಲು": "doodh",
           "ಎಣ್ಣೆ": "tel", "ಮೊಟ್ಟೆ": "anda", "ಮೊಸರು": "dahi"},
}


def _latin(phrase: str) -> str:
    return " ".join(tokens(phrase))


@lru_cache(maxsize=None)
def _words(concept: str, lang: str) -> tuple[str, ...]:
    own = [_latin(p) for p in NATIVE.get(lang, {}).get(concept, [])]
    if concept in _REPLACE.get(lang, ()):
        return tuple(own)
    return tuple(BASE.get(concept, []) + own)


def words(concept: str) -> list[str]:
    """The phrases for a concept in the current language (plus Hindi and English)."""
    return list(_words(concept, langs.current()))


@lru_cache(maxsize=None)
def _items(lang: str) -> dict[str, str]:
    return {_latin(k): v for k, v in ITEMS_NATIVE.get(lang, {}).items()}


def items() -> dict[str, str]:
    return _items(langs.current())
