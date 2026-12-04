---
name: egx-portfolio
description: >-
  محفظة البورصة المصرية والتنبيهات: تسجيل الشراء والبيع والتوزيعات والإيداع والسحب، حساب متوسط
  التكلفة والربح المحقق وغير المحقق والتوزيع القطاعي بالجنيه، وتنبيهات السعر وRSI والإشارات
  الفنية. Use when the user says "اشتريت 100 سهم COMI بـ 125"، "بعت..."، "خدت كوبون"، "محفظتي
  عاملة إيه"، "كسبت كام"، "نبّهني لو TMGH عدّى 90"، "نبّهني لو السهم نزل تحت..."، "شيل التنبيه"،
  "my EGX portfolio", "price alert".
argument-hint: "[buy|sell|dividend|deposit|withdraw|history] | alerts ..."
---

# egx-portfolio

الملفات الشخصية (portfolio.json, alerts.json, config.json) في المستودع **الخاص** `hewazy/egx-data`،
متنسخ جنب bodymap في `../egx-data`. النظام بيلاقيه تلقائيًا.

**في أول الجلسة:** لو `../egx-data` مش موجود، ضيفه بـ add_repo (owner hewazy, repo egx-data,
access push) وانسخه للمسار اللي الأداة بتقوله، ويكون جنب bodymap. بعدين شغّل `python3 egx/egx.py sync pull`.
**بعد أي تعديل** (عملية، تنبيه، إعداد): `python3 egx/egx.py sync push`.

المستودع bodymap **عام**: ماتحطش المحفظة أو أي ملف شخصي فيه أبدًا.

## المحفظة

```bash
python3 egx/egx.py portfolio                                   # المراكز والأرباح
python3 egx/egx.py portfolio deposit --amount 100000 [--date YYYY-MM-DD]
python3 egx/egx.py portfolio buy COMI --qty 100 --price 125.5 [--date ...] [--note "..."]
python3 egx/egx.py portfolio sell COMI --qty 50 --price 130
python3 egx/egx.py portfolio dividend COMI --qty 100 --price 1.5   # كوبون 1.5 ج للسهم × 100 سهم
python3 egx/egx.py portfolio withdraw --amount 5000
python3 egx/egx.py portfolio history
```

- العمولة بتتحسب تلقائيًا (`fee_pct` في config، افتراضي 0.15%). لو المستخدم قال إن عمولة السمسار
  غير كده، عدّلها في `egx/user/config.json`.
- قبل التسجيل، اعرض العملية في سطر (نوع، سهم، كمية، سعر، تاريخ) ولو أي حاجة ناقصة أو مش واضحة (التاريخ، السعر) اسأل. التاريخ الافتراضي النهارده.
- بعد التسجيل اعرض `portfolio`.

## التنبيهات

```bash
python3 egx/egx.py alerts                                       # القايمة
python3 egx/egx.py alerts add TMGH --type above --value 90 [--note "..."]
python3 egx/egx.py alerts add COMI --type below --value 118
python3 egx/egx.py alerts add ETEL --type pct_down --value 5     # هبوط يومي 5%+
python3 egx/egx.py alerts add ABUK --type rsi_below --value 30
python3 egx/egx.py alerts add SWDY --type setup [--value golden_cross]
python3 egx/egx.py alerts remove <id>
python3 egx/egx.py alerts rearm [<id>|TICKER]
python3 egx/egx.py alerts check                                 # على آخر إغلاق
```

التنبيهات بتتفحص على **الإغلاق اليومي** (البيانات المجانية يومية بس)، مش لحظيًا. التنبيه بيوصل
في الملخص اليومي (`/egx-brief`) اللي المهمة المجدولة بتبعته كإشعار على تطبيق Claude. قول ده للمستخدم.
تنبيهات above/below بتتقفل بعد ما تتحقق لحد `rearm`.

## ملحوظة عن الحفظ

لو المستودع الخاص مش متاح (add_repo اترفض)، الملفات هتتحفظ في `egx/user/` محليًا وهتضيع مع
نهاية الجلسة. قول ده للمستخدم صراحةً.
