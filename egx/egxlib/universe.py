"""The EGX universe: tickers checked against Yahoo Finance (suffix .CA) on
2026-12-03, with Arabic names where known and a sector for each.

Add a ticker to user/config.json "extra_tickers" to track it too; it is
checked on the next `egx.py update`.
"""

BANKS = "بنوك"
REAL_ESTATE = "عقارات"
FIN = "خدمات مالية"
CHEM = "كيماويات وأسمدة"
FOOD = "أغذية ومشروبات"
INDUSTRY = "صناعة ومواد بناء"
TELECOM = "اتصالات وتكنولوجيا"
HEALTH = "رعاية صحية وأدوية"
ENERGY = "طاقة وبترول"
CONSUMER = "سلع استهلاكية"
TOURISM = "سياحة وترفيه"
TRANSPORT = "نقل وشحن"
EDU = "تعليم"
CONTRACT = "مقاولات"
BASIC = "موارد أساسية"
MEDIA = "إعلام"
INSURANCE = "تأمين"

# ticker: (Arabic name or "", sector)
STOCKS = {
    "COMI": ("البنك التجاري الدولي", BANKS),
    "ADIB": ("مصرف أبوظبي الإسلامي - مصر", BANKS),
    "HDBK": ("بنك التعمير والإسكان", BANKS),
    "EXPA": ("البنك المصري لتنمية الصادرات", BANKS),
    "CIEB": ("كريدي أجريكول مصر", BANKS),
    "SAUD": ("بنك البركة مصر", BANKS),
    "CANA": ("بنك قناة السويس", BANKS),
    "FAIT": ("بنك فيصل الإسلامي", BANKS),
    "FAITA": ("بنك فيصل الإسلامي (دولار)", BANKS),
    "EGBE": ("البنك المصري الخليجي", BANKS),
    "TMGH": ("طلعت مصطفى القابضة", REAL_ESTATE),
    "ORHD": ("أوراسكوم للتنمية مصر", REAL_ESTATE),
    "PHDC": ("بالم هيلز للتعمير", REAL_ESTATE),
    "OCDI": ("السادس من أكتوبر للتنمية (سوديك)", REAL_ESTATE),
    "EMFD": ("إعمار مصر للتنمية", REAL_ESTATE),
    "HELI": ("مصر الجديدة للإسكان والتعمير", REAL_ESTATE),
    "ZMID": ("زهراء المعادي للاستثمار والتعمير", REAL_ESTATE),
    "ARAB": ("المطورون العرب القابضة", REAL_ESTATE),
    "AMER": ("عامر جروب القابضة", REAL_ESTATE),
    "ELKA": ("القاهرة للإسكان والتعمير", REAL_ESTATE),
    "PRDC": ("بايونيرز بروبرتيز", REAL_ESTATE),
    "ELSH": ("الشمس للإسكان والتعمير", REAL_ESTATE),
    "AREH": ("المجموعة المصرية العقارية", REAL_ESTATE),
    "RREI": ("العرب للاستثمار العقاري", REAL_ESTATE),
    "IDRE": ("الإسماعيلية للتنمية والاستثمار العقاري", REAL_ESTATE),
    "UNIT": ("المتحدة للإسكان والتعمير", REAL_ESTATE),
    "EHDR": ("المصريين للإسكان والتنمية", REAL_ESTATE),
    "GGCC": ("الجيزة العامة للمقاولات", CONTRACT),
    "UEGC": ("السعيد للمقاولات", CONTRACT),
    "NCCW": ("النصر للأعمال المدنية", CONTRACT),
    "ORAS": ("أوراسكوم كونستراكشون", CONTRACT),
    "DAPH": ("التعمير والاستشارات الهندسية", CONTRACT),
    "HRHO": ("مجموعة إي إف جي القابضة", FIN),
    "BTFH": ("بلتون القابضة", FIN),
    "CCAP": ("القلعة للاستثمارات المالية", FIN),
    "EFIH": ("إي فاينانس للاستثمارات المالية والرقمية", TELECOM),
    "FWRY": ("فوري", TELECOM),
    "ASPI": ("أسباير كابيتال", FIN),
    "OIH": ("أوراسكوم للاستثمار القابضة", FIN),
    "OFH": ("أوراسكوم المالية القابضة", FIN),
    "CICH": ("سي آي كابيتال القابضة", FIN),
    "RAYA": ("راية القابضة", FIN),
    "ACAMD": ("العربية لإدارة الأصول والتنمية", FIN),
    "BINV": ("بي إنفستمنتس القابضة", FIN),
    "AMIA": ("الملتقى العربي للاستثمارات", FIN),
    "ODIN": ("أودن للاستثمارات", FIN),
    "SEIG": ("السعودية المصرية للاستثمار والتمويل", FIN),
    "EBSC": ("أصول للوساطة", FIN),
    "EOSB": ("العروبة للوساطة", FIN),
    "NAHO": ("نعيم القابضة", FIN),
    "ICID": ("الدولية للاستثمار والتنمية", FIN),
    "AFDI": ("الأهلي للتنمية والاستثمار", FIN),
    "EFIC": ("المالية والصناعية المصرية", CHEM),
    "ETEL": ("المصرية للاتصالات", TELECOM),
    "RACC": ("راية لخدمات مراكز الاتصالات", TELECOM),
    "EGSA": ("المصرية للأقمار الصناعية (نايل سات)", TELECOM),
    "MFPC": ("مصر لإنتاج الأسمدة (موبكو)", CHEM),
    "ABUK": ("أبوقير للأسمدة", CHEM),
    "SKPC": ("سيدي كرير للبتروكيماويات", CHEM),
    "EGCH": ("الصناعات الكيماوية المصرية (كيما)", CHEM),
    "MICH": ("مصر للصناعات الكيماوية", CHEM),
    "KZPC": ("كفر الزيات للمبيدات", CHEM),
    "SMFR": ("سماد مصر (إيجيفرت)", CHEM),
    "AMOC": ("الإسكندرية للزيوت المعدنية (أموك)", ENERGY),
    "ZEOT": ("الزيوت المستخلصة ومنتجاتها", FOOD),
    "EAST": ("الشرقية للدخان", CONSUMER),
    "EFID": ("إيديتا للصناعات الغذائية", FOOD),
    "JUFO": ("جهينة للصناعات الغذائية", FOOD),
    "DOMT": ("العربية للصناعات الغذائية (دومتي)", FOOD),
    "OLFI": ("عبور لاند للصناعات الغذائية", FOOD),
    "SUGR": ("الدلتا للسكر", FOOD),
    "AJWA": ("أجواء للصناعات الغذائية", FOOD),
    "POUL": ("القاهرة للدواجن", FOOD),
    "MPCO": ("المنصورة للدواجن", FOOD),
    "ISMA": ("الإسماعيلية مصر للدواجن", FOOD),
    "ADPC": ("العربية لمنتجات الألبان", FOOD),
    "IFAP": ("الدولية للمحاصيل الزراعية", FOOD),
    "WCDF": ("مطاحن ومخابز وسط وغرب الدلتا", FOOD),
    "SWDY": ("السويدي إليكتريك", INDUSTRY),
    "ELEC": ("الكابلات الكهربائية المصرية", INDUSTRY),
    "GBCO": ("جي بي كورب", CONSUMER),
    "MTIE": ("إم إم جروب للصناعة والتجارة", CONSUMER),
    "ORWE": ("النساجون الشرقيون", CONSUMER),
    "LCSW": ("ليسيكو مصر", INDUSTRY),
    "PRCL": ("العامة لمنتجات الخزف والصيني", INDUSTRY),
    "CERA": ("العربية للخزف (سيراميكا ريماس)", INDUSTRY),
    "ECAP": ("العز للسيراميك والبورسلين (الجوهرة)", INDUSTRY),
    "ARCC": ("العربية للأسمنت", INDUSTRY),
    "MCQE": ("مصر للأسمنت - قنا", INDUSTRY),
    "GDWA": ("جدوى للتنمية الصناعية", INDUSTRY),
    "DSCW": ("دايس للملابس الجاهزة", CONSUMER),
    "KABO": ("النصر للملابس والمنسوجات (كابو)", CONSUMER),
    "SPIN": ("الإسكندرية للغزل والنسيج", CONSUMER),
    "APSW": ("يونيراب للغزل والنسيج", CONSUMER),
    "ACGC": ("العربية لحليج الأقطان", CONSUMER),
    "EGAL": ("مصر للألومنيوم", BASIC),
    "IRON": ("الحديد والصلب المصرية", BASIC),
    "ATQA": ("مصر الوطنية للصلب - عتاقة", BASIC),
    "ASCM": ("أسيك للتعدين (أسكوم)", BASIC),
    "ISPH": ("ابن سينا فارما", HEALTH),
    "CLHO": ("مستشفى كليوباترا", HEALTH),
    "RMDA": ("العاشر من رمضان للأدوية (راميدا)", HEALTH),
    "NIPH": ("النيل للأدوية", HEALTH),
    "SPMD": ("سبيد ميديكال", HEALTH),
    "NINH": ("مستشفى النزهة الدولي", HEALTH),
    "OCPH": ("أكتوبر فارما", HEALTH),
    "CPCI": ("القاهرة للأدوية", HEALTH),
    "ALCN": ("الإسكندرية لتداول الحاويات", TRANSPORT),
    "CSAG": ("القناة للتوكيلات الملاحية", TRANSPORT),
    "ETRS": ("إيجيترانس", TRANSPORT),
    "SCTS": ("قناة السويس لتوطين التكنولوجيا", INDUSTRY),
    "EGTS": ("المصرية للمنتجعات السياحية", TOURISM),
    "ROTO": ("رواد السياحة", TOURISM),
    "SDTI": ("شارم دريمز للاستثمار السياحي", TOURISM),
    "RTVC": ("رمكو لإنشاء القرى السياحية", TOURISM),
    "MPRC": ("مدينة الإنتاج الإعلامي", MEDIA),
    "TALM": ("تعليم لخدمات الإدارة", EDU),
    "CIRA": ("القاهرة للاستثمار والتنمية العقارية (سيرا)", EDU),
    "MOED": ("المصرية لنظم التعليم الحديثة", EDU),
    "MOIN": ("المهندس للتأمين", INSURANCE),
    "DEIN": ("الدلتا للتأمين", INSURANCE),
}

INDEX = "^CASE30"
INDEX_NAME = "EGX30"


def yahoo_symbol(ticker):
    return ticker if ticker.startswith("^") else ticker + ".CA"


def tickers(cfg=None):
    out = list(STOCKS)
    for t in (cfg or {}).get("extra_tickers", []) or []:
        t = t.upper().replace(".CA", "")
        if t not in out:
            out.append(t)
    return out


def name_ar(ticker, fallback=""):
    n = STOCKS.get(ticker, ("", ""))[0]
    return n or fallback or ticker


def sector(ticker):
    return STOCKS.get(ticker, ("", "أخرى"))[1] or "أخرى"
