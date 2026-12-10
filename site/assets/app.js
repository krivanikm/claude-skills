const I18N = {
  en: {
    title: "Claude Skills Encyclopedia",
    searchPlaceholder: "Search skills, tags, descriptions",
    searchLabel: "Search skills",
    heroTitle: "Teach Claude new tricks.",
    heroText: "Original skills you can install in one line, plus a curated catalog of the best external ones.",
    statSkills: "skills",
    statExternal: "external",
    statOurs: "original",
    source: "Source",
    all: "All",
    ours: "Ours",
    external: "External",
    allCategories: "All categories",
    results: (n) => (n === 1 ? "1 skill" : n + " skills"),
    emptyTitle: "No skills match",
    emptyText: "Try a different search or clear the filters.",
    clearFilters: "Clear filters",
    moreCategories: (n) => "More categories (" + n + ")",
    fewerCategories: "Fewer categories",
    showMore: (n) => "Show " + n + " more",
    stars: "GitHub stars",
    badgeOurs: "Ours",
    badgeNew: "New",
    badgeExternal: "External",
    collectionsTitle: "Collections",
    collectionsText: "Larger lists and hubs worth browsing.",
    back: "Back to all skills",
    install: "Install",
    copy: "Copy",
    copied: "Copied",
    viewOnGithub: "View on GitHub",
    category: "Category",
    author: "Author",
    license: "License",
    requires: "Requires",
    files: "Files",
    sourceLabel: "Source",
    none: "None",
    documentation: "SKILL.md",
    loading: "Loading SKILL.md",
    loadError: "Could not load SKILL.md.",
    openRaw: "Open SKILL.md on GitHub",
    notFound: "Skill not found.",
    footer: "An open catalog of Claude Agent Skills.",
    footerRepo: "GitHub repository",
    footerContribute: "Contribute",
    langLabel: "Language"
  },
  sk: {
    title: "Encyklopédia Claude skillov",
    searchPlaceholder: "Hľadaj skilly, tagy, popisy",
    searchLabel: "Hľadať skilly",
    heroTitle: "Nauč Clauda nové triky.",
    heroText: "Vlastné skilly na inštaláciu jedným riadkom a kurátorovaný katalóg tých najlepších externých.",
    statSkills: "skillov",
    statExternal: "externých",
    statOurs: "vlastných",
    source: "Zdroj",
    all: "Všetky",
    ours: "Naše",
    external: "Externé",
    allCategories: "Všetky kategórie",
    results: (n) => (n === 1 ? "1 skill" : n >= 2 && n <= 4 ? n + " skilly" : n + " skillov"),
    emptyTitle: "Nič sme nenašli",
    emptyText: "Skús iné hľadanie alebo zruš filtre.",
    clearFilters: "Zrušiť filtre",
    moreCategories: (n) => "Ďalšie kategórie (" + n + ")",
    fewerCategories: "Menej kategórií",
    showMore: (n) => "Zobraziť ďalších " + n,
    stars: "Hviezdičky na GitHube",
    badgeOurs: "Naše",
    badgeNew: "Nové",
    badgeExternal: "Externé",
    collectionsTitle: "Kolekcie",
    collectionsText: "Väčšie zoznamy a rozcestníky, ktoré stoja za pozretie.",
    back: "Späť na všetky skilly",
    install: "Inštalácia",
    copy: "Kopírovať",
    copied: "Skopírované",
    viewOnGithub: "Zobraziť na GitHube",
    category: "Kategória",
    author: "Autor",
    license: "Licencia",
    requires: "Vyžaduje",
    files: "Súbory",
    sourceLabel: "Zdroj",
    none: "Nič",
    documentation: "SKILL.md",
    loading: "Načítavam SKILL.md",
    loadError: "SKILL.md sa nepodarilo načítať.",
    openRaw: "Otvoriť SKILL.md na GitHube",
    notFound: "Skill sa nenašiel.",
    footer: "Otvorený katalóg Claude Agent Skills.",
    footerRepo: "Repozitár na GitHube",
    footerContribute: "Prispieť",
    langLabel: "Jazyk"
  }
};

const PAGE_SIZE = 60;
const VISIBLE_CHIPS = 8;

const state = {
  data: null,
  lang: "en",
  query: "",
  source: "all",
  category: "all",
  scroll: 0,
  categoriesOpen: false,
  limit: PAGE_SIZE
};

const app = document.getElementById("app");
const searchInput = document.getElementById("search");

function t(key) {
  return I18N[state.lang][key];
}

function el(tag, props, ...children) {
  const node = document.createElement(tag);
  if (props) {
    for (const [key, value] of Object.entries(props)) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    }
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child.nodeType ? child : document.createTextNode(child));
  }
  return node;
}

function readStoredLang() {
  try {
    const stored = localStorage.getItem("skills-lang");
    if (stored === "en" || stored === "sk") return stored;
  } catch (error) {
    return null;
  }
  return null;
}

function storeLang(lang) {
  try {
    localStorage.setItem("skills-lang", lang);
  } catch (error) {
    return;
  }
}

function detectLang() {
  const stored = readStoredLang();
  if (stored) return stored;
  const nav = (navigator.language || "en").toLowerCase();
  return nav.startsWith("sk") || nav.startsWith("cs") ? "sk" : "en";
}

function summaryOf(skill) {
  return skill.summary[state.lang] || skill.summary.en || "";
}

function categoryName(id) {
  const found = state.data.categories.find((c) => c.id === id);
  return found ? found[state.lang] || found.en : id;
}

function badgeFor(skill) {
  if (skill.source === "external") return el("span", { class: "badge badge-external", text: t("badgeExternal") });
  if (skill.origin === "new") return el("span", { class: "badge badge-new", text: t("badgeNew") });
  return el("span", { class: "badge badge-ours", text: t("badgeOurs") });
}

function formatStars(n) {
  return n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k" : String(n);
}

function starsBadge(skill) {
  if (typeof skill.stars !== "number") return null;
  return el("span", { class: "stars", title: t("stars") }, "★ " + formatStars(skill.stars));
}

function matches(skill) {
  if (state.source === "ours" && skill.source !== "ours") return false;
  if (state.source === "external" && skill.source !== "external") return false;
  if (state.category !== "all" && skill.category !== state.category) return false;
  const query = state.query.trim().toLowerCase();
  if (!query) return true;
  const haystack = [
    skill.name,
    skill.summary.en,
    skill.summary.sk,
    skill.description,
    skill.author,
    (skill.tags || []).join(" ")
  ].join(" ").toLowerCase();
  return query.split(/\s+/).every((word) => haystack.includes(word));
}

function applyChrome() {
  document.documentElement.lang = state.lang;
  document.title = t("title");
  document.getElementById("brand-text").textContent = t("title");
  searchInput.placeholder = t("searchPlaceholder");
  searchInput.setAttribute("aria-label", t("searchLabel"));
  document.getElementById("lang-group").setAttribute("aria-label", t("langLabel"));
  document.querySelectorAll("#lang-group button").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.lang === state.lang));
  });
  document.getElementById("footer-text").textContent = t("footer");
  const repo = document.getElementById("footer-repo");
  repo.textContent = t("footerRepo");
  repo.href = state.data.repo;
  const contribute = document.getElementById("footer-contribute");
  contribute.textContent = t("footerContribute");
  contribute.href = state.data.repo + "/blob/main/CONTRIBUTING.md";
}

function renderCard(skill) {
  const tags = (skill.tags || []).slice(0, 4);
  const meta = [categoryName(skill.category)];
  if (skill.source === "external" && skill.author) meta.push(skill.author);
  return el(
    "a",
    { class: "card", href: "#/skill/" + encodeURIComponent(skill.id) },
    el("div", { class: "card-head" }, el("h3", { class: "card-title", text: skill.name }), badgeFor(skill)),
    el("p", { class: "card-summary", text: summaryOf(skill) }),
    el("div", { class: "card-meta" }, el("span", { class: "card-cat", text: meta.join(" · ") }), starsBadge(skill)),
    tags.length ? el("div", { class: "card-tags" }, tags.map((tag) => el("span", { class: "tag", text: tag }))) : null
  );
}

function renderCollection(collection) {
  const summary = collection.summary[state.lang] || collection.summary.en || "";
  return el(
    "a",
    { class: "card collection", href: collection.url, target: "_blank", rel: "noopener" },
    el("h3", { class: "card-title" }, el("span", { text: collection.name }), el("span", { class: "arrow", "aria-hidden": "true", text: "↗" })),
    el("p", { class: "card-summary", text: summary })
  );
}

function resetFilters() {
  state.query = "";
  state.source = "all";
  state.category = "all";
  state.limit = PAGE_SIZE;
  searchInput.value = "";
  renderGrid();
  renderFilters();
}

function renderFilters() {
  const host = document.getElementById("filters");
  if (!host) return;
  const sources = [
    ["all", t("all")],
    ["ours", t("ours")],
    ["external", t("external")]
  ];
  const segmented = el(
    "div",
    { class: "segmented", role: "group", "aria-label": t("source") },
    sources.map(([value, label]) =>
      el("button", {
        type: "button",
        "aria-pressed": String(state.source === value),
        text: label,
        onclick: () => {
          state.source = value;
          state.limit = PAGE_SIZE;
          renderFilters();
          renderGrid();
        }
      })
    )
  );
  const counts = {};
  state.data.skills.forEach((skill) => {
    counts[skill.category] = (counts[skill.category] || 0) + 1;
  });
  const used = state.data.categories
    .filter((c) => counts[c.id])
    .sort((a, b) => counts[b.id] - counts[a.id]);
  const chipButton = (value, label) =>
    el("button", {
      type: "button",
      class: "chip",
      "aria-pressed": String(state.category === value),
      text: label,
      onclick: () => {
        state.category = value;
        state.limit = PAGE_SIZE;
        renderFilters();
        renderGrid();
      }
    });
  let shown = used.slice(0, VISIBLE_CHIPS);
  const hidden = used.slice(VISIBLE_CHIPS);
  if (!state.categoriesOpen) {
    const selected = used.find((c) => c.id === state.category);
    if (selected && !shown.includes(selected)) shown = shown.concat(selected);
  } else {
    shown = used;
  }
  const hiddenCount = used.length - shown.length;
  const chipRow = el(
    "div",
    { class: "filter-row", role: "group", "aria-label": t("category") },
    chipButton("all", t("allCategories")),
    shown.map((c) => chipButton(c.id, (c[state.lang] || c.en) + " " + counts[c.id])),
    hidden.length
      ? el("button", {
          type: "button",
          class: "chip chip-more",
          "aria-expanded": String(state.categoriesOpen),
          text: state.categoriesOpen ? t("fewerCategories") : t("moreCategories")(hiddenCount),
          onclick: () => {
            state.categoriesOpen = !state.categoriesOpen;
            renderFilters();
          }
        })
      : null
  );
  host.replaceChildren(el("div", { class: "filter-row" }, segmented), chipRow);
}

function renderGrid() {
  const host = document.getElementById("results");
  if (!host) return;
  const found = state.data.skills.filter(matches);
  const count = el("p", { class: "result-count", "aria-live": "polite", text: t("results")(found.length) });
  if (!found.length) {
    host.replaceChildren(
      count,
      el(
        "div",
        { class: "empty" },
        el("strong", { text: t("emptyTitle") }),
        el("span", { text: t("emptyText") }),
        el("div", null, el("button", { type: "button", text: t("clearFilters"), onclick: resetFilters }))
      )
    );
    return;
  }
  const visible = found.slice(0, state.limit);
  const remaining = found.length - visible.length;
  const fragment = document.createDocumentFragment();
  visible.forEach((skill) => fragment.append(renderCard(skill)));
  host.replaceChildren(
    count,
    el("div", { class: "grid" }, fragment),
    remaining > 0
      ? el(
          "div",
          { class: "more-wrap" },
          el("button", {
            type: "button",
            class: "btn",
            text: t("showMore")(Math.min(remaining, PAGE_SIZE)),
            onclick: () => {
              state.limit += PAGE_SIZE;
              renderGrid();
            }
          })
        )
      : null
  );
}

function renderList() {
  const skills = state.data.skills;
  const external = skills.filter((s) => s.source === "external").length;
  const ours = skills.length - external;
  const stat = (number, label) => el("span", { class: "stat" }, el("b", { text: String(number) }), label);
  const view = el(
    "div",
    null,
    el(
      "section",
      { class: "hero" },
      el("h1", { text: t("heroTitle") }),
      el("p", { text: t("heroText") }),
      el("div", { class: "stats" }, stat(skills.length, t("statSkills")), stat(ours, t("statOurs")), stat(external, t("statExternal")))
    ),
    el("div", { class: "filters", id: "filters" }),
    el("div", { id: "results" }),
    state.data.collections && state.data.collections.length
      ? el(
          "section",
          null,
          el("h2", { class: "section-title", text: t("collectionsTitle") }),
          el("p", { class: "section-sub", text: t("collectionsText") }),
          el("div", { class: "grid" }, state.data.collections.map(renderCollection))
        )
      : null
  );
  app.replaceChildren(view);
  renderFilters();
  renderGrid();
}

function stripFrontmatter(text) {
  return text.replace(/^﻿?---\r?\n[\s\S]*?\r?\n---\r?\n?/, "");
}

function metaItem(label, value) {
  return el("div", null, el("dt", { text: label }), el("dd", null, value));
}

function copyButton(command) {
  const button = el("button", { type: "button", text: t("copy") });
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(command);
    } catch (error) {
      const area = el("textarea", { readonly: true });
      area.value = command;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.append(area);
      area.select();
      try {
        document.execCommand("copy");
      } catch (inner) {
        area.remove();
        return;
      }
      area.remove();
    }
    button.textContent = t("copied");
    button.classList.add("done");
    setTimeout(() => {
      button.textContent = t("copy");
      button.classList.remove("done");
    }, 1800);
  });
  return button;
}

async function loadDocument(skill, host) {
  host.replaceChildren(el("p", { class: "status", text: t("loading") }));
  try {
    const response = await fetch(skill.skill_md);
    if (!response.ok) throw new Error(String(response.status));
    const text = stripFrontmatter(await response.text());
    const html = DOMPurify.sanitize(marked.parse(text));
    const prose = el("div", { class: "prose" });
    prose.innerHTML = html;
    prose.querySelectorAll("a").forEach((link) => {
      link.setAttribute("target", "_blank");
      link.setAttribute("rel", "noopener noreferrer");
    });
    host.replaceChildren(prose);
  } catch (error) {
    host.replaceChildren(
      el("p", { class: "status", text: t("loadError") + " " }, el("a", { href: skill.url, target: "_blank", rel: "noopener", text: t("openRaw") }))
    );
  }
}

function renderDetail(id) {
  const skill = state.data.skills.find((s) => s.id === id);
  const back = el("a", { class: "back", href: "#/" }, "← ", t("back"));
  if (!skill) {
    app.replaceChildren(el("div", { class: "detail" }, back, el("p", { class: "status", text: t("notFound") })));
    return;
  }
  const requires = skill.requires && skill.requires.length ? skill.requires.join(", ") : t("none");
  const sourceText = skill.source === "external" ? t("badgeExternal") : skill.origin === "new" ? t("badgeNew") : t("badgeOurs");
  const meta = el(
    "dl",
    { class: "meta" },
    metaItem(t("category"), categoryName(skill.category)),
    metaItem(t("author"), skill.author || "-"),
    metaItem(t("license"), skill.license || "-"),
    skill.source === "ours" ? metaItem(t("requires"), requires) : null,
    skill.source === "ours" && skill.files && skill.files.length ? metaItem(t("files"), String(skill.files.length)) : null,
    metaItem(t("sourceLabel"), sourceText),
    typeof skill.stars === "number" ? metaItem(t("stars"), "★ " + skill.stars.toLocaleString()) : null
  );
  const docHost = el("div");
  const view = el(
    "article",
    { class: "detail" },
    back,
    el(
      "header",
      { class: "detail-head" },
      el("div", { class: "badges" }, badgeFor(skill), (skill.tags || []).map((tag) => el("span", { class: "tag", text: tag }))),
      el("h1", { text: skill.name }),
      el("p", { class: "lead", text: summaryOf(skill) })
    ),
    el(
      "section",
      { class: "install" },
      el("h2", { text: t("install") }),
      el("div", { class: "cmd" }, el("code", { text: skill.install }), copyButton(skill.install))
    ),
    el("div", { class: "actions" }, el("a", { class: "btn", href: skill.url, target: "_blank", rel: "noopener", text: t("viewOnGithub") + " ↗" })),
    meta,
    el("section", { class: "doc" }, el("h2", { class: "doc-title", text: t("documentation") }), docHost)
  );
  app.replaceChildren(view);
  document.title = skill.name + " · " + t("title");
  loadDocument(skill, docHost);
}

function route() {
  if (!state.data) return;
  const hash = decodeURIComponent(location.hash || "");
  const match = hash.match(/^#\/skill\/(.+)$/);
  if (match) {
    if (!document.querySelector(".detail")) state.scroll = window.scrollY;
    renderDetail(match[1]);
    window.scrollTo(0, 0);
  } else {
    document.title = t("title");
    renderList();
    window.scrollTo(0, state.scroll || 0);
  }
}

function setLang(lang) {
  state.lang = lang;
  storeLang(lang);
  applyChrome();
  route();
}

async function init() {
  state.lang = detectLang();
  try {
    const response = await fetch("data/skills.json");
    if (!response.ok) throw new Error(String(response.status));
    state.data = await response.json();
  } catch (error) {
    app.replaceChildren(el("p", { class: "status", text: "Could not load data/skills.json." }));
    return;
  }
  applyChrome();
  searchInput.addEventListener("input", () => {
    state.query = searchInput.value;
    state.limit = PAGE_SIZE;
    if (location.hash.startsWith("#/skill/")) {
      state.scroll = 0;
      location.hash = "#/";
      return;
    }
    renderGrid();
  });
  document.querySelectorAll("#lang-group button").forEach((button) => {
    button.addEventListener("click", () => setLang(button.dataset.lang));
  });
  window.addEventListener("hashchange", route);
  route();
}

init();
