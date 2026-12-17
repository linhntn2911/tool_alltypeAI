document.getElementById("connectBtn").addEventListener("click", async () => {
  const statusEl = document.getElementById("status");
  const label = document.getElementById("label").value.trim() || "Muse Account";
  const server = document.getElementById("server").value.trim().replace(/\/$/, "");
  statusEl.textContent = "Đang lấy cookie...";
  try {
    const cookies = await chrome.cookies.getAll({ domain: "muse.ai" });
    if (!cookies.length) {
      statusEl.textContent = "Không tìm thấy cookie của muse.ai. Hãy đăng nhập trước.";
      return;
    }
    const resp = await fetch(`${server}/studio/api/cookie-connect`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ label, cookies })
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    statusEl.textContent = `Đã kết nối ${cookies.length} cookies thành công!`;
  } catch (err) {
    statusEl.textContent = `Lỗi: ${err.message}`;
  }
});
