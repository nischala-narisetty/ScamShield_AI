import type { LanguageOption } from "@/types";

export const LANGUAGE_OPTIONS: { value: LanguageOption; label: string }[] = [
  { value: "auto", label: "Auto Detect" },
  { value: "en", label: "English" },
  { value: "te", label: "Telugu (తెలుగు)" },
  { value: "roman-te", label: "Roman Telugu" },
  { value: "code-mixed", label: "Code-Mixed (TE + EN)" },
];

export const AGE_RANGES = ["13-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"];

export const OCCUPATIONS = [
  { value: "student", label: "Student" },
  { value: "salaried_employee", label: "Salaried Employee" },
  { value: "business_owner", label: "Business Owner" },
  { value: "homemaker", label: "Homemaker" },
  { value: "retired", label: "Retired" },
  { value: "freelancer", label: "Freelancer" },
  { value: "public_sector", label: "Public Sector" },
  { value: "other", label: "Other" },
];

export interface DemoExample {
  id: string;
  label: string;
  language: LanguageOption;
  kind: "Scam Example" | "Legitimate Example";
  message: string;
  url?: string;
}

export const DEMO_MESSAGES: DemoExample[] = [
  {
    id: "ex-roman-kyc",
    label: "Roman Telugu KYC Scam",
    language: "roman-te",
    kind: "Scam Example",
    message:
      "Mee bank account ivala block avuthundi. KYC update cheyyakapothe account close. Ee link click chesi OTP enter cheyyandi https://sbi.co.in.fake-login.com",
    url: "https://sbi.co.in.fake-login.com",
  },
  {
    id: "ex-te-upi",
    label: "Telugu UPI Cashback Scam",
    language: "te",
    kind: "Scam Example",
    message:
      "ముఖ్య గమనిక: మీ PhonePe ఖాతాపై రూ. 10,000 క్యాష్‌బ్యాక్ వచ్చింది. డబ్బు మీ బ్యాంక్ ఖాతాలో జమ అవ్వడానికి మీ UPI PIN ఎంటర్ చేయండి.",
  },
  {
    id: "ex-mixed-job",
    label: "Code-Mixed Job Scam",
    language: "code-mixed",
    kind: "Scam Example",
    message:
      "Work from home opportunity! రోజుకు Rs 4,000 earn చేయండి by liking YouTube videos. Join Telegram group now http://bit.ly/fakework99",
    url: "http://bit.ly/fakework99",
  },
  {
    id: "ex-en-govt",
    label: "English Tax Refund Phish",
    language: "en",
    kind: "Scam Example",
    message:
      "Income Tax Department Notice: Your tax refund of Rs 18,450 is approved. Submit bank login details and debit card PIN on http://itd-refund-claim.club.",
    url: "http://itd-refund-claim.club",
  },
  {
    id: "ex-legit-otp",
    label: "Legitimate Bank OTP Warning",
    language: "en",
    kind: "Legitimate Example",
    message:
      "Your OTP for login is 482910. Do not share this OTP with anyone including bank staff. Valid for 10 minutes.",
  },
  {
    id: "ex-legit-te",
    label: "Legitimate Telugu Chat",
    language: "te",
    kind: "Legitimate Example",
    message:
      "శుభోదయం! ఈరోజు సాయంత్రం 6 గంటలకు అందరం కలిసి భోజనం చేద్దాం. నువ్వు టైమ్ కి వచ్చేయ్.",
  },
];

export const DEMO_URLS = [
  { label: "Deceptive SBI Subdomain", url: "https://sbi.co.in.fake-login.com/kyc" },
  { label: "Raw IP Phishing URL", url: "http://192.168.1.50:8080/yono-login" },
  { label: "Shortened Link", url: "https://bit.ly/fakejobte" },
  { label: "Official SBI Domain", url: "https://sbi.co.in" },
];

export const SAFETY_TIPS = [
  {
    title: "UPI PIN Is Only for Sending Money",
    body: "You never need to enter a UPI PIN or scan a QR code to receive money, refunds, or cashback.",
    te: "డబ్బు స్వీకరించడానికి UPI PIN ఎప్పుడూ అవసరం లేదు.",
  },
  {
    title: "Read Domains Right-to-Left",
    body: "In https://sbi.co.in.fake-login.com, the actual registered domain is fake-login.com — everything before it is just a deceptive subdomain.",
    te: "లింక్ లో '/' ముందు ఉండే చివరి రెండు పదాలే అసలు డొమైన్ పేరు.",
  },
  {
    title: "HTTPS Does Not Guarantee Legitimacy",
    body: "The padlock icon only means your connection is encrypted. Phishing websites routinely obtain free SSL certificates.",
    te: "HTTPS చిహ్నం ఉన్నంత మాత్రాన వెబ్‌సైట్ నిజమైనదని అర్థం కాదు.",
  },
  {
    title: "Never Install Remote Support Apps for Callers",
    body: "If someone claiming to be bank support asks you to install AnyDesk or QuickSupport, hang up immediately.",
    te: "తెలియని వ్యక్తులు చెబితే AnyDesk లేదా QuickSupport యాప్‌లు ఇన్‌స్టాల్ చేయవద్దు.",
  },
  {
    title: "Report Financial Fraud Immediately in India",
    body: "Call the National Cyber Crime Helpline at 1930 and file a complaint at cybercrime.gov.in as soon as possible.",
    te: "డబ్బు కోల్పోతే వెంటనే 1930 కు కాల్ చేసి cybercrime.gov.in లో ఫిర్యాదు చేయండి.",
  },
];

export const SUGGESTED_CHAT_QUESTIONS = [
  "Ee message scam aa?",
  "Naku OTP adigaru, em cheyyali?",
  "I clicked a suspicious link. What should I do?",
  "How can I report online fraud in India?",
  "I lost money to a scam. What should I do immediately?",
  "Is https://sbi.co.in.fake-login.com genuine?",
];
