const analyzeBtn = document.getElementById("analyzeBtn");
const userInput = document.getElementById("userInput");
const resultContainer = document.getElementById("resultContainer");
const charCount = document.getElementById("charCount");

userInput.addEventListener("input", () => {
  charCount.textContent = `${userInput.value.length}/10,000`;
});

analyzeBtn.addEventListener("click", async () => {
  const text = userInput.value.trim();
  if (!text) {
    resultContainer.innerHTML = "<p>Please enter some text first.</p>";
    return;
  }

  resultContainer.innerHTML = "<p>⏳ Analyzing...</p>";

  const res = await fetch("http://127.0.0.1:8000/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });

  const data = await res.json();
  if (data.error) {
    resultContainer.innerHTML = `<p style="color:red;">${data.error}</p>`;
    return;
  }

  resultContainer.innerHTML = `
    <h3>Creativity Analysis</h3>
    <p>🧠 <b>Human-likeness</b> → Original: ${data.human_score} | AI: ${data.ai_score}</p>
    <p><b>Creativity Score:</b> ${data.creativity_score}/100</p>
    <p><b>Model A (Predictive):</b> ${data.model_a}</p>
    <p><b>Model B (Creative):</b> ${data.model_b}</p>
    <p><b>Model C (Analysis):</b> ${data.model_c}</p>
    <p style="margin-top:1rem;color:#16a34a;font-weight:bold;">Break the Loop.</p>
  `;
});
