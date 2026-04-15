const tickerInput = document.getElementById("tickerInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const alertBox = document.getElementById("alertBox");
const resultBox = document.getElementById("resultBox");

function showAlert(message, type) {
  alertBox.style.display = "block";
  alertBox.className = "alert " + type;
  alertBox.textContent = message;
}

function clearAlert() {
  alertBox.style.display = "none";
  alertBox.className = "alert";
  alertBox.textContent = "";
}

function renderResult(data) {
  resultBox.style.display = "block";
  resultBox.innerHTML = `
    <div class="summary">
      <div class="summary-main">
        <h2>${data.ticker}</h2>
        <div class="trend">${data.result.signal}</div>
        <div class="confidence">Score: ${data.result.score}/4</div>
      </div>
    </div>
    <p><strong>Close:</strong> ${data.result.latest_close.toFixed(2)}</p>
    <p><strong>RSI:</strong> ${data.result.rsi.toFixed(2)}</p>
    <p><strong>MACD:</strong> ${data.result.macd.toFixed(4)}</p>
  `;
}

async function analyzeTicker() {
  const ticker = tickerInput.value.trim();
  if (!ticker) {
    showAlert("Please enter a ticker.", "error");
    return;
  }

  clearAlert();
  resultBox.style.display = "none";
  showAlert("Analyzing...", "loading");

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ticker, period: "1y" })
    });

    const data = await res.json();
    if (!res.ok || data.error) {
      throw new Error(data.error || "Analysis failed.");
    }

    clearAlert();
    renderResult(data);
  } catch (err) {
    showAlert(err.message, "error");
  }
}

analyzeBtn.addEventListener("click", analyzeTicker);
tickerInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") analyzeTicker();
});
