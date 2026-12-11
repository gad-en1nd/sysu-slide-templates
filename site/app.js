(async function () {
  const { labels, items } = await (await fetch("data.json")).json();
  const RANK = Object.keys(labels.official);
  const state = { q: "", group: new Set(), official: new Set(), category: new Set(), format: new Set() };
  const groupOf = (m) => (labels.groups.find((g) => g.types.includes(m.unit_type)) || {}).title;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  items.sort((a, b) =>
    labels.groups.findIndex((g) => g.title === groupOf(a)) - labels.groups.findIndex((g) => g.title === groupOf(b)) ||
    RANK.indexOf(a.official) - RANK.indexOf(b.official) || (b.stars || 0) - (a.stars || 0));

  function chips(id, key, options) {
    const box = document.getElementById(id);
    for (const [value, text] of options) {
      const n = items.filter((m) => (key === "group" ? groupOf(m) === value : [].concat(m[key]).includes(value))).length;
      if (!n) continue;
      const b = document.createElement("button");
      b.className = "chip"; b.type = "button"; b.setAttribute("aria-pressed", "false");
      b.textContent = `${text} ${n}`;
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
      const hay = [m.name, m.unit, m.id, m.publisher, ...(m.colors || [])].join(" ").toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    return true;
  };

  const grid = document.getElementById("grid");
  function render() {
    const list = items.filter(match);
    document.getElementById("count").textContent = `显示 ${list.length} / ${items.length} 个模板`;
    grid.innerHTML = list.map((m, i) => `
      <button class="card" type="button" data-id="${esc(m.id)}">
        <div class="thumb">${m.preview.thumb ? `<img loading="lazy" src="${esc(m.preview.thumb)}" alt="${esc(m.name)} 封面">` : "预览待补"}</div>
        <div class="meta">
          <h3>${esc(m.name)}</h3>
          <div class="unit">${esc(m.unit)}${m.stars != null ? ` · ⭐${m.stars}` : ""}</div>
          <div class="tags">
            <span class="tag">${esc(labels.official[m.official])}</span>
            ${m.category.map((c) => `<span class="tag">${esc(labels.category[c])}</span>`).join("")}
            <span class="tag">${esc(labels.format[m.format])}</span>
          </div>
        </div>
      </button>`).join("");
  }
  document.getElementById("q").oninput = (e) => { state.q = e.target.value.trim().toLowerCase(); render(); };

  const dlg = document.getElementById("detail");
  dlg.querySelector(".close").onclick = () => dlg.close();
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });
  grid.addEventListener("click", (e) => {
    const card = e.target.closest(".card");
    if (!card) return;
    const m = items.find((x) => x.id === card.dataset.id);
    const L = m.links;
    const links = [`<a href="${esc(L.page)}" target="_blank" rel="noopener">来源页面</a>`];
    if (L.download) links.push(`<a href="${esc(L.download)}" target="_blank" rel="noopener">直接下载</a>`);
    (L.mirrors || []).forEach((u, i) => links.push(`<a href="${esc(u)}" target="_blank" rel="noopener">镜像 ${i + 1}</a>`));
    document.getElementById("detail-body").innerHTML = `
      <h2>${esc(m.name)}</h2>
      <dl>
        <dt>单位</dt><dd>${esc(m.unit)}</dd>
        <dt>来源</dt><dd>${esc(labels.official[m.official])}　${esc(m.publisher || "")}</dd>
        <dt>用途</dt><dd>${m.category.map((c) => esc(labels.category[c])).join(" / ")}</dd>
        <dt>格式</dt><dd>${esc(labels.format[m.format])}${m.aspect && m.aspect !== "unknown" ? `　${esc(m.aspect)}` : ""}</dd>
        <dt>获取</dt><dd>${esc(labels.get[m.get])}${m.get_note ? `：${esc(m.get_note)}` : ""}</dd>
        <dt>许可</dt><dd>${esc(m.license === "unknown" ? "未声明" : m.license)}${m.license_note ? `（${esc(m.license_note)}）` : ""}</dd>
        ${m.published ? `<dt>发布</dt><dd>${esc(m.published)}</dd>` : ""}
        ${m.notes ? `<dt>备注</dt><dd>${esc(m.notes)}</dd>` : ""}
        <dt>链接</dt><dd>${links.join("　")}</dd>
      </dl>
      ${m.preview.cover ? `<img src="${esc(m.preview.cover)}" alt="封面">` : "<p>预览待补。欢迎在 GitHub 提交截图。</p>"}
      ${m.preview.pages ? `<img src="${esc(m.preview.pages)}" alt="内页">` : ""}`;
    dlg.showModal();
  });
  render();
})();
