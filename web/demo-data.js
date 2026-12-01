/* Локальные демонстрационные данные: повторяют структуру ответов REST API.
   Нужны только для проверки вёрстки и работы интерфейса без запущенного сервера. */
(function () {
  "use strict";

  const categories = [
    { category_id: 1, name: "Электроника", description: "Смартфоны, ноутбуки, ПК, аудиотехника" },
    { category_id: 2, name: "Недвижимость", description: "Квартиры, дома, земельные участки" },
    { category_id: 3, name: "Авто", description: "Легковые автомобили, запчасти, шины" },
    { category_id: 4, name: "Одежда", description: "Мужская, женская и детская одежда" },
    { category_id: 5, name: "Мебель", description: "Диваны, столы, шкафы и декор" }
  ];

  const sellers = [
    { seller_id: 1, full_name: "Смирнов Алексей Викторович", phone: "+7 (999) 123-45-67", email: "smirnov@mail.ru", is_active: true },
    { seller_id: 2, full_name: "ООО «ДомСтрой»", phone: "+7 (495) 777-88-99", email: "info@domstroy.ru", is_active: true },
    { seller_id: 3, full_name: "Козлова Елена Петровна", phone: "+7 (916) 555-44-33", email: "kozlova.ep@yandex.ru", is_active: true },
    { seller_id: 4, full_name: "Петрова Мария Владимировна", phone: "+7 (903) 222-11-00", email: "petrova.mv@mail.ru", is_active: true }
  ];

  const users = [
    { login: "admin", password: "admin123", user_id: 1, role: "admin", seller_id: null },
    { login: "moderator", password: "moder123", user_id: 2, role: "moderator", seller_id: null },
    { login: "user_smirnov", password: "user123", user_id: 3, role: "user", seller_id: 1 },
    { login: "user_kozlova", password: "user123", user_id: 5, role: "user", seller_id: 3 }
  ];

  const rows = [
    [101, "Смартфон Samsung Galaxy S23", "Состояние отличное, полный комплект (коробка, кабель, чек). Память 8/256 ГБ, цвет чёрный. Без сколов и царапин.", 45000, 1, 1, "published", 128, "premium", "2026-12-24T10:20:00+03:00", "2026-11-24T10:15:00+03:00", "2026-11-24T10:18:00+03:00"],
    [102, "Квартира 2-комн., 54 м²", "Светлая квартира на 7 этаже, свежий ремонт, мебель остаётся. Рядом школа, парк и остановка общественного транспорта.", 6500000, 2, 2, "published", 34, "top", "2026-12-10T09:45:00+03:00", "2026-11-24T09:40:00+03:00", "2026-11-24T09:45:00+03:00"],
    [103, "Куртка зимняя мужская (L)", "Тёплая куртка с капюшоном, размер L, носилась один сезон. Цвет тёмно-синий, все молнии рабочие.", 4200, 4, 3, "published", 12, "highlight", "2026-12-10T18:20:00+03:00", "2026-11-23T18:20:00+03:00", "2026-11-23T18:35:00+03:00"],
    [104, "Ноутбук ASUS VivoBook 15", "Процессор Ryzen 5, 16 ГБ ОЗУ, SSD 512 ГБ. Использовался для учёбы, аккумулятор держит около 6 часов.", 52000, 1, 1, "published", 87, "top", "2026-11-28T14:05:00+03:00", "2026-11-22T14:05:00+03:00", "2026-11-22T14:20:00+03:00"],
    [105, "Автомобиль Lada Vesta 2019", "Пробег 68 000 км, один владелец, полное сервисное обслуживание. Зимняя резина в комплекте.", 780000, 3, 4, "published", 210, "premium", "2026-11-25T11:30:00+03:00", "2026-11-21T11:30:00+03:00", "2026-11-21T12:00:00+03:00"],
    [106, "Диван-кровать «Комфорт»", "Раскладной диван, механизм «еврокнижка», ящик для белья. Ткань износостойкая, цвет серый.", 23500, 5, 4, "published", 56, "highlight", "2026-12-08T16:45:00+03:00", "2026-11-20T16:45:00+03:00", "2026-11-20T17:10:00+03:00"],
    [107, "Кроссовки Nike Air", "Размер 42, новые, в упаковке. Продажа в связи с неподходящим размером.", 6900, 4, 3, "rejected", 8, null, null, "2026-11-19T12:10:00+03:00", null],
    [108, "Шины зимние Nokian R15", "Шипованные, 4 штуки, остаток протектора 8 мм. Хранились в гараже, без порезов и грыж.", 11000, 3, 1, "published", 41, null, null, "2026-11-18T09:00:00+03:00", "2026-11-18T09:25:00+03:00"],
    [109, "Стол письменный офисный", "Цвет дуб сонома, размеры 120×60 см, есть небольшой скол на левой ножке.", 3500, 5, 4, "pending", 5, null, null, "2026-11-17T15:25:00+03:00", null],
    [110, "Монитор LG 27\" IPS", "Разрешение Full HD, частота 75 Гц, без битых пикселей. Кабель HDMI и подставка в комплекте.", 14500, 1, 1, "published", 63, null, null, "2026-11-16T10:40:00+03:00", "2026-11-16T11:05:00+03:00"]
  ];

  const promotionNames = { highlight: "Выделение цветом", top: "Поднятие в топ", premium: "Премиум-размещение" };

  function expand(row) {
    const category = categories.find((item) => item.category_id === row[4]);
    const seller = sellers.find((item) => item.seller_id === row[5]);
    const active = Boolean(row[8] && row[9] && new Date(row[9]).getTime() > Date.now());
    const level = active ? ({ premium: 3, top: 2, highlight: 1 }[row[8]] || 0) : 0;
    return {
      listing_id: row[0], title: row[1], description: row[2], price: row[3],
      category_id: row[4], category_name: category ? category.name : "—",
      seller_id: row[5], seller_name: seller ? seller.full_name : "—",
      seller_phone: seller ? seller.phone : null,
      seller_email: seller ? seller.email : null,
      status: row[6], views_count: row[7],
      promotion_type: row[8], promotion_name: row[8] ? promotionNames[row[8]] : null,
      promotion_level: level,
      promoted_until: row[9], created_at: row[10], published_at: row[11], updated_at: null,
      is_promoted: level > 0
    };
  }

  class DemoStore {
    constructor() {
      this.items = rows.map(expand);
      this.logs = [
        { log_id: 1, listing_id: 101, moderator_login: "moderator", old_status: "pending", new_status: "published", comment: "Проверено, соответствует правилам размещения", changed_at: "2026-11-24T10:18:00+03:00" },
        { log_id: 2, listing_id: 103, moderator_login: "moderator", old_status: "published", new_status: "hidden", comment: "Жалоба пользователя: цена не соответствует описанию", changed_at: "2026-11-23T19:05:00+03:00" },
        { log_id: 3, listing_id: 107, moderator_login: "moderator", old_status: "pending", new_status: "rejected", comment: "Запрещённый к продаже товар без подтверждения подлинности", changed_at: "2026-11-19T13:00:00+03:00" },
        { log_id: 4, listing_id: 110, moderator_login: "admin", old_status: "pending", new_status: "published", comment: "Публикация подтверждена администратором", changed_at: "2026-11-16T11:05:00+03:00" }
      ];
      this.payments = [
        { payment_id: 1, listing_id: 101, receipt_number: "КВ-20261124-0001", amount: 499, paid_at: "2026-11-24T10:20:00+03:00", purpose: "Продвижение «Премиум-размещение», 30 дн.", payment_status: "paid" },
        { payment_id: 2, listing_id: 102, receipt_number: "КВ-20261124-0002", amount: 299, paid_at: "2026-11-24T09:45:00+03:00", purpose: "Продвижение «Поднятие в топ», 7 дн.", payment_status: "paid" }
      ];
      this.nextId = 111;
      this.nextLogId = 5;
      this.nextPaymentId = 3;
    }

    publicUser(user) {
      return { user_id: user.user_id, login: user.login, role: user.role, seller_id: user.seller_id };
    }

    login(login, password) {
      const found = users.find((item) => item.login === login && item.password === password);
      if (!found) throw new Error("Неверный логин или пароль");
      return { token: "demo-" + found.login, user: this.publicUser(found) };
    }

    me(token) {
      const found = users.find((item) => "demo-" + item.login === token);
      if (!found) throw new Error("Токен недействителен");
      return this.publicUser(found);
    }

    categories() { return categories.map((item) => ({ ...item })); }
    sellers() { return sellers.map((item) => ({ ...item })); }

    listings(params) {
      const result = this.items.filter((item) => {
        if (params.category_id && item.category_id !== Number(params.category_id)) return false;
        if (params.price_from && item.price < Number(params.price_from)) return false;
        if (params.price_to && item.price > Number(params.price_to)) return false;
        if (params.status && item.status !== params.status) return false;
        if (params.seller_id && item.seller_id !== Number(params.seller_id)) return false;
        if (params.query) {
          const text = String(params.query).toLocaleLowerCase("ru");
          if (!item.title.toLocaleLowerCase("ru").includes(text) && !item.description.toLocaleLowerCase("ru").includes(text)) return false;
        }
        return true;
      });
      // Позицию меняют только премиум и топ; выделение цветом
      // остаётся на обычном месте и влияет лишь на оформление.
      const rank = (item) => item.is_promoted
        ? ({ premium: 2, top: 1, highlight: 0 }[item.promotion_type] || 0)
        : 0;
      result.sort((a, b) => rank(b) - rank(a) || b.listing_id - a.listing_id);
      return result.slice(params.offset || 0, (params.offset || 0) + (params.limit || 50)).map((item) => ({ ...item }));
    }

    getListing(id) {
      const found = this.items.find((item) => item.listing_id === Number(id));
      if (!found) throw new Error("Объявление не найдено");
      return { ...found };
    }

    createListing(data, user) {
      if (!user || user.role !== "user" || !user.seller_id) {
        throw new Error("Публиковать объявления может только зарегистрированный пользователь");
      }
      const category = categories.find((item) => item.category_id === Number(data.category_id));
      const seller = sellers.find((item) => item.seller_id === Number(user.seller_id));
      const item = {
        listing_id: this.nextId++, title: data.title, description: data.description,
        price: Number(data.price), category_id: Number(data.category_id),
        category_name: category ? category.name : "—", seller_id: Number(user.seller_id),
        seller_name: seller ? seller.full_name : "—",
        seller_phone: seller ? seller.phone : null, seller_email: seller ? seller.email : null,
        status: "pending", views_count: 0, promotion_type: null, promotion_name: null,
        promotion_level: 0, promoted_until: null, is_promoted: false,
        created_at: new Date().toISOString(), published_at: null, updated_at: null
      };
      this.items.unshift(item);
      return { ...item };
    }

    updateListing(id, data, user) {
      const item = this.items.find((row) => row.listing_id === Number(id));
      if (!item) throw new Error("Объявление не найдено");
      if (!user || user.role !== "user" || item.seller_id !== user.seller_id) {
        throw new Error("Можно изменять только свои объявления");
      }
      const allowed = {
        title: data.title, description: data.description,
        price: Number(data.price || item.price), category_id: Number(data.category_id || item.category_id)
      };
      Object.assign(item, allowed, { updated_at: new Date().toISOString() });
      if (item.status === "published") item.status = "pending";
      const category = categories.find((row) => row.category_id === item.category_id);
      const seller = sellers.find((row) => row.seller_id === item.seller_id);
      item.category_name = category ? category.name : "—";
      item.seller_name = seller ? seller.full_name : "—";
      item.seller_phone = seller ? seller.phone : null;
      item.seller_email = seller ? seller.email : null;
      return { ...item };
    }

    deleteListing(id) {
      const index = this.items.findIndex((row) => row.listing_id === Number(id));
      if (index < 0) throw new Error("Объявление не найдено");
      this.items.splice(index, 1);
    }

    moderate(id, status, comment, user) {
      const item = this.getListing(id);
      this.logs.unshift({
        log_id: this.nextLogId++, listing_id: item.listing_id,
        moderator_login: user.login, old_status: item.status, new_status: status,
        comment: comment || null, changed_at: new Date().toISOString()
      });
      return this.updateListing(id, { status }, user);
    }

    moderationLog(listingId) {
      return this.logs
        .filter((log) => !listingId || log.listing_id === Number(listingId))
        .sort((a, b) => new Date(b.changed_at) - new Date(a.changed_at))
        .map((log) => ({ ...log }));
    }

    view(id) {
      const item = this.items.find((row) => row.listing_id === Number(id));
      if (!item) throw new Error("Объявление не найдено");
      item.views_count += 1;
      return { views: item.views_count };
    }

    buyPromotion(id, type, user) {
      const item = this.getListing(id);
      if (!user || user.role !== "user" || item.seller_id !== user.seller_id) {
        throw new Error("Можно продвигать только свои объявления");
      }
      const prices = { highlight: 149, top: 299, premium: 499 };
      const duration = type === "premium" ? 30 : 7;
      const until = new Date(Date.now() + duration * 86400000).toISOString();
      Object.assign(item, {
        promotion_type: type, promotion_name: promotionNames[type],
        promotion_level: { premium: 3, top: 2, highlight: 1 }[type] || 0,
        promoted_until: until, is_promoted: true, updated_at: new Date().toISOString()
      });
      const payment = {
        payment_id: this.nextPaymentId++, listing_id: item.listing_id,
        receipt_number: "КВ-ДЕМО-" + String(this.nextPaymentId - 1).padStart(4, "0"),
        amount: prices[type] || 0, paid_at: new Date().toISOString(),
        purpose: "Продвижение «" + promotionNames[type] + "», " + duration + " дн.",
        payment_status: "paid", user_login: user.login
      };
      this.payments.unshift(payment);
      return payment;
    }

    payments(listingId) {
      return this.payments
        .filter((payment) => !listingId || payment.listing_id === Number(listingId))
        .map((payment) => ({ ...payment }));
    }
  }

  window.ADS_DEMO = new DemoStore();
})();
