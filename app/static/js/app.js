const statusBox = document.getElementById("status");
const productsBox = document.getElementById("products");

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
}
function renderProducts(products) {
  if (!products.length) {
    productsBox.innerHTML = '<div class="empty">No products yet. Load demo data or add a product source.</div>';
    return;
  }
  productsBox.innerHTML = products.map(p => `
    <article class="product-card">
      <div class="product-head"><div><h3>${escapeHtml(p.name)}</h3><span>${p.offers_count} offers recorded</span></div>
      <strong>${p.best_price == null ? "No price" : `${escapeHtml(p.currency)} ${Number(p.best_price).toFixed(2)}`}</strong></div>
      ${p.offers.map(o => `<div class="offer"><span>${escapeHtml(o.source_domain)}</span><span>${escapeHtml(o.currency)} ${Number(o.price).toFixed(2)}</span>
      <a href="${escapeHtml(o.source_url)}" target="_blank" rel="noopener noreferrer">Visit store</a></div>`).join("")}
    </article>`).join("");
}
async function loadProducts() {
  const response = await fetch("/api/products");
  if (!response.ok) throw new Error("Could not load products.");
  renderProducts(await response.json());
}
document.getElementById("addForm").addEventListener("submit", async event => {
  event.preventDefault(); statusBox.classList.remove("error"); statusBox.textContent = "Fetching product page…";
  const payload = {name: document.getElementById("productName").value, url: document.getElementById("productUrl").value};
  try {
    const response = await fetch("/api/products", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Unable to add product.");
    statusBox.textContent = `${data.message} ${data.currency} ${Number(data.price).toFixed(2)} from ${data.source_domain}.`;
    event.target.reset(); await loadProducts();
  } catch (error) { statusBox.classList.add("error"); statusBox.textContent = error.message; }
});
document.getElementById("demoBtn").addEventListener("click", async () => {
  statusBox.classList.remove("error"); statusBox.textContent = "Loading demo data…";
  try { const r = await fetch("/api/demo",{method:"POST"}); const d = await r.json(); statusBox.textContent = d.message; await loadProducts(); }
  catch(e) { statusBox.classList.add("error"); statusBox.textContent = e.message; }
});
document.getElementById("refreshAll").addEventListener("click", () => loadProducts().catch(e => {statusBox.textContent=e.message;}));
