(() => {
  const CART_KEY = "leviathan_cart_v1";
  let cart = loadCart();
  let activeCategory = "todos";
  let activeSchool = "todos";
  let activeUsage = "todos";
  let searchQuery = "";

  function loadCart() {
    try {
      return JSON.parse(localStorage.getItem(CART_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveCart() {
    localStorage.setItem(CART_KEY, JSON.stringify(cart));
  }

  function formatARS(value) {
    return "$" + Math.round(value).toLocaleString("es-AR");
  }

  function getTotals() {
    let count = 0;
    let total = 0;
    for (const item of cart) {
      count += item.quantity;
      total += item.price * item.quantity;
    }
    return { count, total };
  }

  // Filters
  function applyFilters() {
    const cards = document.querySelectorAll(".product-card");
    let visibleCount = 0;
    const q = searchQuery.trim().toLowerCase();

    cards.forEach((card) => {
      const cat = card.dataset.category || "";
      const school = card.dataset.school || "";
      const usage = card.dataset.usage || "diario";
      const text = (card.dataset.search || "").toLowerCase();

      const matchCat = activeCategory === "todos" || cat === activeCategory;
      const matchSchool = activeSchool === "todos" || school === activeSchool;
      const matchUsage = activeUsage === "todos" || usage === activeUsage;
      const matchSearch = !q || text.includes(q);

      const show = matchCat && matchSchool && matchUsage && matchSearch;
      card.style.display = show ? "flex" : "none";
      if (show) visibleCount += 1;
    });

    const empty = document.getElementById("empty-state");
    if (empty) empty.style.display = visibleCount === 0 ? "block" : "none";

    const counter = document.getElementById("catalog-count");
    if (counter) {
      counter.textContent = `${visibleCount} ${visibleCount === 1 ? "prenda" : "prendas"}`;
    }
  }

  document.querySelectorAll("[data-filter-category]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document
        .querySelectorAll("[data-filter-category]")
        .forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeCategory = btn.dataset.filterCategory;
      applyFilters();
    });
  });

  document.querySelectorAll("[data-filter-school]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document
        .querySelectorAll("[data-filter-school]")
        .forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeSchool = btn.dataset.filterSchool;
      applyFilters();
    });
  });

  const usageSelect = document.getElementById("usage-filter");
  if (usageSelect) {
    usageSelect.addEventListener("change", () => {
      activeUsage = usageSelect.value;
      applyFilters();
    });
  }

  const searchInput = document.getElementById("search-filter");
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      searchQuery = searchInput.value;
      applyFilters();
    });
  }

  // Size selection on cards
  document.querySelectorAll(".product-card").forEach((card) => {
    const sizeBtns = card.querySelectorAll(".size-btn");
    const errEl = card.querySelector(".size-error");
    sizeBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        sizeBtns.forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        card.dataset.selectedSize = btn.dataset.size;
        if (errEl) errEl.classList.remove("visible");
      });
    });

    const addBtn = card.querySelector(".add-to-cart-btn");
    if (addBtn) {
      addBtn.addEventListener("click", () => {
        const size = card.dataset.selectedSize || "";
        if (!size) {
          if (errEl) errEl.classList.add("visible");
          return;
        }
        const id = card.dataset.id;
        const name = card.dataset.name;
        const school = card.dataset.school;
        const price = Number(card.dataset.price || 0);

        const existing = cart.find((it) => it.id === id && it.size === size);
        if (existing) {
          existing.quantity += 1;
        } else {
          cart.push({ id, name, school, size, price, quantity: 1 });
        }
        saveCart();
        renderCart();

        const original = addBtn.textContent;
        addBtn.textContent = "Agregado";
        setTimeout(() => {
          addBtn.textContent = original;
        }, 900);
      });
    }
  });

  // Cart UI
  const backdrop = document.getElementById("cart-backdrop");
  const openCartButtons = document.querySelectorAll("[data-open-cart]");
  const closeCartButton = document.getElementById("close-cart");

  function openCart() {
    if (!backdrop) return;
    renderCart();
    backdrop.classList.add("open");
    document.body.style.overflow = "hidden";
  }

  function closeCart() {
    if (!backdrop) return;
    backdrop.classList.remove("open");
    document.body.style.overflow = "";
  }

  openCartButtons.forEach((b) => b.addEventListener("click", openCart));
  if (closeCartButton) closeCartButton.addEventListener("click", closeCart);
  if (backdrop) {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeCart();
    });
  }

  function renderCart() {
    const { count, total } = getTotals();

    document.querySelectorAll(".cart-badge").forEach((el) => {
      el.textContent = String(count);
    });

    const floating = document.getElementById("floating-cart");
    if (floating) {
      floating.classList.toggle("visible", count > 0);
      const fi = document.getElementById("floating-cart-summary");
      const ft = document.getElementById("floating-cart-total");
      if (fi) fi.textContent = `${count} ${count === 1 ? "prenda" : "prendas"} en el pedido`;
      if (ft) ft.textContent = formatARS(total);
    }

    const totalEl = document.getElementById("cart-total");
    if (totalEl) totalEl.textContent = formatARS(total);

    const listEl = document.getElementById("cart-items");
    const submitBtn = document.getElementById("send-wa-btn");
    if (!listEl) return;

    if (cart.length === 0) {
      listEl.innerHTML = `<p style="color:var(--muted);margin:0;">Todavía no agregaste prendas. Elegí el talle en cualquier producto del catálogo y tocá <strong>Agregar</strong>.</p>`;
      if (submitBtn) submitBtn.disabled = true;
      return;
    }

    if (submitBtn) submitBtn.disabled = false;
    listEl.innerHTML = cart
      .map(
        (it, idx) => `
      <div class="cart-item">
        <div>
          <div class="cart-item-title">${escapeHtml(it.name)}</div>
          <div class="cart-item-meta">${escapeHtml(it.school || "")} · Talle ${escapeHtml(it.size)}</div>
          <div class="qty-controls">
            <button type="button" class="qty-btn" data-qty-dec="${idx}" aria-label="Quitar uno">-</button>
            <span>${it.quantity}</span>
            <button type="button" class="qty-btn" data-qty-inc="${idx}" aria-label="Sumar uno">+</button>
          </div>
        </div>
        <div style="text-align:right;display:flex;flex-direction:column;justify-content:space-between;">
          <strong>${formatARS(it.price * it.quantity)}</strong>
          <button type="button" class="cart-remove" data-remove="${idx}">Quitar</button>
        </div>
      </div>
    `
      )
      .join("");

    listEl.querySelectorAll("[data-qty-inc]").forEach((btn) => {
      btn.addEventListener("click", () => {
        cart[Number(btn.dataset.qtyInc)].quantity += 1;
        saveCart();
        renderCart();
      });
    });

    listEl.querySelectorAll("[data-qty-dec]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.qtyDec);
        if (cart[i].quantity > 1) {
          cart[i].quantity -= 1;
        } else {
          cart.splice(i, 1);
        }
        saveCart();
        renderCart();
      });
    });

    listEl.querySelectorAll("[data-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        cart.splice(Number(btn.dataset.remove), 1);
        saveCart();
        renderCart();
      });
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  const sendWaBtn = document.getElementById("send-wa-btn");
  if (sendWaBtn) {
    sendWaBtn.addEventListener("click", async () => {
      if (cart.length === 0) return;
      const payload = {
        items: cart,
        customer_name: (document.getElementById("cust-name")?.value || "").trim(),
        delivery_type: (document.getElementById("cust-delivery")?.value || "Retiro en Hurlingham").trim(),
        address: (document.getElementById("cust-address")?.value || "").trim(),
        notes: (document.getElementById("cust-notes")?.value || "").trim(),
      };
      sendWaBtn.disabled = true;
      const oldText = sendWaBtn.textContent;
      sendWaBtn.textContent = "Armando pedido...";

      try {
        const res = await fetch("/api/orders/whatsapp-link", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "No se pudo generar el enlace.");
        window.open(data.url, "_blank", "noopener,noreferrer");
      } catch (err) {
        alert(err.message || "Ocurrió un error al armar el mensaje de WhatsApp.");
      } finally {
        sendWaBtn.disabled = false;
        sendWaBtn.textContent = oldText;
      }
    });
  }

  // Size chart modal (per garment)
  const chartBackdrop = document.getElementById("size-chart-backdrop");
  const chartClose = document.getElementById("close-size-chart");
  const chartSubtitle = document.getElementById("size-chart-subtitle");
  const chartTable = document.getElementById("size-chart-table");

  function closeSizeChart() {
    if (!chartBackdrop) return;
    chartBackdrop.classList.remove("open");
    document.body.style.overflow = "";
  }

  document.querySelectorAll("[data-open-size-chart]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!chartBackdrop || !chartTable) return;
      try {
        const chart = JSON.parse(btn.dataset.sizeChart || "{}");
        const headers = chart.headers || [];
        const rows = chart.rows || [];
        if (chartSubtitle) chartSubtitle.textContent = btn.dataset.productName || "";
        const thead = `<thead><tr>${headers.map((h) => `<th>${escapeHtml(h)}</th>`).join("")}</tr></thead>`;
        const tbody = `<tbody>${rows
          .map(
            (r) =>
              `<tr>${r
                .map((cell, i) => `<td>${i === 0 ? `<strong>${escapeHtml(cell)}</strong>` : escapeHtml(cell)}</td>`)
                .join("")}</tr>`
          )
          .join("")}</tbody>`;
        chartTable.innerHTML = thead + tbody;
        chartBackdrop.classList.add("open");
        document.body.style.overflow = "hidden";
      } catch {
        // Ignore malformed chart payloads
      }
    });
  });

  if (chartClose) chartClose.addEventListener("click", closeSizeChart);
  if (chartBackdrop) {
    chartBackdrop.addEventListener("click", (e) => {
      if (e.target === chartBackdrop) closeSizeChart();
    });
  }

  applyFilters();
  renderCart();
})();
