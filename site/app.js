(async function () {
  const { labels, items } = await (await fetch("data.json")).json();
  const RANK = Object.keys(labels.official);
  const KEYS = ["group", "official", "category", "format"];
  const state = { q: "", sort: "default", group: new Set(), official: new Set(), category: new Set(), format: new Set() };
  const groupOf = (m) => (labels.groups.find((g) => g.types.includes(m.unit_type)) || {}).title;
  const groupIdx = (m) => labels.groups.findIndex((g) => g.title === groupOf(m));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const official = (k) => `<span class="dot o-${esc(k)}">${esc(labels.official[k])}</span>`;

  const SORTS = {
    default: (a, b) => groupIdx(a) - groupIdx(b) || RANK.indexOf(a.official) - RANK.indexOf(b.official) || (b.stars || 0) - (a.stars || 0),
    stars: (a, b) => (b.stars ?? -1) - (a.stars ?? -1),
    published: (a, b) => String(b.published || "").localeCompare(String(a.published || "")),
    name: (a, b) => a.name.localeCompare(b.name, "zh-CN"),
  };

  // 页头统计
  const units = new Set(items.map((m) => m.unit)).size;
  const nOfficial = items.filter((m) => m.official === "official").length;
  const updated = items.map((m) => (String(m.verified || "").match(/\d{4}-\d{2}-\d{2}/) || [m.added])[0]).sort().pop();
  document.getElementById("stats").innerHTML = [[items.length, "模板"], [units, "单位"], [nOfficial, "官方发布"], [updated, "最近更新"]]
    .map(([v, k]) => `<li><b>${esc(v)}</b><span>${k}</span></li>`).join("");

  function chips(id, key, options) {
    const box = document.getElementById(id);
    for (const [value, text] of options) {
      const n = items.filter((m) => (key === "group" ? groupOf(m) === value : [].concat(m[key]).includes(value))).length;
      if (!n) continue;
      const b = document.createElement("button");
      b.className = "chip" + (key === "official" ? ` dot o-${value}` : "");
      b.type = "button";
      b.dataset.key = key;
      b.setAttribute("aria-pressed", "false");
      b.innerHTML = `${esc(text)}<span class="n">${n}</span>`;
      b.onclick = () => {
        state[key].has(value) ? state[key].delete(value) : state[key].add(value);
        b.setAttribute("aria-pressed", String(state[key].has(value)));
        render();
      };
      box.append(b);
    }
  }
  chips("f-group", "group", labels.groups.map((g) => [g.title, g.title]));
  chips("f-official", "official", Object.entries(labels.official));
  chips("f-category", "category", Object.entries(labels.category));
  chips("f-format", "format", Object.entries(labels.format));

  const match = (m) => {
    if (state.group.size && !state.group.has(groupOf(m))) return false;
    if (state.official.size && !state.official.has(m.official)) return false;
    if (state.category.size && !m.category.some((c) => state.category.has(c))) return false;
    if (state.format.size && !state.format.has(m.format)) return false;
    if (state.q) {
      const hay = [m.name, m.unit, m.id, m.publisher, m.notes, ...(m.colors || [])].join(" ").toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    return true;
  };

  const grid = document.getElementById("grid");
  const reset = document.getElementById("reset");
  function render() {
    const list = items.filter(match).sort(SORTS[state.sort]);
    const filtered = state.q || KEYS.some((k) => state[k].size);
    document.getElementById("count").textContent = filtered ? `筛选结果 ${list.length} / ${items.length}` : `共 ${items.length} 个模板`;
    reset.hidden = !filtered;
    grid.innerHTML = list.length ? list.map((m) => `
      <a class="card" href="t/${esc(m.id)}/" data-id="${esc(m.id)}">
        <div class="thumb"><img loading="lazy" src="${esc(m.preview.thumb)}" alt="${esc(m.name)} 封面"></div>
        <div class="meta">
          <h3 title="${esc(m.name)}">${esc(m.name)}</h3>
          <div class="unit">${esc(m.unit)}${m.stars != null ? ` · ★${m.stars}` : ""}</div>
          <div class="tags">
            <span class="tag">${official(m.official)}</span>
            ${m.category.map((c) => `<span class="tag">${esc(labels.category[c])}</span>`).join("")}
            <span class="tag">${esc(labels.format[m.format])}</span>
            ${m.archive ? `<span class="tag">可下载</span>` : ""}
          </div>
        </div>
      </a>`).join("") : `<p class="empty">没有符合条件的模板</p>`;
  }
  document.getElementById("q").oninput = (e) => { state.q = e.target.value.trim().toLowerCase(); render(); };
  document.getElementById("sort").onchange = (e) => { state.sort = e.target.value; render(); };
  reset.onclick = () => {
    KEYS.forEach((k) => state[k].clear());
    state.q = "";
    document.getElementById("q").value = "";
    document.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", "false"));
    render();
  };

  const dlg = document.getElementById("detail");
  dlg.querySelector(".close").onclick = () => dlg.close();
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
  grid.addEventListener("click", (e) => {
    const card = e.target.closest(".card");
    if (!card || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button) return;
    e.preventDefault();
    const m = items.find((x) => x.id === card.dataset.id);
    const L = m.links;
    const links = [`<a href="${esc(L.page)}" target="_blank" rel="noopener">来源页面</a>`];
    if (L.download) links.push(`<a href="${esc(L.download)}" target="_blank" rel="noopener">直接下载</a>`);
    (L.mirrors || []).forEach((u, i) => links.push(`<a href="${esc(u)}" target="_blank" rel="noopener">镜像 ${i + 1}</a>`));
    const arc = (m.archive || []).map((x) => `<a href="${esc(x.url)}">${esc(x.label)}</a><span class="size">${Math.round(x.bytes / 1048576)} MB</span>`).join("<br>");
    const record = `https://github.com/gad-en1nd/sysu-slide-templates/tree/main/templates/${encodeURIComponent(m.id)}`;
    links.push(`<a href="t/${encodeURIComponent(m.id)}/">单独页面</a>`);
    links.push(`<a href="${record}" target="_blank" rel="noopener">记录页</a>`);
    document.getElementById("detail-body").innerHTML = `
      <h2>${esc(m.name)}</h2>
      <dl>
        <dt>编号</dt><dd><code>${esc(m.id)}</code></dd>
        <dt>单位</dt><dd>${esc(m.unit)}</dd>
        <dt>来源</dt><dd>${official(m.official)}${m.publisher ? `（${esc(m.publisher)}）` : ""}</dd>
        <dt>用途</dt><dd>${m.category.map((c) => esc(labels.category[c])).join("、")}</dd>
        <dt>格式</dt><dd>${esc(labels.format[m.format])}${m.aspect && m.aspect !== "unknown" ? ` · ${esc(m.aspect)}` : ""}</dd>
        ${m.colors ? `<dt>配色</dt><dd>${m.colors.map(esc).join("、")}</dd>` : ""}
        <dt>获取</dt><dd>${esc(labels.get[m.get])}${m.get_note ? `：${esc(m.get_note)}` : ""}</dd>
        <dt>许可</dt><dd>${esc(m.license === "unknown" ? "未声明" : m.license)}${m.license_note ? `（${esc(m.license_note)}）` : ""}</dd>
        ${m.published ? `<dt>发布</dt><dd>${esc(m.published)}</dd>` : ""}
        ${m.notes ? `<dt>备注</dt><dd>${esc(m.notes)}</dd>` : ""}
        <dt>链接</dt><dd class="links">${links.join("")}</dd>
        ${arc ? `<dt>存档</dt><dd>${arc}</dd>` : ""}
      </dl>
      <h4>封面</h4><img src="${esc(m.preview.cover)}" alt="${esc(m.name)} 封面">
      ${m.preview.pages ? `<h4>内页</h4><img src="${esc(m.preview.pages)}" alt="${esc(m.name)} 内页">` : ""}`;
    dlg.showModal();
    dlg.scrollTop = 0;
  });
  render();
})();
