// Reads the domains on the page you are looking at and adds them to one list.
// It makes no requests of its own: the "Next page" button follows the site's
// own link once per click, so you stay in control of the browsing.
(async () => {
  const DOMAIN = /^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9-]{2,})+$/i;
  const KEY = "collected";

  function domainsOnPage() {
    const found = [];
    for (const row of document.querySelectorAll("table tr")) {
      const link = row.querySelector("td a");
      if (!link || link.closest("tr") !== row) continue;
      // Long names can be shortened on screen; the title then holds the full one.
      const name = [link.title, link.textContent].map((t) => (t || "").trim()).find((t) => DOMAIN.test(t));
      if (name) found.push(name);
    }
    return found;
  }

  function pageInfo() {
    const m = document.body.innerText.match(/Page\s+([\d,]+)\s+of\s+([\d,]+)/i);
    return m && { page: +m[1].replace(/,/g, ""), of: +m[2].replace(/,/g, "") };
  }

  const nextLink = () =>
    [...document.querySelectorAll("a[href]")].find((a) => /^Next Page/i.test(a.textContent.trim())) ||
    [...document.querySelectorAll("a[href]")].find((a) => /^Next\b/i.test(a.textContent.trim()));

  const info = pageInfo();
  const here = domainsOnPage();
  if (!here.length) return;

  const load = async () => (await chrome.storage.local.get(KEY))[KEY] || { names: {}, pages: [] };
  let data = await load();
  for (const n of here) data.names[n.toLowerCase()] ??= n;
  if (info && !data.pages.includes(info.page)) data.pages.push(info.page);
  await chrome.storage.local.set({ [KEY]: data });

  const box = document.createElement("div");
  box.id = "domain-collector";
  box.style.cssText =
    "position:fixed;right:16px;bottom:16px;z-index:2147483647;background:#fff;color:#111;border:2px solid #15803d;" +
    "border-radius:10px;padding:12px;font:14px/1.5 sans-serif;box-shadow:0 4px 16px #0004;width:210px";
  const text = document.createElement("div");
  box.append(text);

  const button = (label, id, onClick) => {
    const b = document.createElement("button");
    b.textContent = label;
    b.id = id;
    b.style.cssText =
      "display:block;width:100%;margin-top:6px;padding:7px;cursor:pointer;font:inherit;background:#15803d;color:#fff;border:0;border-radius:6px";
    b.addEventListener("click", () => onClick(b));
    box.append(b);
    return b;
  };

  const list = () => Object.values(data.names).join("\n");
  function show() {
    const missing = info ? Array.from({ length: info.of }, (_, i) => i + 1).filter((p) => !data.pages.includes(p)) : [];
    text.textContent =
      `${Object.keys(data.names).length} domains collected.` +
      (info ? missing.length ? ` Pages left: ${missing.length} of ${info.of}.` : ` All ${info.of} pages done.` : "");
  }

  const next = info && info.page >= info.of ? null : nextLink();
  if (next) button("Next page", "dc-next", () => next.click());
  button("Copy all", "dc-copy", async (b) => {
    data = await load(); // other tabs may have added more
    try {
      await navigator.clipboard.writeText(list());
      b.textContent = "Copied";
    } catch {
      b.textContent = "Copy failed, use Save file";
    }
    show();
  });
  button("Save file", "dc-save", async () => {
    data = await load();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([list()], { type: "text/plain" }));
    a.download = "domains.txt";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  });
  button("Clear, start new list", "dc-clear", async () => {
    if (!confirm("Delete the collected list?")) return;
    data = { names: {}, pages: [] };
    await chrome.storage.local.set({ [KEY]: data });
    show();
  }).style.background = "#6b7280";

  show();
  document.body.append(box);
})();
