// Capture a completed replay. Optional arguments are UTC epoch milliseconds.
const { chromium } = require("playwright");
const fs = require("node:fs");

async function replayRange() {
  if (process.argv[2] && process.argv[3]) {
    return [Number(process.argv[2]), Number(process.argv[3])];
  }
  const query = encodeURIComponent("elec_predictions_total{policy='static'}[2h]");
  const response = await fetch("http://127.0.0.1:9090/api/v1/query?query=" + query);
  const samples = (await response.json()).data.result[0]?.values;
  if (!samples || Number(samples.at(-1)[1]) < 336) {
    throw Error("No complete monitoring window in the past two hours");
  }
  const finalCount = samples.at(-1)[1];
  const end = samples.findLastIndex(sample => sample[1] !== finalCount);
  if (end < 0) throw Error("Supply an explicit time range for an older replay");
  const start = samples.findLastIndex((sample, i) => i <= end && Number(sample[1]) === 0);
  return [
    Math.floor((samples[Math.max(start, 0)][0] - 2) * 1000),
    Math.ceil((samples[end + 1][0] + 4) * 1000),
  ];
}

async function capture() {
  const [from, to] = await replayRange();
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || "msedge" });
  try {
    const page = await browser.newPage();
    const prefix = process.env.CAPTURE_PREFIX || "grafana-";
    fs.mkdirSync("results/figures", { recursive: true });
    for (const uid of ["live", "ops", "cost"]) {
      await page.setViewportSize({ width: 1660, height: uid === "live" ? 1610 : 1000 });
      const url = "http://127.0.0.1:3000/d/" + uid + "/elec2";
      await page.goto(url + "?orgId=1&from=" + from + "&to=" + to + "&kiosk&theme=dark");
      await page.locator("canvas").first().waitFor({ timeout: 60000 });
      await page.waitForTimeout(5500);
      console.log(uid, from, to, (await page.locator("body").innerText()).slice(0, 650));
      await page.screenshot({ path: "results/figures/" + prefix + uid + ".png" });
    }
  } finally {
    await browser.close();
  }
}

capture().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
