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

الملفات الشخصية في `egx/user/` (portfolio.json, alerts.json, config.json) ومتتجاهلة في git، لأن
المستودع **عام**. ماتعملش لها commit أبدًا ولا تنقلها لمكان متتبّع.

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

## ملحوظة مهمة عن الحفظ

الجلسات السحابية مؤقتة: ملفات `egx/user/` بتضيع لما الجلسة تخلص، إلا لو المستخدم اختار مكان حفظ دائم
(مثلاً مستودع خاص). لو ده مش متظبط، فكّر المستخدم مرة واحدة.
