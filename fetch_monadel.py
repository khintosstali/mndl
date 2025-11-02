import os
import re
import sys
import requests
from pathlib import Path
from datetime import datetime
from bs4 import BeautifulSoup

# ================== CONFIG FROM ENV ==================
BASE_URL = "https://learnwithmonadel.com"
LOGIN_URL = f"{BASE_URL}/license-server/public/login"
VIDEO_URL_TMPL = f"{BASE_URL}/license-server/public/video/{{vid}}"

EMAIL = os.getenv("MONADEL_EMAIL", "user5604@monadel.com")
PASSWORD = os.getenv("MONADEL_PASSWORD", "580051214")
DEVICE_ID = os.getenv("MONADEL_DEVICE_ID", "69076e6dd7f3e")

MAX_VIDEO_ID = int(os.getenv("MAX_VIDEO_ID", "200"))

OUT_TXT = Path("videos_fresh.txt")

TG_TOKEN = os.getenv("TG_TOKEN")        # from GitHub secrets
TG_CHAT_ID = os.getenv("TG_CHAT_ID")    # from GitHub secrets

# your custom titles
TITLE_MAP = {
    1: "مدخل إلى التسويق بالعمولة: كل ما تحتاج معرفته",
    2: "ما هو الـ CPA؟ شرح بسيط للمبتدئين",
    3: "تعلم التسويق الإلكتروني عبر البريد: الجزء النظري",
    4: "كيفية التسجيل والقبول على منصة Ogads خطوة بخطوة",
    5: "كيفية الحصول على نيتش مربح",
    6: "إنشاء مدونة احترافية لتحقيق أرباح من الأفلييت ماركتينغ",
    7: "طريقة إنشاء Content Locker وصفحة هبوط عالية التحويل",
    8: "تثبيت تطبيق لإرسال البريد الإلكتروني",
    9: "إعداد اسم النطاق والبريد الإلكتروني على Namecheap",
    10: "شرح تثبيت وتهيئة PowerMTA 5.0",
    11: "كيفية استخدام Private Mirror في نطاق CPA / OGAds",
    12: "كيفية ربط PowerMTA مع تطبيق الإرسال",
    13: "تصميم فيديو احترافي متوافق مع عروض CPA",
    14: "إعداد بروكسي على الحاسوب",
    15: "أفضل طرق جلب الترافيك المستهدف لعروض CPA",
    16: "إعداد بروكسي على الحاسوب",
    17: "استراتيجيات فعالة لجلب الترافيك لتسويق المنتجات",
    18: "طريقة رفع صفحة الهبوط مجاناً بدون استضافة مدفوعة",
    19: "إعداد بروكسي على الهاتف",
    20: "إعداد بروكسي على الهاتف",
    21: "تصميم فيديو احترافي متوافق مع TikTok وكيفية الحصول على ترافيك ضخم",
    22: "حلول فعّالة لمشكلة ضعف المشاهدات في YouTube Shorts",
    23: "طريقة إعادة توجيه صفحة الهبوط لتجنب حظرها على TikTok",
    24: "شرح إستراتيجية الإحماء IP",
    25: "استخراج الإيميلات المستهدفة",
    26: "إنشاء صفحة هبوط لجمع الإيميلات المستهدفة",
    27: "إنشاء رسالة بريد إلكتروني احترافية",
    28: "حل مشاكل Bitvise والتطبيق الإرسال",
    31: "شروط تفعيل ptr record على KAMATERA",
}

GENERIC_WORDS = [
    "learn with monadel",
    "learnwithmonadel",
    "cours -",
    "cours –",
    "cours —",
    "cours",
    "course -",
]


def is_generic_title(txt: str) -> bool:
    if not txt:
        return True
    low = txt.lower().strip()
    if len(low) < 4:
        return True
    for g in GENERIC_WORDS:
        if g in low:
            return True
    return False


def get_csrf(session: requests.Session) -> str:
    r = session.get(LOGIN_URL, verify=False)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    token_el = soup.find("input", {"name": "_token"})
    if not token_el or not token_el.get("value"):
        raise RuntimeError("cannot find CSRF token")
    return token_el["value"]


def login(session: requests.Session):
    print("[+] login ...")
    csrf = get_csrf(session)
    data = {
        "_token": csrf,
        "email": EMAIL,
        "password": PASSWORD,
        "remember": "on",
        "device_id": DEVICE_ID,
    }
    r = session.post(LOGIN_URL, data=data, verify=False, allow_redirects=True)
    if "public/login" in r.url:
        raise RuntimeError("login failed – check creds")
    print("[+] logged in ✅")


def extract_video_info(html: str):
    soup = BeautifulSoup(html, "html.parser")

    candidates = []
    if soup.title and soup.title.text:
        candidates.append(soup.title.text.strip())

    for tag in ["h1", "h2", "h3", "h4", "h5"]:
        for el in soup.find_all(tag):
            txt = el.get_text(" ", strip=True)
            if txt:
                candidates.append(txt)

    best_title = None
    for cand in candidates:
        if not is_generic_title(cand):
            if not best_title or len(cand) > len(best_title):
                best_title = cand

    iframe = soup.find("iframe", src=re.compile(r"player\.vdocipher\.com"))
    iframe_src = iframe.get("src") if iframe else None
    return best_title, iframe_src


def fetch_videos(session: requests.Session, max_id: int):
    videos = []
    print(f"[+] enumerating /video/1 .. /video/{max_id} ...")
    for vid in range(1, max_id + 1):
        url = VIDEO_URL_TMPL.format(vid=vid)
        r = session.get(url, verify=False, timeout=15)
        if r.status_code != 200:
            continue
        parsed_title, vdo = extract_video_info(r.text)
        if not vdo:
            continue

        if vid in TITLE_MAP:
            title = TITLE_MAP[vid]
        else:
            if not parsed_title or is_generic_title(parsed_title):
                title = f"Video {vid}"
            else:
                title = parsed_title

        title = title.replace("\n", " ").strip()
        print(f"{vid}: {title} | {vdo}")
        videos.append((vid, title, vdo))
    return videos


def save_txt(videos):
    lines = []
    for i, (vid, title, link) in enumerate(videos, 1):
        lines.append(f"{i}: {title} | {link}")
    OUT_TXT.write_text("\n".join(lines), encoding="utf-8")
    print(f"[+] saved to {OUT_TXT.resolve()}")


def send_to_telegram(videos):
    if not TG_TOKEN or not TG_CHAT_ID:
        print("[!] Telegram not configured (no TG_TOKEN or TG_CHAT_ID)")
        return

    lines = [f"🔥 Fresh links {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"]
    for i, (_, title, link) in enumerate(videos[:10], 1):
        lines.append(f"{i}. {title}\n{link}")

    text = "\n".join(lines)
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": TG_CHAT_ID, "text": text})
    if not r.ok:
        print("[!] Telegram error:", r.text)
    else:
        print("[+] Telegram sent ✅")


def main():
    try:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    except Exception:
        pass

    s = requests.Session()
    login(s)
    videos = fetch_videos(s, MAX_VIDEO_ID)
    print(f"[+] total videos found: {len(videos)}")
    save_txt(videos)
    send_to_telegram(videos)


if __name__ == "__main__":
    main()
