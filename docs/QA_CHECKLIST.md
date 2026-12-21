# چک‌لیست تضمین کیفیت (QA) — ترمینو

- **تاریخ بررسی:**
- **بررسی‌کننده:** ثنا
- **مرجع کد:** `develop` / `sana/07-role-guards-and-qa`

## ۱. ماتریس دسترسی مستقیم URL و ریدایرکت

| نقش | مسیرهای مجاز (انتظار 200) | مسیرهای غیرمجاز (انتظار 302 + پیام خطا) | وضعیت |
| :--- | :--- | :--- | :--- |
| `student` | `/enrollment/`, `/enrollment/schedule/`, `/academics/transcript/`, `/finance/` | `/professor/courses/`, `/management/registrar/`, `/management/department/` | [ ] |
| `professor` | `/professor/courses/` | `/enrollment/`, `/enrollment/schedule/`, `/academics/transcript/`, `/finance/`, `/management/` | [ ] |
| `registrar` | `/management/registrar/` | `/enrollment/`, `/academics/transcript/`, `/finance/`, `/management/department/` | [ ] |
| `department_head` | `/management/department/`, `/management/registrar/`, `/professor/courses/` | `/enrollment/`, `/academics/transcript/`, `/finance/` | [ ] |

## ۲. رابط کاربری، منوها و ریسپانسیو

- [ ] سایدبار دسکتاپ برای هر ۴ نقش و `superuser` فقط لینک‌های مجاز را نشان می‌دهد.
- [ ] نوار پایین موبایل (`.mobile-bottom-nav`) در عرض ۳۷۵px و ۳۹۰px بدون سرریز افقی و هم‌پوشانی است.
- [ ] جدول‌ها در موبایل با `data-label` خوانا هستند.
- [ ] سوییچ تم شب/روز (`termino-theme`) در `base_portal.html` و صفحات اختصاصی بدون پرش رنگ کار می‌کند.
- [ ] Toast پیام‌های خطا/موفقیت پس از ریدایرکت نمایش داده می‌شوند و با رفرش تکرار نمی‌شوند.
