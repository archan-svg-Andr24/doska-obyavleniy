/* Клиентское приложение сайта «Доска объявлений». */
(function () {
  "use strict";

  const cfg = window.ADS_CONFIG || {};
  const demo = window.ADS_DEMO;
  const { ApiClient, ApiError } = window.ADS_API;
  const api = new ApiClient(cfg.apiBase || "");

  const state = {
    user: null,
    demoMode: false,
    serverOnline: false,
    categories: [],
    sellers: [],
    filters: { query: "", category_id: "", price_from: "", price_to: "", status: "" },
    formId: null,
    viewed: new Set()
  };

  let renderSeq = 0;
  const main = document.getElementById("main");
  const nav = document.getElementById("main-nav");
  const actions = document.getElementById("topbar-actions");
  const modalRoot = document.getElementById("modal-root");
  const toasts = document.getElementById("toast-stack");

  const ROLE_LABELS = {
    admin: "Администратор",
    moderator: "Модератор",
    user: "Пользователь (покупатель и продавец)"
  };
  const STATUS_LABELS = { published: "Опубликовано", pending: "На модерации", hidden: "Скрыто", rejected: "Отклонено" };
  const STATUS_STYLE = {
    published: "background:#dcfce7;color:#166534",
    pending: "background:#fef9c3;color:#854d0e",
    hidden: "background:#e2e8f0;color:#475569",
    rejected: "background:#fee2e2;color:#991b1b"
  };
  const TARIFFS = [
    { key: "highlight", name: "Выделение цветом", note: "Подсветка карточки в списке · 7 дней", price: "149 ₽" },
    { key: "top", name: "Поднятие в топ", note: "Закрепление в результатах поиска · 7 дней", price: "299 ₽" },
    { key: "premium", name: "Премиум-размещение", note: "Метка «Премиум» и показ на главной · 30 дней", price: "499 ₽" }
  ];

  // --------------------------------------------------------------- утилиты
  function esc(value) {
    return String(value === undefined || value === null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function money(value) {
    const number = Number(value);
    if (!Number.isFinite(number)) return "—";
    return number.toLocaleString("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₽";
  }

  function dateText(value, withTime) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleString("ru-RU", withTime
      ? { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }
      : { day: "2-digit", month: "2-digit", year: "numeric" });
  }

  function pluralViews(count) {
    const n = Math.abs(Number(count) || 0);
    const mod10 = n % 10, mod100 = n % 100;
    if (mod10 === 1 && mod100 !== 11) return "просмотр";
    if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return "просмотра";
    return "просмотров";
  }

  function initials(name) {
    const parts = String(name || "?").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "?";
    return parts.length === 1 ? parts[0][0].toUpperCase() : (parts[0][0] + parts[1][0]).toUpperCase();
  }

  function statusBadge(status) {
    const label = STATUS_LABELS[status] || status || "—";
    const style = STATUS_STYLE[status] || "background:#f1f5f9;color:#475569";
    return '<span class="badge" style="' + style + '">' + esc(label) + "</span>";
  }

  function toast(message, type) {
    const node = document.createElement("div");
    node.className = "toast" + (type ? " " + type : "");
    node.textContent = message;
    toasts.appendChild(node);
    setTimeout(function () { node.remove(); }, 4200);
  }

  function isModerator() { return state.user && ["admin", "moderator"].includes(state.user.role); }
  function isRegisteredUser() {
    return Boolean(state.user && state.user.role === "user" &&
      state.user.seller_id !== null && state.user.seller_id !== undefined);
  }
  function canPublish() { return isRegisteredUser(); }
  function owns(item) {
    return isRegisteredUser() && item.seller_id === state.user.seller_id;
  }
  function promotionLevel(item) {
    if (!item || !item.is_promoted) return 0;
    if (item.promotion_level) return Number(item.promotion_level);
    return { premium: 3, top: 2, highlight: 1 }[item.promotion_type] || 0;
  }
  function promotionBadge(item) {
    const level = promotionLevel(item);
    if (!level) return "";
    const names = { 3: "★ Премиум-размещение", 2: "↑ Поднятие в топ", 1: "◆ Выделение цветом" };
    const classes = { 3: " badge-premium", 2: " badge-top", 1: " badge-highlight" };
    return '<span class="badge badge-promoted' + (classes[level] || "") + '">' +
      esc(names[level] || item.promotion_name || "Продвижение") + "</span>";
  }

  function setDemoMode(on) {
    state.demoMode = Boolean(on);
    const banner = document.getElementById("demo-banner");
    banner.hidden = !state.demoMode || sessionStorage.getItem("ads-demo-banner-hidden") === "1";
    const status = document.getElementById("server-status");
    status.className = "server-status " + (state.demoMode ? "offline" : "online");
    status.textContent = state.demoMode ? "Сервер: демо-данные" : "Сервер: онлайн";
  }

  async function call(remote, local) {
    if (!state.demoMode) {
      try {
        return await remote();
      } catch (error) {
        const canFallback = cfg.demoFallback !== false &&
          (error instanceof ApiError || /Нет связи/.test(error.message || ""));
        if (!canFallback) throw error;
        setDemoMode(true);
        toast("Сервер недоступен — показан демо-режим", "error");
      }
    }
    if (typeof local !== "function") throw new Error("Операция недоступна в демо-режиме");
    return local();
  }

  function route() {
    const hash = location.hash.replace(/^#\/?/, "");
    const parts = hash.split("/").filter(Boolean);
    return { name: parts[0] || "home", id: parts[1] ? Number(parts[1]) : null };
  }

  function navigate(path) {
    if (location.hash === path) render();
    else location.hash = path;
  }

  function mount(content) {
    main.innerHTML = '<div id="view-content">' + content + "</div>";
  }

  // ---------------------------------------------------------------- шапка
  function renderChrome() {
    const r = route();
    const links = [
      { href: "#/", label: "Объявления", key: "home" }
    ];
    if (canPublish()) links.push({ href: "#/new", label: "Разместить", key: "new" });
    if (state.user && state.user.seller_id) links.push({ href: "#/profile", label: "Личный кабинет", key: "profile" });
    if (isModerator()) links.push({ href: "#/moderation", label: "Модерация", key: "moderation" });

    nav.innerHTML = links.map(function (item) {
      const active = item.key === r.name || (item.key === "new" && r.name === "edit");
      return '<a class="nav-link' + (active ? " active" : "") + '" href="' + item.href + '">' + esc(item.label) + "</a>";
    }).join("");

    if (state.user) {
      actions.innerHTML =
        '<div class="user-chip"><span class="user-avatar">' + esc(initials(state.user.login)) + "</span>" +
        '<span class="user-meta"><span class="user-login">' + esc(state.user.login) + "</span>" +
        '<span class="user-role">Роль: ' + esc(ROLE_LABELS[state.user.role] || state.user.role) + "</span></span></div>" +
        '<button type="button" class="btn btn-ghost btn-sm" data-action="logout">Выйти</button>';
    } else {
      actions.innerHTML = '<button type="button" class="btn btn-primary btn-sm" data-action="open-login">Войти</button>';
    }
    document.getElementById("burger").setAttribute("aria-expanded", "false");
    nav.classList.remove("open");
  }

  async function render() {
    const seq = ++renderSeq;
    renderChrome();
    const r = route();
    try {
      if (r.name === "listing" && r.id) await viewListing(r.id, seq);
      else if (r.name === "new" || r.name === "edit") await viewForm(r.name === "edit" ? r.id : null, seq);
      else if (r.name === "profile") viewProfile(seq);
      else if (r.name === "moderation") await viewModeration(seq);
      else await viewHome(seq);
    } catch (error) {
      if (seq !== renderSeq) return;
      mount('<div class="empty"><strong>Не удалось загрузить страницу</strong>' + esc(error.message) +
        '</div><button type="button" class="btn btn-primary" data-action="reload">Повторить</button>');
    }
  }

  // ---------------------------------------------------------------- главная
  async function viewHome(seq) {
    mount(
      '<section class="hero"><h1>Найдите то, что нужно</h1>' +
      '<p>Объявления в двадцати категориях: поиск, фильтры по категориям и цене, счётчик просмотров и платное продвижение.</p>' +
      '<div class="search-row"><input id="hero-query" type="search" placeholder="Поиск по названию и описанию" ' +
      'value="' + esc(state.filters.query) + '" aria-label="Поиск объявлений">' +
      '<button type="button" class="btn btn-primary" data-action="hero-search">Найти</button></div></section>' +
      '<div id="chips" class="chips"></div>' +
      '<div class="card pad filter-bar" id="filter-bar"></div>' +
      '<div class="section-head"><h2 class="section-title">Объявления</h2>' +
      '<span class="section-subtitle" id="result-count"></span></div>' +
      '<div id="results"><div class="loading">Загрузка объявлений…</div></div>'
    );

    const chips = document.getElementById("chips");
    const allClass = state.filters.category_id === "" ? " active" : "";
    chips.innerHTML = '<button type="button" class="chip' + allClass + '" data-action="chip" data-id="">Все категории</button>' +
      state.categories.map(function (category) {
        const active = String(state.filters.category_id) === String(category.category_id) ? " active" : "";
        return '<button type="button" class="chip' + active + '" data-action="chip" data-id="' + category.category_id + '">' +
          esc(category.name) + "</button>";
      }).join("");

    const statusOptions = ["published", "pending", "hidden", "rejected"].map(function (status) {
      return '<option value="' + status + '"' + (state.filters.status === status ? " selected" : "") + ">" +
        esc(STATUS_LABELS[status]) + "</option>";
    }).join("");

    document.getElementById("filter-bar").innerHTML =
      '<div class="field"><label for="filter-category">Категория</label><select id="filter-category">' +
      '<option value="">Все категории</option>' +
      state.categories.map(function (category) {
        return '<option value="' + category.category_id + '"' +
          (String(state.filters.category_id) === String(category.category_id) ? " selected" : "") + ">" +
          esc(category.name) + "</option>";
      }).join("") + "</select></div>" +
      '<div class="field"><label for="price-from">Цена от, ₽</label><input id="price-from" type="number" min="0" step="0.01" ' +
      'placeholder="0.00" value="' + esc(state.filters.price_from) + '"></div>' +
      '<div class="field"><label for="price-to">Цена до, ₽</label><input id="price-to" type="number" min="0" step="0.01" ' +
      'placeholder="100000.00" value="' + esc(state.filters.price_to) + '"></div>' +
      (isModerator()
        ? '<div class="field"><label for="filter-status">Статус</label><select id="filter-status"><option value="">Все статусы</option>' +
          statusOptions + "</select></div>"
        : "") +
      '<div class="filter-actions"><button type="button" class="btn btn-primary" data-action="apply-filters">Применить</button>' +
      '<button type="button" class="btn btn-ghost" data-action="reset-filters">Сбросить</button></div>';

    const params = Object.assign({}, state.filters, { limit: 50 });
    let items = await call(
      function () { return api.get("/api/listings", params); },
      function () { return demo.listings(params); }
    );
    if (seq !== renderSeq) return;
    // Гость видит только опубликованные объявления — то же правило
    // действует на сервере, здесь оно повторено для демо-режима.
    if (!state.user) items = items.filter(function (item) { return item.status === "published"; });

    document.getElementById("result-count").textContent = "Найдено: " + items.length;
    const results = document.getElementById("results");
    results.innerHTML = items.length
      ? '<div class="grid">' + items.map(listingCard).join("") + "</div>"
      : '<div class="empty"><strong>Объявления не найдены</strong>Измените фильтры или сбросьте их.</div>';
  }

  function listingCard(item) {
    const level = promotionLevel(item);
    const promoClass = level === 3 ? " promo-premium" : level === 2 ? " promo-top" : level === 1 ? " promo-highlight" : "";
    return '<article class="listing-card' + (level ? " promoted" + promoClass : "") + '">' +
      '<div class="card-badges">' + statusBadge(item.status) + promotionBadge(item) + "</div>" +
      '<h3><a href="#/listing/' + item.listing_id + '">' + esc(item.title) + "</a></h3>" +
      '<div class="card-price">' + money(item.price) + "</div>" +
      '<div class="card-meta"><span>' + esc(item.category_name) + "</span><span>" + esc(item.seller_name) + "</span></div>" +
      '<div class="card-footer"><span class="views">👁 ' + item.views_count + " " + pluralViews(item.views_count) + "</span>" +
      "<span>" + esc(dateText(item.created_at, false)) + "</span></div></article>";
  }

  // ------------------------------------------------------------ объявление
  async function viewListing(id, seq) {
    mount('<div id="detail"><div class="loading">Загрузка объявления…</div></div>');
    const item = await call(
      function () { return api.get("/api/listings/" + id); },
      function () { return demo.getListing(id); }
    );
    if (seq !== renderSeq) return;

    if (!state.viewed.has(id)) {
      state.viewed.add(id);
      try {
        const result = await call(
          function () { return api.post("/api/listings/" + id + "/view"); },
          function () { return demo.view(id); }
        );
        if (seq === renderSeq) item.views_count = result.views;
      } catch (_) { /* счётчик просмотров не должен блокировать страницу */ }
    }

    const sellerInitials = initials(item.seller_name);
    const sellerCard = state.user
      ? '<section class="card pad seller-card"><div class="seller-head"><span class="seller-avatar">' + esc(sellerInitials) +
        '</span><div><div class="seller-name">' + esc(item.seller_name) + '</div>' +
        '<div class="seller-contacts">' + esc(item.seller_phone || "Телефон не указан") +
        " · " + esc(item.seller_email || "E-mail не указан") + "</div></div></div>" +
        '<a class="btn btn-success btn-block btn-sm" href="tel:' + esc((item.seller_phone || "").replace(/[^+\d]/g, "")) +
        '">Позвонить продавцу</a></section>'
      : '<section class="card pad seller-card"><div class="seller-head"><span class="seller-avatar">' + esc(sellerInitials) +
        '</span><div><div class="seller-name">' + esc(item.seller_name) + '</div>' +
        '<div class="seller-contacts">Контакты доступны после входа в аккаунт</div></div></div>' +
        '<button type="button" class="btn btn-primary btn-block btn-sm" data-action="open-login">Войти, чтобы связаться</button></section>';
    const tariffs = canPublish() && owns(item)
      ? '<section class="card pad"><h3 class="side-title">Платное продвижение</h3>' +
        TARIFFS.map(function (tariff) {
          return '<div class="tariff"><div class="tariff-top"><span>' + esc(tariff.name) + "</span><span>" + tariff.price + "</span></div>" +
            "<small>" + esc(tariff.note) + "</small>" +
            '<button type="button" class="btn btn-purple btn-sm" data-action="promote" data-id="' + item.listing_id +
            '" data-tariff="' + tariff.key + '">Купить продвижение</button></div>';
        }).join("") + "</section>"
      : "";

    const controls = canPublish() && owns(item)
      ? '<section class="card pad"><h3 class="side-title">Действия</h3><div class="row-actions">' +
        '<a class="btn btn-primary btn-sm" href="#/edit/' + item.listing_id + '">Изменить</a>' +
        (state.user && state.user.role === "admin"
          ? '<button type="button" class="btn btn-danger btn-sm" data-action="delete" data-id="' + item.listing_id + '">Удалить</button>'
          : "") +
        "</div></section>"
      : "";

    const moderation = isModerator()
      ? '<section class="card pad"><h3 class="side-title">Модерация</h3><div class="row-actions">' +
        '<button type="button" class="btn btn-success btn-sm" data-action="moderate" data-id="' + item.listing_id +
        '" data-status="published">Опубликовать</button>' +
        '<button type="button" class="btn btn-ghost btn-sm" data-action="moderate" data-id="' + item.listing_id +
        '" data-status="hidden">Скрыть</button>' +
        '<button type="button" class="btn btn-danger btn-sm" data-action="moderate" data-id="' + item.listing_id +
        '" data-status="rejected">Отклонить</button></div></section>'
      : "";

    const download = state.demoMode
      ? '<p class="modal-hint">Формирование DOCX доступно при подключении к серверу.</p>'
      : '<a class="btn btn-ghost btn-block" href="#" data-action="download" data-path="/api/reports/listing/' +
        item.listing_id + '/docx">Скачать карточку .docx</a>';

    document.getElementById("detail").innerHTML =
      '<p><a href="#/">Объявления</a> / ' + esc(item.title) + "</p>" +
      '<div class="detail-grid"><div><section class="card pad">' +
      '<h1 class="section-title">' + esc(item.title) + "</h1>" +
      '<div class="detail-badges">' + statusBadge(item.status) + promotionBadge(item) + "</div>" +
      '<div class="detail-price">' + money(item.price) + "</div>" +
      '<h2 class="side-title">Описание</h2><p class="detail-description">' + esc(item.description) + "</p>" +
      '<p class="detail-dates">Создано: ' + esc(dateText(item.created_at, true)) +
      " · Опубликовано: " + esc(dateText(item.published_at, true)) +
      " · Изменено: " + esc(dateText(item.updated_at, true)) + "</p></section></div>" +
      '<div class="side-stack">' +
      '<section class="card pad"><h3 class="side-title">Информация</h3><dl class="info-list">' +
      "<dt>Номер</dt><dd>№" + item.listing_id + "</dd>" +
      "<dt>Категория</dt><dd>" + esc(item.category_name) + "</dd>" +
      "<dt>Просмотры</dt><dd>" + item.views_count + " " + pluralViews(item.views_count) + "</dd>" +
      "<dt>Продвижение</dt><dd>" + esc(item.promotion_name || "Не покупалось") + "</dd>" +
      "<dt>Действует до</dt><dd>" + esc(dateText(item.promoted_until, false)) + "</dd></dl></section>" +
      sellerCard +
      tariffs + moderation + controls +
      '<section class="card pad"><h3 class="side-title">Отчёт</h3>' + download + "</section>" +
      "</div></div>";
  }

  // --------------------------------------------------------------- форма
  async function viewForm(id, seq) {
    if (!canPublish()) {
      mount('<div class="empty"><strong>Недостаточно прав</strong>' +
        'Публиковать и изменять объявления может зарегистрированный пользователь. ' +
        'Модератор и администратор работают в настольном АРМ.</div>');
      return;
    }
    let item = null;
    if (id) {
      item = await call(
        function () { return api.get("/api/listings/" + id); },
        function () { return demo.getListing(id); }
      );
      if (seq !== renderSeq) return;
      if (!owns(item)) {
        mount('<div class="empty"><strong>Нет доступа к объявлению</strong>Изменить его может только владелец.</div>');
        return;
      }
    }
    state.formId = id || null;
    const ownSeller = state.sellers.find(function (seller) {
      return seller.seller_id === state.user.seller_id;
    });
    const sellerField = '<div class="field"><label>Продавец</label>' +
      '<input value="' + esc(ownSeller ? ownSeller.full_name : "Профиль №" + state.user.seller_id) + '" readonly>' +
      '<div class="field-hint">Профиль продавца подставляется из учётной записи и не изменяется.</div></div>';
    const moderationNote = item && item.status === "published"
      ? '<div class="notice notice-warn">После сохранения опубликованное объявление будет отправлено на повторную модерацию.</div>'
      : "";

    mount('<div class="section-head"><div><h1 class="section-title">' + (item ? "Изменение объявления №" + item.listing_id : "Новое объявление") +
      "</h1><p class=\"section-subtitle\">Поля, помеченные звёздочкой, обязательны для заполнения.</p></div>" +
      '<a class="btn btn-ghost" href="#/">К списку</a></div>' +
      '<form id="listing-form" class="card pad"><div class="form-grid">' +
      '<div class="field full"><label for="f-title">Название *</label><input id="f-title" maxlength="200" required value="' +
      esc(item ? item.title : "") + '"><div class="field-error" id="err-title"></div></div>' +
      '<div class="field full"><label for="f-description">Описание *</label><textarea id="f-description" required>' +
      esc(item ? item.description : "") + "</textarea><div class=\"field-error\" id=\"err-description\"></div></div>" +
      '<div class="field"><label for="f-price">Цена, ₽ *</label><input id="f-price" type="number" min="0.01" step="0.01" required value="' +
      esc(item ? item.price : "") + '"><div class="field-error" id="err-price"></div></div>' +
      '<div class="field"><label for="f-category">Категория *</label><select id="f-category">' +
      state.categories.map(function (category) {
        return '<option value="' + category.category_id + '"' + (item && item.category_id === category.category_id ? " selected" : "") + ">" +
          esc(category.name) + "</option>";
      }).join("") + "</select></div>" +
      sellerField +
      '</div>' + moderationNote + '<div class="form-actions"><button type="submit" class="btn btn-success">Сохранить объявление</button>' +
      '<a class="btn btn-ghost" href="#/">Отмена</a></div></form>');
  }

  async function saveListing(form) {
    const title = document.getElementById("f-title").value.trim();
    const description = document.getElementById("f-description").value.trim();
    const price = Number(document.getElementById("f-price").value);
    const payload = {
      title: title, description: description, price: price,
      category_id: Number(document.getElementById("f-category").value)
    };
    let valid = true;
    const errors = {
      title: title.length < 3 ? "Не менее 3 символов" : "",
      description: description.length < 10 ? "Не менее 10 символов" : "",
      price: price > 0 ? "" : "Цена должна быть больше нуля"
    };
    Object.keys(errors).forEach(function (key) {
      document.getElementById("err-" + key).textContent = errors[key];
      if (errors[key]) valid = false;
    });
    if (!valid) return;

    const id = state.formId;
    const data = await call(
      function () { return id ? api.put("/api/listings/" + id, payload) : api.post("/api/listings", payload); },
      function () { return id ? demo.updateListing(id, payload, state.user) : demo.createListing(payload, state.user); }
    );
    toast(id && data.status === "pending"
      ? "Объявление сохранено и отправлено на повторную модерацию"
      : (id ? "Объявление сохранено" : "Объявление создано и отправлено на модерацию"), "success");
    navigate("#/listing/" + data.listing_id);
  }

  // -------------------------------------------------------- личный кабинет
  function viewProfile(seq) {
    if (!state.user) {
      mount('<div class="empty"><strong>Личный кабинет</strong>Войдите в аккаунт, чтобы увидеть свои объявления и платежи.</div>' +
        '<div class="toolbar"><button type="button" class="btn btn-primary" data-action="open-login">Войти</button></div>');
      return;
    }
    if (!isRegisteredUser()) {
      mount('<div class="empty"><strong>Личный кабинет недоступен</strong>' +
        'Учётные записи модератора и администратора не имеют профиля продавца. ' +
        'Для публикации объявлений войдите как пользователь.</div>');
      return;
    }
    const seller = state.sellers.find(function (item) { return item.seller_id === state.user.seller_id; });
    mount(
      '<div class="profile-grid"><section class="card pad"><div class="profile-avatar">' +
      esc(initials(state.user.login)) + "</div><h1 class=\"section-title\">" + esc(state.user.login) + "</h1>" +
      '<dl class="info-list"><dt>Роль</dt><dd>' + esc(ROLE_LABELS[state.user.role] || state.user.role) + "</dd>" +
      "<dt>Продавец</dt><dd>" + esc(seller ? seller.full_name : "Не привязан") + "</dd>" +
      "<dt>Идентификатор</dt><dd>№" + state.user.user_id + "</dd></dl>" +
      (canPublish() ? '<div class="toolbar"><a class="btn btn-success" href="#/new">Разместить объявление</a></div>' : "") +
      "</section><div id=\"profile-data\"><div class=\"loading\">Загрузка данных…</div></div></div>"
    );
    const sellerId = state.user.seller_id;
    Promise.all([
      call(function () { return api.get("/api/listings", { seller_id: sellerId || "", limit: 50 }); },
        function () { return demo.listings({ seller_id: sellerId, limit: 50 }); }),
      call(function () { return api.get("/api/payments"); },
        function () { return demo.payments(); })
    ]).then(function (results) {
      if (seq !== renderSeq) return;
      const listings = results[0], payments = results[1];
      const myIds = new Set(listings.map(function (item) { return item.listing_id; }));
      const myPayments = payments.filter(function (payment) { return myIds.has(payment.listing_id); });
      document.getElementById("profile-data").innerHTML =
        '<section class="card pad"><h2 class="side-title">Мои объявления (' + listings.length + ")</h2>" +
        (listings.length ? table(
          ["Номер", "Название", "Цена", "Статус", "Просмотры", "Действие"],
          listings.map(function (item) {
            return ["№" + item.listing_id, '<a href="#/listing/' + item.listing_id + '">' + esc(item.title) + "</a>",
              money(item.price), statusBadge(item.status), String(item.views_count),
              canPublish() && owns(item) ? '<a href="#/edit/' + item.listing_id + '">Изменить</a>' : "—"];
          })) : '<div class="empty">Объявлений пока нет</div>') +
        "</section>" +
        '<section class="card pad" style="margin-top:16px"><h2 class="side-title">Платежи за продвижение (' + myPayments.length + ")</h2>" +
        (myPayments.length ? table(["Квитанция", "Объявление", "Сумма", "Дата", "Статус"],
          myPayments.map(function (payment) {
            return [esc(payment.receipt_number), "№" + payment.listing_id, money(payment.amount),
              esc(dateText(payment.paid_at, true)), esc(payment.payment_status === "paid" ? "Оплачен" : payment.payment_status)];
          })) : '<div class="empty">Платежей пока нет</div>') + "</section>";
    }).catch(function (error) {
      if (seq === renderSeq) toast(error.message, "error");
    });
  }

  function table(headers, rows) {
    return '<div class="table-wrap"><table><thead><tr>' +
      headers.map(function (head) { return "<th>" + esc(head) + "</th>"; }).join("") +
      "</tr></thead><tbody>" +
      rows.map(function (row) {
        return "<tr>" + row.map(function (cell, index) {
          return '<td class="' + (index === 1 ? "wrap" : "") + '">' + cell + "</td>";
        }).join("") + "</tr>";
      }).join("") + "</tbody></table></div>";
  }

  // ------------------------------------------------------------- модерация
  async function viewModeration(seq) {
    if (!isModerator()) {
      mount('<div class="empty"><strong>Недостаточно прав</strong>Журнал модерации доступен модератору и администратору.</div>');
      return;
    }
    mount('<div class="section-head"><div><h1 class="section-title">Панель модерации</h1>' +
      '<p class="section-subtitle">Проверка объявлений и журнал изменений статусов.</p></div>' +
      '<button type="button" class="btn btn-ghost" data-action="reload">Обновить</button></div>' +
      '<div id="moderation-data"><div class="loading">Загрузка…</div></div>');
    const [items, logs] = await Promise.all([
      call(function () { return api.get("/api/listings", { limit: 50 }); },
        function () { return demo.listings({ limit: 50 }); }),
      call(function () { return api.get("/api/moderation-log"); },
        function () { return demo.moderationLog(); })
    ]);
    if (seq !== renderSeq) return;
    document.getElementById("moderation-data").innerHTML =
      '<section class="card pad"><h2 class="side-title">Объявления</h2>' + table(
        ["Номер", "Название", "Категория", "Цена", "Статус", "Действие"],
        items.map(function (item) {
          return ["№" + item.listing_id, '<a href="#/listing/' + item.listing_id + '">' + esc(item.title) + "</a>",
            esc(item.category_name), money(item.price), statusBadge(item.status),
            '<div class="row-actions">' +
            '<button type="button" class="btn btn-success btn-sm" data-action="moderate" data-id="' + item.listing_id +
            '" data-status="published">Опубликовать</button>' +
            '<button type="button" class="btn btn-danger btn-sm" data-action="moderate" data-id="' + item.listing_id +
            '" data-status="rejected">Отклонить</button></div>'];
        })) + "</section>" +
      '<section class="card pad" style="margin-top:16px"><h2 class="side-title">Журнал модерации (' + logs.length + ")</h2>" +
      table(["Номер", "Объявление", "Модератор", "Было", "Стало", "Комментарий", "Дата"],
        logs.map(function (log) {
          return ["№" + log.log_id, "№" + log.listing_id, esc(log.moderator_login || "—"),
            esc(STATUS_LABELS[log.old_status] || log.old_status || "—"),
            esc(STATUS_LABELS[log.new_status] || log.new_status), esc(log.comment || "—"),
            esc(dateText(log.changed_at, true))];
        })) + "</section>";
  }

  // ------------------------------------------------------------- модальные
  function openModal(html) {
    modalRoot.innerHTML = '<div class="modal-backdrop" data-action="close-modal"><div class="modal" role="dialog" aria-modal="true">' + html + "</div></div>";
    const first = modalRoot.querySelector("input, textarea, button");
    if (first) first.focus();
  }

  function closeModal() { modalRoot.innerHTML = ""; }

  function openLoginModal() {
    openModal('<div class="modal-header"><h2>Вход в систему</h2>' +
      '<button type="button" class="modal-close" data-action="close-modal" aria-label="Закрыть">✕</button></div>' +
      '<div class="modal-body"><form id="login-form"><div class="field"><label for="login-name">Логин</label>' +
      '<input id="login-name" autocomplete="username" required></div>' +
      '<div class="field"><label for="login-password">Пароль</label>' +
      '<input id="login-password" type="password" autocomplete="current-password" required></div>' +
      '<button type="submit" class="btn btn-primary btn-block">Войти</button></form>' +
      '<p class="modal-hint">Учебные учётные записи: user_smirnov / user123 (покупатель и продавец), ' +
      'user_kozlova / user123, moderator / moder123, admin / admin123.</p></div>');
  }

  function openCommentModal(id, status) {
    openModal('<div class="modal-header"><h2>' + esc(STATUS_LABELS[status]) + " объявления №" + id + "</h2>" +
      '<button type="button" class="modal-close" data-action="close-modal" aria-label="Закрыть">✕</button></div>' +
      '<div class="modal-body"><form id="comment-form"><div class="field">' +
      '<label for="moderation-comment">Комментарий (необязательно)</label>' +
      '<textarea id="moderation-comment" maxlength="500" placeholder="Причина решения"></textarea></div>' +
      '<button type="submit" class="btn btn-primary btn-block">Сохранить решение</button></form></div>');
    modalRoot.dataset.listingId = String(id);
    modalRoot.dataset.status = status;
  }

  async function submitLogin(form) {
    const login = document.getElementById("login-name").value.trim();
    const password = document.getElementById("login-password").value;
    try {
      const payload = await call(
        function () { return api.login(login, password); },
        function () { return demo.login(login, password); }
      );
      api.setToken(payload.token);
      state.user = payload.user;
      if (!state.demoMode) localStorage.setItem("ads-token", payload.token);
      closeModal();
      toast("Вход выполнен: " + payload.user.login, "success");
      render();
    } catch (error) {
      toast(error.message, "error");
    }
  }

  async function submitModeration(form) {
    const id = Number(modalRoot.dataset.listingId);
    const status = modalRoot.dataset.status;
    const comment = document.getElementById("moderation-comment").value.trim();
    try {
      await call(
        function () { return api.post("/api/listings/" + id + "/moderate", { status: status, comment: comment || null }); },
        function () { return demo.moderate(id, status, comment, state.user); }
      );
      closeModal();
      toast("Статус объявления обновлён", "success");
      render();
    } catch (error) {
      toast(error.message, "error");
    }
  }

  async function download(path) {
    if (state.demoMode) {
      toast("Генерация файлов доступна с подключённым сервером", "error");
      return;
    }
    try {
      const result = await api.download(path);
      const url = URL.createObjectURL(result.blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = result.filename;
      anchor.click();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    } catch (error) {
      toast(error.message, "error");
    }
  }

  // --------------------------------------------------------------- события
  document.addEventListener("click", function (event) {
    const trigger = event.target.closest("[data-action]");
    if (!trigger) return;
    const action = trigger.dataset.action;

    if (action === "close-modal") {
      if (trigger.classList.contains("modal-backdrop") && event.target !== trigger) return;
      closeModal();
      return;
    }
    if (action === "open-login") { openLoginModal(); return; }
    if (action === "logout") {
      api.setToken(null);
      state.user = null;
      localStorage.removeItem("ads-token");
      toast("Выход выполнен");
      render();
      return;
    }
    if (action === "reload") { render(); return; }
    if (action === "hide-demo-banner") {
      sessionStorage.setItem("ads-demo-banner-hidden", "1");
      document.getElementById("demo-banner").hidden = true;
      return;
    }
    if (action === "hero-search") {
      state.filters.query = document.getElementById("hero-query").value.trim();
      viewHome(renderSeq);
      return;
    }
    if (action === "chip") {
      state.filters.category_id = trigger.dataset.id;
      viewHome(renderSeq);
      return;
    }
    if (action === "apply-filters") {
      state.filters.query = document.getElementById("hero-query").value.trim();
      state.filters.category_id = document.getElementById("filter-category").value;
      state.filters.price_from = document.getElementById("price-from").value;
      state.filters.price_to = document.getElementById("price-to").value;
      const statusSelect = document.getElementById("filter-status");
      state.filters.status = statusSelect ? statusSelect.value : "";
      viewHome(renderSeq);
      return;
    }
    if (action === "reset-filters") {
      state.filters = { query: "", category_id: "", price_from: "", price_to: "", status: "" };
      viewHome(renderSeq);
      return;
    }
    if (action === "moderate") { openCommentModal(Number(trigger.dataset.id), trigger.dataset.status); return; }
    if (action === "download") { event.preventDefault(); download(trigger.dataset.path); return; }

    if (action === "promote") {
      const id = Number(trigger.dataset.id);
      const tariff = trigger.dataset.tariff;
      call(
        function () { return api.post("/api/listings/" + id + "/promotion", { promotion_type: tariff }); },
        function () { return demo.buyPromotion(id, tariff, state.user || { login: "demo" }); }
      ).then(function () {
        toast("Продвижение куплено, квитанция сохранена", "success");
        state.viewed.delete(id);
        render();
      }).catch(function (error) { toast(error.message, "error"); });
      return;
    }
    if (action === "delete") {
      const id = Number(trigger.dataset.id);
      if (!window.confirm("Удалить объявление №" + id + "?")) return;
      call(function () { return api.delete("/api/listings/" + id); },
        function () { return demo.deleteListing(id); })
        .then(function () { toast("Объявление удалено", "success"); navigate("#/"); })
        .catch(function (error) { toast(error.message, "error"); });
      return;
    }
  });

  document.addEventListener("submit", function (event) {
    if (event.target.id === "login-form") { event.preventDefault(); submitLogin(event.target); }
    else if (event.target.id === "comment-form") { event.preventDefault(); submitModeration(event.target); }
    else if (event.target.id === "listing-form") { event.preventDefault(); saveListing(event.target); }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.id === "hero-query") {
      state.filters.query = event.target.value.trim();
      viewHome(renderSeq);
    }
    if (event.key === "Escape") closeModal();
  });

  document.getElementById("burger").addEventListener("click", function () {
    const open = nav.classList.toggle("open");
    this.setAttribute("aria-expanded", String(open));
  });
  window.addEventListener("hashchange", render);

  // ------------------------------------------------------------ инициализация
  async function init() {
    let overrides = null;
    try {
      const response = await fetch("config.json", { cache: "no-store" });
      if (response.ok) overrides = await response.json();
    } catch (_) { /* файл настроек необязателен */ }
    if (overrides) {
      Object.assign(cfg, overrides);
      api.baseUrl = String(cfg.apiBase || "").replace(/\/$/, "");
    }
    const params = new URLSearchParams(location.search);
    if (params.get("demo") === "1") {
      cfg.demoFallback = true;
      setDemoMode(true);
    }

    const saved = localStorage.getItem("ads-token");
    if (saved) {
      api.setToken(saved);
      try {
        state.user = saved.startsWith("demo-") ? demo.me(saved) : await api.me();
        state.serverOnline = true;
      } catch (_) {
        api.setToken(null);
        localStorage.removeItem("ads-token");
      }
    }

    const dictionaryResults = await Promise.all([
      call(function () { return api.get("/api/categories"); }, function () { return demo.categories(); }),
      call(function () { return api.get("/api/sellers"); }, function () { return demo.sellers(); })
    ]);
    state.categories = dictionaryResults[0];
    state.sellers = dictionaryResults[1];

    // Демо-вход только для проверки вёрстки: ?demo=1&user=moderator
    if (cfg.demoFallback && params.get("demo") === "1" && params.get("user")) {
      try { state.user = demo.me("demo-" + params.get("user")); } catch (_) { /* неизвестный логин */ }
    }

    if (!state.demoMode) {
      setDemoMode(false);
      api.get("/health").then(function () { state.serverOnline = true; }).catch(function () { setDemoMode(true); });
    }
    render();
  }

  init();
})();
