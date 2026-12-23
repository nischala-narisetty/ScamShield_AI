import re
from dataclasses import dataclass
from typing import List, Tuple

from app.schemas.message import IndicatorEvidence


@dataclass(frozen=True)
class IndicatorRule:
    pattern: str
    category: str
    tactic: str
    severity: str  # low | medium | high
    weight: float
    reason: str
    reason_te: str
    skip_if_defensive: bool = False


# Defensive/educational context patterns (e.g., "do not share your OTP")
_DEFENSIVE_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in [
        r"(do not|don't|never|avoid)\s+(share|give|tell|enter|disclose|install|click)",
        r"(never asks for|no one from .* asks)",
        r"(evariki|evarithonu)\s+(cheppakandi|share cheyyakandi|share cheyakandi|ivvakandi)",
        r"(ఎవరితోనూ|ఎవరికీ)\s*(పంచుకోకండి|చెప్పకండి|ఇవ్వకండి)",
        r"(క్లిక్ చేయకండి|అవసరం లేదు)",
        r"(stay safe|safety tip|bank security notice|భద్రతా సూచన|గుర్తుంచుకోండి)",
    ]
]


INDICATOR_RULES: List[IndicatorRule] = [
    # --- OTP / Credential Theft ---
    IndicatorRule(
        pattern=r"(?:share|send|enter|provide|tell|give|submit|verify|reply(?:\s+with)?)\s+(?:the\s+|your\s+|me\s+)?(?:6[\s-]?digit\s+)?(?:otp|one[\s-]?time[\s-]?password|pin|upi\s*pin|cvv|password|passcode|netbanking\s+password)",
        category="OTP theft",
        tactic="Credential requests",
        severity="high",
        weight=38.0,
        reason="Directly requests an OTP, PIN, CVV, or password — legitimate institutions never ask for these.",
        reason_te="OTP, PIN, CVV లేదా పాస్‌వర్డ్ అడుగుతోంది — నిజమైన బ్యాంకులు ఎప్పుడూ వీటిని అడగవు.",
        skip_if_defensive=True,
    ),
    IndicatorRule(
        pattern=r"(?:otp|pin|cvv|password|passcode)\s+(?:enter|share|cheppandi|chepandi|pampandi|ivvandi|reply|submit|verify|నమోదు|చెప్పండి|ఎంటర్|ఇవ్వండి)",
        category="OTP theft",
        tactic="Credential requests",
        severity="high",
        weight=38.0,
        reason="Attempts to collect authentication credentials (OTP/PIN/CVV/password).",
        reason_te="మీ OTP/PIN/CVV లేదా పాస్‌వర్డ్ వంటి గోప్య సమాచారాన్ని సేకరించే ప్రయత్నం కనిపిస్తోంది.",
        skip_if_defensive=True,
    ),
    IndicatorRule(
        pattern=r"(?:otp|పిన్|పాస్‌వర్డ్).{0,25}(?:చెప్పండి|నమోదు చేయండి|ఎంటర్ చేయండి|పంపండి|ఇవ్వండి)",
        category="OTP theft",
        tactic="Credential requests",
        severity="high",
        weight=36.0,
        reason="Telugu phrase asks the recipient to disclose or enter an OTP, PIN, or password.",
        reason_te="ఈ తెలుగు వాక్యం OTP, PIN లేదా పాస్‌వర్డ్ చెప్పమని లేదా నమోదు చేయమని అడుగుతోంది.",
        skip_if_defensive=True,
    ),
    IndicatorRule(
        pattern=r"(?:debit card|credit card|card number|card expiry|bank login|aadhaar|pan)\s+(?:details|number|pin|cvv|otp|password|submit|verify)",
        category="Credential theft",
        tactic="Credential requests",
        severity="high",
        weight=32.0,
        reason="Requests sensitive banking card, login, or identity credentials.",
        reason_te="సున్నితమైన బ్యాంక్ కార్డ్, లాగిన్ లేదా గుర్తింపు వివరాలు అడుగుతోంది.",
        skip_if_defensive=True,
    ),
    IndicatorRule(
        pattern=r"(?:ఆధార్|బ్యాంక్ పాస్‌వర్డ్|కార్డ్ నంబర్|లాగిన్ వివరాలు).{0,25}(?:ఇవ్వండి|నమోదు|ధృవీకరించండి)",
        category="Credential theft",
        tactic="Credential requests",
        severity="high",
        weight=32.0,
        reason="Telugu phrase requests Aadhaar, card details, or banking login credentials.",
        reason_te="ఆధార్, కార్డ్ నంబర్ లేదా బ్యాంక్ లాగిన్ వివరాలను అడుగుతోంది.",
        skip_if_defensive=True,
    ),

    # --- KYC / Account Suspension Threats ---
    IndicatorRule(
        pattern=r"(?:kyc)\s+(?:update|pending|expired|expire|verification|verify|cheyyakapothe|cheyakapothe|గడువు ముగిసింది|అప్‌డేట్)",
        category="KYC fraud",
        tactic="Threats",
        severity="high",
        weight=26.0,
        reason="Claims KYC verification is pending or expired to pressure quick action.",
        reason_te="KYC అప్‌డేట్ పెండింగ్‌లో ఉందని లేదా గడువు ముగిసిందని భయపెట్టే ప్రయత్నం.",
    ),
    IndicatorRule(
        pattern=r"(?:ivala|eeroju|today|tonight|immediately|within\s+\d+\s*(?:hours?|hrs?|minutes?|mins?)|ఈరోజే|ఈరోజు|2\s*గంటల్లో|24\s*గంటల్లోపు)\s*.{0,28}(?:block|blocked|suspend|suspended|close|closed|deactivat|disconnect|avuthundi|avutundi|మూసివేయ|బ్లాక్|కట్)",
        category="Account suspension threats",
        tactic="Urgency",
        severity="high",
        weight=28.0,
        reason="Uses an urgent deadline combined with a threat of account or service blockage.",
        reason_te="తక్కువ సమయం ఇచ్చి ఖాతా లేదా సేవ బ్లాక్ అవుతుందని అత్యవసర ఒత్తిడి తెస్తోంది.",
    ),
    IndicatorRule(
        pattern=r"(?:account|sim|card|wallet|power|electricity|ఖాతా|సిమ్|కరెంట్|విద్యుత్)\s*.{0,25}(?:block|blocked|suspend|suspended|close|deactivat|disconnect|cut|avuthundi|avthundi|మూసివేయబడుతుంది|బ్లాక్ అవుతుంది|కట్ చేయబడుతుంది)",
        category="Account suspension threats",
        tactic="Fear",
        severity="high",
        weight=24.0,
        reason="Threatens account closure, SIM deactivation, or utility disconnection to induce fear.",
        reason_te="ఖాతా మూసివేత, SIM బ్లాక్ లేదా కరెంట్ కట్ అవుతుందని భయం కలిగిస్తోంది.",
    ),
    IndicatorRule(
        pattern=r"(?:cheyyakapothe|cheyakapothe|ledante|లేదంటే|చేయకపోతే)\s*.{0,25}(?:block|close|suspend|cut|debit|loss|మూసివేయ|డెబిట్|బ్లాక్)",
        category="KYC fraud",
        tactic="Threats",
        severity="high",
        weight=24.0,
        reason="Conditional threat warning of penalty or account loss if you do not comply.",
        reason_te="చెప్పిన పని చేయకపోతే నష్టం లేదా ఖాతా బ్లాక్ అవుతుందని బెదిరిస్తోంది.",
    ),

    # --- UPI / Payment Fraud & Remote Access ---
    IndicatorRule(
        pattern=r"(?:upi\s*pin|pin)\s*(?:enter|to receive|receive|accept|refund|ఎంటర్|నొక్కండి).{0,25}(?:receive|money|cashback|refund|జమ|రావడానికి|అవ్వడానికి|తిరిగి)?",
        category="UPI payment fraud",
        tactic="Payment pressure",
        severity="high",
        weight=35.0,
        reason="Asks to enter a UPI PIN to receive money or cashback — in UPI, a PIN is ONLY required to SEND money.",
        reason_te="డబ్బు రావడానికి UPI PIN అడుగుతోంది — UPI లో డబ్బు పంపడానికి మాత్రమే PIN అవసరం అవుతుంది.",
        skip_if_defensive=True,
    ),
    IndicatorRule(
        pattern=r"(?:scan|స్కాన్)\s+(?:this\s+|the\s+|ee\s+|ఈ\s+)?(?:qr|qr\s*code|క్యూఆర్)",
        category="UPI payment fraud",
        tactic="Payment pressure",
        severity="high",
        weight=30.0,
        reason="Asks you to scan a QR code, often used to trick users into authorizing outgoing UPI payments.",
        reason_te="QR కోడ్ స్కాన్ చేయమని అడుగుతోంది — ఇది డబ్బు మీ ఖాతా నుండి కట్ అవ్వడానికి దారితీయవచ్చు.",
        skip_if_defensive=True,
    ),
    IndicatorRule(
        pattern=r"(?:collect\s+request|request\s+accept|రిక్వెస్ట్\s+ఆమోదించి|accidentally\s+sent|mistake\s+ga|పొరపాటున)",
        category="UPI payment fraud",
        tactic="Emotional manipulation",
        severity="medium",
        weight=24.0,
        reason="Uses an accidental transfer or collect-request pretext commonly exploited in UPI refund scams.",
        reason_te="పొరపాటున డబ్బు పంపినట్లు నటించి రిక్వెస్ట్ ఆమోదించమని అడిగే UPI మోసం సూచన.",
    ),
    IndicatorRule(
        pattern=r"(?:anydesk|quicksupport|teamviewer|rustdesk|screen\s*share|స్క్రీన్\s*షేర్)",
        category="Banking fraud",
        tactic="Fake authority",
        severity="high",
        weight=36.0,
        reason="Asks to install a remote screen-sharing app — scammers use these to hijack banking apps.",
        reason_te="రిమోట్ స్క్రీన్-షేరింగ్ యాప్ (AnyDesk/QuickSupport) ఇన్‌స్టాల్ చేయమని అడుగుతోంది.",
        skip_if_defensive=True,
    ),

    # --- Suspicious Link Usage ---
    IndicatorRule(
        pattern=r"(?:click|tap|open)\s+(?:this|the|below|here|ee|link|on)\b|(?:link\s+click\s+chesi|link\s+open\s+chesi|ఈ\s+లింక్\s+క్లిక్\s+చేసి|లింక్\s+ద్వారా\s+చేరండి|ఇక్కడ\s+క్లిక్)",
        category="Phishing",
        tactic="Suspicious link usage",
        severity="medium",
        weight=16.0,
        reason="Explicitly urges the recipient to click or open an embedded link.",
        reason_te="మెసేజ్‌లోని లింక్‌ను క్లిక్ చేయమని లేదా ఓపెన్ చేయమని కోరుతోంది.",
        skip_if_defensive=True,
    ),

    # --- Lottery / Rewards / Investment / Job Scams ---
    IndicatorRule(
        pattern=r"(?:congratulations|you\s+(?:have\s+)?won|lucky\s+draw|lottery|giveaway|అభినందనలు|లాటరీ|బహుమతి|గెలుచుకుంది)",
        category="Lottery and reward scams",
        tactic="Reward bait",
        severity="medium",
        weight=22.0,
        reason="Promises an unexpected lottery win, prize, or giveaway to entice the user.",
        reason_te="ఊహించని లాటరీ, బహుమతి లేదా రివార్డ్ గెలిచినట్లు ఆశ చూపుతోంది.",
    ),
    IndicatorRule(
        pattern=r"(?:processing\s+fee|registration\s+fee|file\s+charge|shipping\s+charges|clearance\s+penalty|రిజిస్ట్రేషన్\s+ఫీజు|ప్రాసెసింగ్\s+ఫీజు|fee\s+pampandi|pay\s+.*fee)",
        category="Banking fraud",
        tactic="Payment pressure",
        severity="high",
        weight=28.0,
        reason="Demands an upfront processing, registration, shipping, or clearance fee.",
        reason_te="బహుమతి, లోన్ లేదా పార్సెల్ కోసం ముందస్తు ఫీజు చెల్లించమని ఒత్తిడి చేస్తోంది.",
    ),
    IndicatorRule(
        pattern=r"(?:work\s+from\s+home|part[\s-]?time\s+job|liking\s+youtube|telegram\s+task|earn\s+rs\.?\s*\d+|రోజుకు\s+రూ\.\s*\d+|ఇంటి\s+వద్ద\s+నుండే\s+పని|intlo\s+kurchoni|rojuku\s+\d+)",
        category="Fake job offers",
        tactic="Reward bait",
        severity="high",
        weight=26.0,
        reason="Matches common fake part-time/task-based job scams promising unusually high daily pay.",
        reason_te="తక్కువ శ్రమతో రోజుకు భారీ ఆదాయం వస్తుందని నమ్మించే నకిలీ జాబ్ స్కామ్ సూచన.",
    ),
    IndicatorRule(
        pattern=r"(?:guaranteed\s+\d+%|double\s+returns|guaranteed\s+profit|vip\s+(?:stock|profits|trading)|crypto\s+trading|గ్యారెంటీ\s+లాభం|invest\s+cheste)",
        category="Investment scams",
        tactic="Reward bait",
        severity="high",
        weight=28.0,
        reason="Promises guaranteed or unrealistic investment returns in a very short period.",
        reason_te="తక్కువ సమయంలో గ్యారెంటీ లేదా రెట్టింపు లాభాలు వస్తాయని ఆశ చూపే పెట్టుబడి మోసం.",
    ),
    IndicatorRule(
        pattern=r"(?:reward\s+points|cashback|expire\s+today|expiry|రివార్డ్\s+పాయింట్లు|క్యాష్‌బ్యాక్|గడువు\s+ముగుస్తాయి)",
        category="Phishing",
        tactic="Reward bait",
        severity="medium",
        weight=16.0,
        reason="Uses expiring reward points or cashback bait to push quick engagement.",
        reason_te="క్యాష్‌బ్యాక్ లేదా రివార్డ్ పాయింట్లు గడువు ముగుస్తాయని ఆశ చూపిస్తోంది.",
    ),

    # --- Government / Authority / Delivery / Impersonation ---
    IndicatorRule(
        pattern=r"(?:trai|income\s+tax\s+department|customs\s+(?:department|officer)|digital\s+arrest|cyber\s+crime\s+investigation|final\s+warning|ఆదాయపు\s+పన్ను|ప్రభుత్వ\s+ఉచిత\s+పథకం|చివరి\s+హెచ్చరిక|govt\s+free\s+scheme|police\s+case)",
        category="Fake government messages",
        tactic="Fake authority",
        severity="high",
        weight=26.0,
        reason="Invokes government, tax, customs, or law-enforcement authority to intimidate or bait action.",
        reason_te="ప్రభుత్వం, పన్ను శాఖ, TRAI లేదా పోలీసుల పేరుతో భయపెట్టే లేదా ఆశ చూపే ప్రయత్నం.",
    ),
    IndicatorRule(
        pattern=r"(?:parcel|courier|india\s*post|fedex|పార్సెల్|డెలివరీ).{0,40}(?:incomplete|wrong|hold|seized|returned|update|fee|తప్పుగా|ఆగిపోయింది|cancel)",
        category="Delivery scams",
        tactic="Urgency",
        severity="medium",
        weight=22.0,
        reason="Claims a parcel is held or has an address error to trick users into paying or clicking phishing links.",
        reason_te="పార్సెల్ అడ్రస్ తప్పుగా ఉందని లేదా ఆగిపోయిందని చెప్పి లింక్ క్లిక్ లేదా డబ్బు చెల్లించమనే మోసం.",
    ),
    IndicatorRule(
        pattern=r"(?:lost\s+my\s+phone|phone\s+poindi|ఫోన్\s+పోయింది|hospital\s+emergency|ఆసుపత్రిలో\s+ఉన్నాను|kotha\s+number|new\s+number).{0,55}(?:rs|rupees|upi|send|pampava|పంపండి|urgently|urgent)",
        category="Impersonation",
        tactic="Emotional manipulation",
        severity="high",
        weight=26.0,
        reason="Emergency-from-new-number pretext attempting to manipulate friends or family into wiring money.",
        reason_te="కొత్త నంబర్ నుండి అత్యవసర పరిస్థితి చెప్పి డబ్బు అడిగే ఇంపర్సోనేషన్ మోసం.",
    ),

    # --- General Urgency ---
    IndicatorRule(
        pattern=r"\b(?:urgent|urgently|immediately|right\s+now|asap|act\s+now|ventane|ippude|fast\s+ga)\b|వెంటనే|ఇప్పుడే|అత్యవసరంగా",
        category="Other suspicious activity",
        tactic="Urgency",
        severity="low",
        weight=8.0,
        reason="Uses urgency language to discourage pausing and verifying the message.",
        reason_te="తక్షణమే స్పందించాలని తొందరపెట్టే అత్యవసర పదాలు వాడింది.",
        skip_if_defensive=True,
    ),
]


def is_defensive_context(text: str) -> bool:
    return any(p.search(text) for p in _DEFENSIVE_PATTERNS)


def analyze_indicators(original_text: str, normalized_lower: str) -> Tuple[List[IndicatorEvidence], float, List[str], List[str]]:
    """
    Match bilingual indicator rules against the message.
    Returns (indicators, indicator_score_0_to_100, unique_categories, unique_tactics).
    """
    defensive = is_defensive_context(original_text)
    indicators: List[IndicatorEvidence] = []
    seen_phrases = set()
    category_weights = {}
    tactics_ordered: List[str] = []
    total_weight = 0.0

    # Match against original text first (preserving exact quote casing & Telugu),
    # then fallback to normalized lowercase for spelling-variant hits.
    for rule in INDICATOR_RULES:
        if defensive and rule.skip_if_defensive:
            continue
        match = re.search(rule.pattern, original_text, flags=re.IGNORECASE)
        if not match:
            match = re.search(rule.pattern, normalized_lower, flags=re.IGNORECASE)
        if not match:
            continue

        phrase = match.group(0).strip()
        phrase_key = (phrase.lower(), rule.tactic)
        if phrase_key in seen_phrases:
            continue
        seen_phrases.add(phrase_key)

        indicators.append(
            IndicatorEvidence(
                phrase=phrase,
                category=rule.category,
                tactic=rule.tactic,
                severity=rule.severity,  # type: ignore[arg-type]
                reason=rule.reason,
                reason_te=rule.reason_te,
            )
        )
        total_weight += rule.weight
        if rule.category != "Other suspicious activity":
            category_weights[rule.category] = category_weights.get(rule.category, 0.0) + rule.weight
        if rule.tactic not in tactics_ordered:
            tactics_ordered.append(rule.tactic)

    # Cap indicator score cleanly at 100 with slight diminishing returns
    score = min(100.0, round(total_weight if total_weight <= 75 else 75 + (total_weight - 75) * 0.45, 1))
    sorted_categories = [
        cat for cat, _ in sorted(category_weights.items(), key=lambda x: x[1], reverse=True)
    ]
    return indicators, score, sorted_categories, tactics_ordered
