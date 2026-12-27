"""Multilingual localization dictionary (O'zbekcha, Русский, English) and Tashkent district metadata."""

from __future__ import annotations

from typing import Any

SUPPORTED_LANGS: tuple[str, ...] = ("uz", "ru", "en")

LANG_DISPLAY: dict[str, str] = {
    "uz": "🇺🇿 O'zbekcha",
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
}

DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "Bektemir": (41.2225, 69.3342),
    "Chilonzor": (41.2747, 69.2008),
    "Mirabad": (41.2934, 69.2785),
    "Mirzo Ulugbek": (41.3412, 69.3375),
    "Olmazor": (41.3514, 69.2238),
    "Sergeli": (41.2195, 69.2241),
    "Shayxontohur": (41.3248, 69.2416),
    "Uchtepa": (41.2882, 69.1645),
    "Yakkasaroy": (41.2820, 69.2535),
    "Yangihayot": (41.1986, 69.2165),
    "Yashnobod": (41.2925, 69.3420),
    "Yunusobod": (41.3658, 69.2885),
}

DISTRICT_LABELS: dict[str, dict[str, str]] = {
    "Bektemir": {"uz": "Bektemir tumani", "ru": "Бектемирский р-н", "en": "Bektemir"},
    "Chilonzor": {"uz": "Chilonzor tumani", "ru": "Чиланзарский р-н", "en": "Chilonzor"},
    "Mirabad": {"uz": "Mirobod tumani", "ru": "Мирабадский р-н", "en": "Mirabad"},
    "Mirzo Ulugbek": {"uz": "Mirzo Ulug'bek tumani", "ru": "Мирзо-Улугбекский р-н", "en": "Mirzo Ulugbek"},
    "Olmazor": {"uz": "Olmazor tumani", "ru": "Алмазарский р-н", "en": "Olmazor"},
    "Sergeli": {"uz": "Sergeli tumani", "ru": "Сергелийский р-н", "en": "Sergeli"},
    "Shayxontohur": {"uz": "Shayxontohur tumani", "ru": "Шайхантахурский р-н", "en": "Shayxontohur"},
    "Uchtepa": {"uz": "Uchtepa tumani", "ru": "Учтепинский р-н", "en": "Uchtepa"},
    "Yakkasaroy": {"uz": "Yakkasaroy tumani", "ru": "Яккасарайский р-н", "en": "Yakkasaroy"},
    "Yangihayot": {"uz": "Yangihayot tumani", "ru": "Янгихаётский р-н", "en": "Yangihayot"},
    "Yashnobod": {"uz": "Yashnobod tumani", "ru": "Яшнабадский р-н", "en": "Yashnobod"},
    "Yunusobod": {"uz": "Yunusobod tumani", "ru": "Юнусабадский р-н", "en": "Yunusobod"},
}

PROPERTY_TYPE_LABELS: dict[str, dict[str, str]] = {
    "Apartment": {"uz": "Kvartira", "ru": "Квартира", "en": "Apartment"},
    "House": {"uz": "Hovli / Uy", "ru": "Дом / Коттедж", "en": "House"},
    "Townhouse": {"uz": "Taunxaus", "ru": "Таунхаус", "en": "Townhouse"},
}

BUILDING_TYPE_LABELS: dict[str, dict[str, str]] = {
    "New building": {"uz": "Yangi qurilgan bino (Novostroyka)", "ru": "Новостройка", "en": "New building"},
    "Secondary": {"uz": "Ikkilamchi bozor (Vtorichka)", "ru": "Вторичный рынок", "en": "Secondary"},
    "Unknown": {"uz": "Noma'lum", "ru": "Не указано", "en": "Unknown"},
}

CONDITION_LABELS: dict[str, dict[str, str]] = {
    "Euro / Modern": {"uz": "Yevrota'mir / Zamonaviy", "ru": "Евроремонт / Дизайнерский", "en": "Euro / Modern"},
    "Cosmetic / Good": {"uz": "Kosmetik / Yaxshi ta'mir", "ru": "Косметический / Хороший", "en": "Cosmetic / Good"},
    "Shell / Rough finish": {"uz": "Qora suvoq (Korobka)", "ru": "Черновая / Коробка", "en": "Shell / Rough finish"},
    "Needs renovation": {"uz": "Ta'mir talab", "ru": "Требует ремонта", "en": "Needs renovation"},
    "Unknown": {"uz": "Ko'rsatilmagan", "ru": "Не указано", "en": "Unknown"},
}

RELIABILITY_LABELS: dict[str, dict[str, str]] = {
    "High": {"uz": "Yuqori ishonchlilik", "ru": "Высокая надёжность", "en": "High Reliability"},
    "Moderate": {"uz": "O'rtacha ishonchlilik", "ru": "Средняя надёжность", "en": "Moderate Reliability"},
    "Low": {"uz": "Past ishonchlilik (ekstrapolyatsiya)", "ru": "Низкая надёжность (экстраполяция)", "en": "Low Reliability"},
}

FEATURE_LABELS: dict[str, dict[str, str]] = {
    "area": {"uz": "Maydon (m²)", "ru": "Площадь (м²)", "en": "Area (m²)"},
    "log_area": {"uz": "Log(Maydon)", "ru": "Log(Площадь)", "en": "Log(Area)"},
    "rooms": {"uz": "Xonalar soni", "ru": "Комнатность", "en": "Rooms"},
    "area_per_room": {"uz": "Xona o'rtacha maydoni", "ru": "Площадь на комнату", "en": "Area per Room"},
    "floor": {"uz": "Qavat", "ru": "Этаж", "en": "Floor"},
    "total_floors": {"uz": "Bino qavatliligi", "ru": "Этажность дома", "en": "Total Floors"},
    "floor_ratio": {"uz": "Qavat nisbati", "ru": "Отношение этажа", "en": "Floor Ratio"},
    "floors_remaining_above": {"uz": "Yuqoridagi qavatlar", "ru": "Этажей выше", "en": "Floors Above"},
    "is_first_floor": {"uz": "Birinchi qavat", "ru": "Первый этаж", "en": "First Floor"},
    "is_top_floor": {"uz": "Oxirgi qavat", "ru": "Последний этаж", "en": "Top Floor"},
    "is_high_rise": {"uz": "Ko'p qavatli bino (12+)", "ru": "Высотный дом (12+)", "en": "High-Rise (12+)"},
    "latitude": {"uz": "Kenglik (Lat)", "ru": "Широта (Lat)", "en": "Latitude"},
    "longitude": {"uz": "Uzunlik (Lon)", "ru": "Долгота (Lon)", "en": "Longitude"},
    "dist_to_center_km": {"uz": "Markazgacha masofa (km)", "ru": "До центра города (км)", "en": "Distance to Center (km)"},
    "bearing_sin": {"uz": "Shimol-Janub yo'nalishi", "ru": "Направление С-Ю", "en": "N-S Bearing"},
    "bearing_cos": {"uz": "Sharq-G'arb yo'nalishi", "ru": "Направление В-З", "en": "E-W Bearing"},
    "area_vs_district_median": {"uz": "Tuman medianasiga nisbatan maydon", "ru": "Площадь отн. медианы района", "en": "Area vs District Median"},
    "district": {"uz": "Tuman", "ru": "Район", "en": "District"},
    "building_type": {"uz": "Bino turi", "ru": "Тип здания", "en": "Building Type"},
    "property_type": {"uz": "Mulk turi", "ru": "Тип объекта", "en": "Property Type"},
    "condition": {"uz": "Ta'mir holati", "ru": "Состояние ремонта", "en": "Condition"},
    "district_x_btype": {"uz": "Tuman × Bino turi", "ru": "Район × Тип дома", "en": "District × Building"},
    "btype_x_condition": {"uz": "Bino turi × Ta'mir", "ru": "Тип дома × Ремонт", "en": "Building × Condition"},
}

UI_TEXT: dict[str, dict[str, str]] = {
    "uz": {
        "brand": "Tashkent PropTech AI",
        "nav_label": "Sahifalar",
        "lang_label": "Til / Язык / Language",
        "nav_home": "Bosh sahifa",
        "nav_predictor": "Narx kalkulyatori",
        "nav_explorer": "Bozor xaritasi va tahlil",
        "nav_insights": "Model ko'rsatkichlari",
        "nav_about": "Loyiha haqida",
        "api_online": "API faol",
        "api_offline": "API uzilgan • :8000 portni yoqing",
        "hero_badge": "TOSHKENT KO'CHMAS MULK INTELLEKTUAL BAHOLASH TIZIMI",
        "hero_title": "Tashkent Real Estate Price Predictor",
        "hero_sub": "Toshkent shahrining barcha 12 tumani bo'yicha real e'lonlar asosida o'qitilgan Machine Learning narx prognozi, 80%/90% konformal ishonchlilik oraliqlari va TreeSHAP omillar tahlili.",
        "kpi_listings": "Tozalangan e'lonlar",
        "kpi_clusters": "unikal ko'chmas mulk klasteri",
        "kpi_districts": "Tumanlar qamrovi",
        "kpi_districts_sub": "Toshkentning barcha 12 tumani",
        "kpi_median": "Bozor median narxi",
        "kpi_median_sub": "Median m² narxi",
        "kpi_api": "Model va API holati",
        "how_title": "Baholash tizimi qanday ishlaydi?",
        "how_1_t": "1. Qonuniy va tozalangan bozor ma'lumotlari",
        "how_1_b": "Ruxsat etilgan ochiq manbalardan yig'ilgan, takroriy nusxalardan tozalangan va O'zbekiston Markaziy Banki rasmiy kursi bo'yicha normallashtirilgan real Toshkent e'lonlari.",
        "how_2_t": "2. Fazoviy va konstruktiv CatBoost modeli",
        "how_2_b": "27 ta muhandislik xususiyati: umumiy maydon, Amir Temur xiyobonigacha masofa va yo'nalish, qavat nisbati, yangi/ikkilamchi bozor hamda ta'mir darajasi.",
        "how_3_t": "3. Konformal oraliq va TreeSHAP izohi",
        "how_3_b": "Faqat bitta raqam emas — empirik kalibrlangan 80% va 90% narx diapazoni hamda har bir uy narxini oshirgan yoki tushirgan omillar ulushi.",
        "dist_table_title": "Toshkent tumanlari bo'yicha bozor ko'rsatkichlari",
        "model_spec_expander": "Faol ishlab chiqarish modeli pasporti (JSON)",
        "pred_title": "Turar-joy narxini hisoblash studiyasi",
        "pred_caption": "Uy parametrlarini kiriting yoki tayyor shablonlardan birini tanlab, real vaqtda USD va UZS bahosini oling.",
        "preset_label": "Tezkor namunalar:",
        "preset_1": "🏢 Chilonzor • 3-xona • 75 m²",
        "preset_2": "💎 Mirobod Lyuks • 4-xona • 125 m²",
        "preset_3": "🌿 Sergeli Ekonom • 2-xona • 56 m²",
        "form_header": "Obyekt xususiyatlari",
        "lbl_district": "Tuman",
        "lbl_prop_type": "Mulk turi",
        "property_type_scope": "Hozircha faqat kvartira uchun baho hisoblanadi.",
        "property_type_abstention": "Uy yoki taunhaus uchun ishonchli baho mavjud emas: yer maydoni va ushbu mulk turiga mos tekshiruv yetishmaydi.",
        "lbl_bldg_type": "Bino bozori",
        "lbl_condition": "Ta'mir holati",
        "lbl_area": "Umumiy maydon (m²)",
        "lbl_rooms": "Xonalar soni",
        "lbl_floor": "Qavat",
        "lbl_total_floors": "Bino qavatliligi",
        "lbl_use_coords": "Aniq GPS koordinatalarni kiritish (ixtiyoriy)",
        "lbl_lat": "Kenglik (Latitude °N)",
        "lbl_lon": "Uzunlik (Longitude °E)",
        "btn_predict": "Bozor qiymatini hisoblash",
        "out_header": "Baholash natijasi",
        "out_placeholder": "Chap tomonda uy parametrlarini tanlab, «Bozor qiymatini hisoblash» tugmasini bosing.",
        "spinner_text": "FastAPI ML xizmatidan hisoblanmoqda...",
        "metric_usd": "Estimated Price (USD) • Taxminiy narx ($)",
        "metric_uzs": "Estimated Price (UZS) • Taxminiy narx (so'm)",
        "metric_bench": "Tuman medianasiga nisbatan m²",
        "range_title": "Kalibrlangan 80% va 90% narx diapazoni ($ USD)",
        "shap_title": "Ushbu narxga eng ko'p ta'sir qilgan omillar (TreeSHAP)",
        "map_pin_title": "Obyektning Toshkent xaritasidagi joylashuvi",
        "disclaimer_note": "Eslatma: Ushbu natija ochiq e'lonlardagi taklif narxlariga asoslangan statistik ML bahosi bo'lib, rasmiy bank yoki kadastr baholash hujjati hisoblanmaydi.",
        "exp_title": "Toshkent ko'chmas mulk bozori tahlili va interaktiv xarita",
        "exp_caption": "Barcha grafiklar haqiqiy tozalangan e'lonlar statistikasi asosida qurilgan (shaxsiy ma'lumotlarsiz agregat ko'rsatkichlar).",
        "exp_map_title": "Tumanlar bo'yicha m² median narxi va e'lonlar soni xaritasi",
        "map_mode_label": "Xarita ko'rinishi",
        "map_mode_districts": "Tumanlar statistikasi (12 tuman)",
        "map_mode_points": "Barcha e'lonlar xaritada (ko'chalar bo'yicha)",
        "map_style_label": "Xarita uslubi",
        "ins_title": "Model aniqligi, TreeSHAP va noaniqlik tahlili",
        "ins_comp_title": "Yopiq test to'plamida bazaviy va asosiy modellar taqqoslanishi",
        "ins_lim_title": "Model cheklovlari va muhim eslatmalar",
        "ins_lim_body": "- **Taklif narxlari**: E'lon saytlaridagi narxlar sotuvchilarning boshlang'ich taklif narxi hisoblanadi (real savdoda odatda 3–8% chegirma bo'ladi).\n- **Hovli-uylar yer maydoni (`sotix`)**: Kvartiralardan farqli ravishda hovli-uylarda yer uchastkasi maydoni alohida kiritilmagani sababli qimmat hovlilarda xatolik diapazoni kengroq bo'ladi.\n- **Chekka tumanlar**: Kamroq e'lon tushgan tumanlarda model avtomatik ravishda ehtiyotkor ishonchlilik darajasini ko'rsatadi.",
        "about_title": "Loyiha haqida",
        "about_body": """
### Loyiha maqsadi
Toshkent shahrida uy-joy sotib oluvchilar, sotuvchilar va tahlilchilar uchun tuman, maydon, qavat, bino turi va ta'mir holatiga qarab **shaffof, ilmiy asoslangan Machine Learning narx baholash tizimini** taqdim etish.

### Ma'lumotlar manbai va huquqiy tozalik
- Ma'lumot yig'ishdan oldin **11 ta platformaning** `robots.txt` va foydalanish shartlari tekshirildi (`docs/DATA_SOURCE_RESEARCH.md`). Avtomatlashtirilgan yig'ishni taqiqlovchi saytlar (`OLX.uz`, `Uybor.uz`, `Joymee.uz`, `Ayvon.uz`, `Urbo.uz`) qat'iyan ishlatilmadi.
- Faqat ochiq indeksatsiya va havola bilan foydalanishga ruxsat bergan **[Realt24.uz](https://realt24.uz/)** va **[Tashkent Etagi](https://tashkent.etagi.com/)** kataloglaridan hamda **[O'zbekiston Markaziy Banki](https://cbu.uz/)** rasmiy valyuta API manbasidan foydalanildi.
- Sotuvchilarning telefon raqamlari va shaxsiy identifikatorlari diskka yozilishidan oldin xotiraning o'zida o'chirib tashlangan.

### Texnologik stek
- **ML va Ma'lumotlar**: Python 3.12, Pandas, PyArrow, Scikit-learn, CatBoost, XGBoost, Optuna, SHAP
- **Backend API**: FastAPI, Pydantic v2, Uvicorn
- **Frontend UI**: Streamlit, Plotly, OpenStreetMap, HTTPX
- **Sifat nazorati**: Pytest, Ruff, MyPy, Docker
""",
    },
    "ru": {
        "brand": "Tashkent PropTech AI",
        "nav_label": "Навигация",
        "lang_label": "Til / Язык / Language",
        "nav_home": "Главная",
        "nav_predictor": "Оценка стоимости",
        "nav_explorer": "Карта и рынок",
        "nav_insights": "Аналитика модели",
        "nav_about": "О проекте",
        "api_online": "API активен",
        "api_offline": "API недоступен • Запустите :8000",
        "hero_badge": "ИНТЕЛЛЕКТУАЛЬНАЯ ОЦЕНКА НЕДВИЖИМОСТИ ТАШКЕНТА",
        "hero_title": "Tashkent Real Estate Price Predictor",
        "hero_sub": "ML-оценка рыночной стоимости жилья во всех 12 районах Ташкента с калиброванными 80%/90% конформными интервалами и локальной интерпретацией TreeSHAP.",
        "kpi_listings": "Очищенных объявлений",
        "kpi_clusters": "уникальных объектов недвижимости",
        "kpi_districts": "Охват города",
        "kpi_districts_sub": "Все 12 районов Ташкента",
        "kpi_median": "Медианная цена рынка",
        "kpi_median_sub": "Медиана за м²",
        "kpi_api": "Статус API и модели",
        "how_title": "Как работает система оценки?",
        "how_1_t": "1. Проверенные рыночные данные",
        "how_1_b": "Обучено на реальных очищенных объявлениях Ташкента из разрешённых открытых каталогов с пересчётом валют по официальному курсу ЦБ РУз.",
        "how_2_t": "2. Пространственный градиентный бустинг",
        "how_2_b": "27 признаков: геометрия квартиры, расстояние и азимут от сквера Амира Темура, тип дома (новостройка/вторичка), этажность и состояние ремонта.",
        "how_3_t": "3. Конформные интервалы и TreeSHAP",
        "how_3_b": "Помимо точечного прогноза выдаёт 80% и 90% ценовые диапазоны, оценку надёжности по плотности данных и вклад каждого фактора.",
        "dist_table_title": "Рыночные показатели по районам Ташкента",
        "model_spec_expander": "Паспорт активной production-модели (JSON)",
        "pred_title": "Студия оценки жилой недвижимости",
        "pred_caption": "Укажите параметры объекта или выберите готовый сценарий для мгновенного расчёта цены в USD и UZS через FastAPI.",
        "preset_label": "Быстрые сценарии:",
        "preset_1": "🏢 Чиланзар • 3-комн • 75 м²",
        "preset_2": "💎 Мирабад Люкс • 4-комн • 125 м²",
        "preset_3": "🌿 Сергели Эконом • 2-комн • 56 м²",
        "form_header": "Параметры недвижимости",
        "lbl_district": "Район Ташкента",
        "lbl_prop_type": "Тип недвижимости",
        "property_type_scope": "Сейчас оценка доступна только для квартир.",
        "property_type_abstention": "Надёжная оценка дома или таунхауса недоступна: отсутствуют площадь участка и отдельная проверка для этого типа недвижимости.",
        "lbl_bldg_type": "Рынок жилья",
        "lbl_condition": "Состояние ремонта",
        "lbl_area": "Общая площадь (м²)",
        "lbl_rooms": "Количество комнат",
        "lbl_floor": "Этаж",
        "lbl_total_floors": "Этажность здания",
        "lbl_use_coords": "Указать точные GPS-координаты (опционально)",
        "lbl_lat": "Широта (Latitude °N)",
        "lbl_lon": "Долгота (Longitude °E)",
        "btn_predict": "Рассчитать рыночную стоимость",
        "out_header": "Результат оценки",
        "out_placeholder": "Заполните параметры слева и нажмите «Рассчитать рыночную стоимость».",
        "spinner_text": "Запрос к ML-сервису FastAPI...",
        "metric_usd": "Estimated Price (USD) • Оценка ($)",
        "metric_uzs": "Estimated Price (UZS) • Оценка (сум)",
        "metric_bench": "К медиане района за м²",
        "range_title": "Калиброванные 80% и 90% интервалы прогноза ($ USD)",
        "shap_title": "Ключевые факторы стоимости объекта (Local TreeSHAP)",
        "map_pin_title": "Расположение объекта на карте Ташкента",
        "disclaimer_note": "Примечание: Результат является статистической оценкой по ценам предложения и не заменяет официальную банковскую или нотариальную оценку.",
        "exp_title": "Аналитика рынка недвижимости Ташкента и карта районов",
        "exp_caption": "Интерактивные графики построены строго по агрегированной статистике очищенного датасета Ташкента.",
        "exp_map_title": "Интерактивная карта медианной цены за м² и объёма предложения по районам",
        "map_mode_label": "Режим отображения карты",
        "map_mode_districts": "По районам Ташкента (12 районов)",
        "map_mode_points": "Все объявления на карте улиц",
        "map_style_label": "Стиль карты",
        "ins_title": "Качество модели, объяснимость TreeSHAP и калибровка неопределённости",
        "ins_comp_title": "Сравнение с базовыми моделями на закрытой тестовой выборке",
        "ins_lim_title": "Ограничения модели",
        "ins_lim_body": "- **Цены предложения vs сделок**: Модель обучена на публичных ценах объявлений (торг при сделке обычно составляет 3–8%).\n- **Частные дома и площадь участка (`сотки`)**: В единой схеме не учитывается площадь земельного участка, поэтому для дорогих домов интервал неопределённости шире.\n- **Периферийные районы**: Для районов с меньшим числом объявлений автоматически выводится предупреждение о плотности выборки.",
        "about_title": "О проекте",
        "about_body": """
### Цель проекта
Предоставить покупателям, продавцам и аналитикам прозрачный инструмент оценки жилой недвижимости в Ташкенте с честными интервалами неопределённости и объяснением вклада характеристик объекта.

### Юридическая чистота данных и атрибуция
- Перед сбором данных проведён аудит `robots.txt` и пользовательских соглашений **11 площадок** (`docs/DATA_SOURCE_RESEARCH.md`). Сайты, запрещающие автоматизированный сбор (`OLX.uz`, `Uybor.uz`, `Joymee.uz`, `Ayvon.uz`, `Urbo.uz`), полностью исключены.
- Использованы только разрешённые открытые каталоги **[Realt24.uz](https://realt24.uz/)** и **[Tashkent Etagi](https://tashkent.etagi.com/)** с сохранением атрибуции, а также официальный API курса валют **[Центрального банка РУз](https://cbu.uz/)**.
- Номера телефонов и идентификаторы продавцов удаляются в оперативной памяти до сохранения на диск.

### Стек технологий
- **Data & ML**: Python 3.12, Pandas, PyArrow, Scikit-learn, CatBoost, XGBoost, Optuna, SHAP
- **Backend API**: FastAPI, Pydantic v2, Uvicorn
- **Frontend UI**: Streamlit, Plotly, OpenStreetMap, HTTPX
- **QA & Ops**: Pytest, Ruff, MyPy, Docker
""",
    },
    "en": {
        "brand": "Tashkent PropTech AI",
        "nav_label": "Navigation",
        "lang_label": "Til / Язык / Language",
        "nav_home": "Home",
        "nav_predictor": "Price Predictor",
        "nav_explorer": "Market Explorer",
        "nav_insights": "Model Insights",
        "nav_about": "About",
        "api_online": "API Connected",
        "api_offline": "API Offline • Start FastAPI on :8000",
        "hero_badge": "TASHKENT RESIDENTIAL REAL ESTATE VALUATION ENGINE",
        "hero_title": "Tashkent Real Estate Price Predictor",
        "hero_sub": "Calibrated Machine Learning valuation, interactive spatial analytics, 80%/90% split-conformal intervals, and local TreeSHAP explainability across all 12 districts of Tashkent.",
        "kpi_listings": "Validated Listings",
        "kpi_clusters": "unique property clusters",
        "kpi_districts": "City Coverage",
        "kpi_districts_sub": "All 12 Tashkent districts",
        "kpi_median": "Market Median Price",
        "kpi_median_sub": "Median price / m²",
        "kpi_api": "Backend API Status",
        "how_title": "How the Valuation Engine Works",
        "how_1_t": "1. Verified Tashkent Market Data",
        "how_1_b": "Trained on legally collected, spatially deduplicated residential listings across Tashkent normalized with official Central Bank of Uzbekistan USD/UZS rates.",
        "how_2_t": "2. Spatial & Structural CatBoost",
        "how_2_b": "Combines 27 engineered features — floorplate geometry, radial distance & bearing from Amir Temur Square, building market type, and renovation condition.",
        "how_3_t": "3. Conformal Intervals & TreeSHAP",
        "how_3_b": "Delivers empirically calibrated 80% and 90% prediction intervals, k-NN density reliability scoring, and property-specific TreeSHAP drivers.",
        "dist_table_title": "Supported Tashkent Administrative Districts",
        "model_spec_expander": "Active Production Model Specification (JSON)",
        "pred_title": "Residential Property Price Predictor",
        "pred_caption": "Configure property specifications or pick a 1-click preset to compute live USD & UZS valuations from the FastAPI inference service.",
        "preset_label": "Quick Presets:",
        "preset_1": "🏢 Chilonzor • 3-Room • 75 m²",
        "preset_2": "💎 Mirabad Luxury • 4-Room • 125 m²",
        "preset_3": "🌿 Sergeli Economy • 2-Room • 56 m²",
        "form_header": "Property Specifications",
        "lbl_district": "District (Tuman)",
        "lbl_prop_type": "Property Type",
        "property_type_scope": "Estimates are currently available for apartments only.",
        "property_type_abstention": "No reliable house or townhouse estimate: land-lot area and type-specific validation are unavailable.",
        "lbl_bldg_type": "Building Market",
        "lbl_condition": "Renovation Condition",
        "lbl_area": "Total Area (m²)",
        "lbl_rooms": "Number of Rooms",
        "lbl_floor": "Floor Number",
        "lbl_total_floors": "Total Building Floors",
        "lbl_use_coords": "Provide exact GPS coordinates (optional)",
        "lbl_lat": "Latitude (°N)",
        "lbl_lon": "Longitude (°E)",
        "btn_predict": "Estimate Market Value",
        "out_header": "Valuation Output",
        "out_placeholder": "Configure property parameters on the left and click «Estimate Market Value» to compute live USD & UZS estimates.",
        "spinner_text": "Querying FastAPI inference service...",
        "metric_usd": "Estimated Price (USD)",
        "metric_uzs": "Estimated Price (UZS)",
        "metric_bench": "vs District Median $/m²",
        "range_title": "Calibrated 80% & 90% Conformal Prediction Intervals ($ USD)",
        "shap_title": "Key Factors Influencing This Estimate (Local TreeSHAP)",
        "map_pin_title": "Property Location on Tashkent Map",
        "disclaimer_note": "Note: This output is a statistical asking-price estimate from public listings, not a certified bank or legal appraisal.",
        "exp_title": "Tashkent Residential Market Explorer & Interactive Map",
        "exp_caption": "Aggregated, privacy-preserving market statistics derived exclusively from validated Tashkent residential listings.",
        "exp_map_title": "Interactive Tashkent District Map — Median $/m² & Listing Volume",
        "map_mode_label": "Map Layer Mode",
        "map_mode_districts": "District Summary Bubbles (12 Districts)",
        "map_mode_points": "Street-Level Property Points",
        "map_style_label": "Basemap Theme",
        "ins_title": "Model Performance, Explainability & Uncertainty Insights",
        "ins_comp_title": "Locked Test Set Comparison Against Baselines",
        "ins_lim_title": "Documented Model Limitations",
        "ins_lim_body": "- **Asking vs Closing Prices**: Trained on public residential asking prices; negotiated closing prices typically differ by 3–8%.\n- **Detached Houses & Land Acreage (`sotix`)**: Detached houses omit land-lot acreage in unified schemas, leading to wider intervals on upper-tier houses.\n- **Peripheral District Density**: Lower-volume peripheral districts trigger conservative reliability notices.",
        "about_title": "About This Project",
        "about_body": """
### Mission & Business Motivation
Residential buyers, sellers, and analysts in Tashkent face fragmented listing portals and mixed USD/UZS conventions. **Tashkent Real Estate Price Predictor** delivers reproducible ML valuations paired with calibrated conformal intervals and local TreeSHAP explanations.

### Legal Data Governance & Attribution
- **Source Audit**: Audited `robots.txt` and verbatim Terms of Service across **11 platforms** (`docs/DATA_SOURCE_RESEARCH.md`). Sites prohibiting automated scraping/bots (`OLX.uz`, `Uybor.uz`, `Joymee.uz`, `Ayvon.uz`, `Urbo.uz`) were strictly excluded.
- **Approved Sources**: Politely collected with rate limiting and hyperlink attribution from **[Realt24.uz](https://realt24.uz/)** and **[Tashkent Etagi](https://tashkent.etagi.com/)**, normalized via official **[Central Bank of Uzbekistan](https://cbu.uz/)** USD/UZS rates.
- **Zero PII Storage**: Seller phone numbers and identifiers are scrubbed in memory prior to disk persistence.

### Technology Stack
- **Data & ML**: Python 3.12, Pandas, PyArrow, Scikit-learn, CatBoost, XGBoost, Optuna, SHAP
- **Backend**: FastAPI, Pydantic v2, Uvicorn
- **Frontend**: Streamlit, Plotly, OpenStreetMap, HTTPX
- **Quality Assurance**: Pytest, Ruff, MyPy, Docker
""",
    },
}


def tr(lang: str, key: str) -> str:
    lang_dict = UI_TEXT.get(lang, UI_TEXT["en"])
    return lang_dict.get(key, UI_TEXT["en"].get(key, key))


def label_for(mapping: dict[str, dict[str, str]], canonical: str, lang: str) -> str:
    entry = mapping.get(canonical)
    if not entry:
        return canonical
    return entry.get(lang, entry.get("en", canonical))


def format_factor_label(feat: str, val: Any, lang: str) -> str:
    fname = label_for(FEATURE_LABELS, feat, lang)
    sval = str(val)
    if feat == "district" and sval in DISTRICT_LABELS:
        sval = label_for(DISTRICT_LABELS, sval, lang)
    elif feat == "building_type" and sval in BUILDING_TYPE_LABELS:
        sval = label_for(BUILDING_TYPE_LABELS, sval, lang)
    elif feat == "property_type" and sval in PROPERTY_TYPE_LABELS:
        sval = label_for(PROPERTY_TYPE_LABELS, sval, lang)
    elif feat == "condition" and sval in CONDITION_LABELS:
        sval = label_for(CONDITION_LABELS, sval, lang)
    return f"{fname}: {sval}"
