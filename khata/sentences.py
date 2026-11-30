"""Whole sentences, one per kind of entry, so a read-back says who gave what to whom:
"You gave Verma ji ₹340 on udhaar. Verma ji now owes you ₹480. Is this right?"
"""

SAID = {
    "en": {"credit": "You gave {who} ₹{amt} on udhaar", "payment": "{who} paid you ₹{amt}",
           "opening": "{who} already owed you ₹{amt} from before", "lent": "You lent {who} ₹{amt} in cash",
           "repaid_to_me": "{who} returned ₹{amt} of your loan", "borrowed": "You took a loan of ₹{amt} from {who}",
           "paid": "You paid {who} ₹{amt}", "repaid_by_me": "You returned ₹{amt} of the loan to {who}"},
    "hi": {"credit": "आपने {who} को ₹{amt} उधार दिए", "payment": "{who} ने आपको ₹{amt} दिए",
           "opening": "{who} का पुराना बाकी ₹{amt} है", "lent": "आपने {who} को ₹{amt} नकद उधार दिए",
           "repaid_to_me": "{who} ने उधार के ₹{amt} आपको लौटाए", "borrowed": "आपने {who} से ₹{amt} उधार लिए",
           "paid": "आपने {who} को ₹{amt} का भुगतान किया", "repaid_by_me": "आपने {who} को उधार के ₹{amt} लौटाए"},
    "mr": {"credit": "तुम्ही {who} ना ₹{amt} उधार दिले", "payment": "{who} नी तुम्हाला ₹{amt} दिले",
           "opening": "{who} यांची जुनी बाकी ₹{amt} आहे", "lent": "तुम्ही {who} ना ₹{amt} रोख उसने दिले",
           "repaid_to_me": "{who} नी उसने घेतलेले ₹{amt} परत दिले", "borrowed": "तुम्ही {who} कडून ₹{amt} उसने घेतले",
           "paid": "तुम्ही {who} ना ₹{amt} दिले", "repaid_by_me": "तुम्ही {who} ना उसने घेतलेले ₹{amt} परत केले"},
    "gu": {"credit": "તમે {who} ને ₹{amt} ઉધાર આપ્યા", "payment": "{who} એ તમને ₹{amt} આપ્યા",
           "opening": "{who} નું જૂનું બાકી ₹{amt} છે", "lent": "તમે {who} ને ₹{amt} રોકડ ઉછીના આપ્યા",
           "repaid_to_me": "{who} એ ઉછીના ₹{amt} તમને પાછા આપ્યા", "borrowed": "તમે {who} પાસેથી ₹{amt} ઉછીના લીધા",
           "paid": "તમે {who} ને ₹{amt} ચૂકવ્યા", "repaid_by_me": "તમે {who} ને ઉછીના ₹{amt} પાછા આપ્યા"},
    "bn": {"credit": "আপনি {who} কে ₹{amt} ধারে দিলেন", "payment": "{who} আপনাকে ₹{amt} দিলেন",
           "opening": "{who} এর পুরনো বাকি ₹{amt}", "lent": "আপনি {who} কে নগদ ₹{amt} ধার দিলেন",
           "repaid_to_me": "{who} ধারের ₹{amt} আপনাকে ফেরত দিলেন", "borrowed": "আপনি {who} এর কাছ থেকে ₹{amt} ধার নিলেন",
           "paid": "আপনি {who} কে ₹{amt} দিলেন", "repaid_by_me": "আপনি {who} কে ধারের ₹{amt} ফেরত দিলেন"},
    "kn": {"credit": "ನೀವು {who} ಅವರಿಗೆ ₹{amt} ಸಾಲ ಕೊಟ್ಟಿದ್ದೀರಿ", "payment": "{who} ನಿಮಗೆ ₹{amt} ಕೊಟ್ಟಿದ್ದಾರೆ",
           "opening": "{who} ಅವರ ಹಳೆ ಬಾಕಿ ₹{amt}", "lent": "ನೀವು {who} ಅವರಿಗೆ ₹{amt} ನಗದು ಸಾಲ ಕೊಟ್ಟಿದ್ದೀರಿ",
           "repaid_to_me": "{who} ಸಾಲದ ₹{amt} ನಿಮಗೆ ವಾಪಸ್ ಕೊಟ್ಟಿದ್ದಾರೆ", "borrowed": "ನೀವು {who} ಅವರಿಂದ ₹{amt} ಸಾಲ ಪಡೆದಿದ್ದೀರಿ",
           "paid": "ನೀವು {who} ಅವರಿಗೆ ₹{amt} ಪಾವತಿಸಿದ್ದೀರಿ", "repaid_by_me": "ನೀವು {who} ಅವರಿಗೆ ಸಾಲದ ₹{amt} ವಾಪಸ್ ಕೊಟ್ಟಿದ್ದೀರಿ"},
}

# The balance after it: they owe you / you owe them / settled.
BALANCE = {
    "en": ("{who} now owes you ₹{x}", "You now owe {who} ₹{x}", "Nothing is pending with {who} now"),
    "hi": ("अब {who} से कुल ₹{x} लेना है", "{who} को अब आपको ₹{x} देना है", "अब {who} का हिसाब बराबर है"),
    "mr": ("आता {who} कडून एकूण ₹{x} घ्यायचे आहेत", "आता {who} ना तुम्हाला ₹{x} द्यायचे आहेत", "आता {who} यांचा हिशोब पूर्ण झाला"),
    "gu": ("હવે {who} પાસેથી કુલ ₹{x} લેવાના છે", "હવે {who} ને તમારે ₹{x} આપવાના છે", "હવે {who} નો હિસાબ પૂરો થયો"),
    "bn": ("এখন {who} এর কাছে মোট ₹{x} পাবেন", "এখন {who} কে আপনার ₹{x} দিতে হবে", "এখন {who} এর হিসাব মিটে গেছে"),
    "kn": ("ಈಗ {who} ನಿಮಗೆ ಒಟ್ಟು ₹{x} ಕೊಡಬೇಕು", "ಈಗ {who} ಅವರಿಗೆ ನೀವು ₹{x} ಕೊಡಬೇಕು", "ಈಗ {who} ಅವರ ಲೆಕ್ಕ ಚುಕ್ತಾ ಆಗಿದೆ"),
}
