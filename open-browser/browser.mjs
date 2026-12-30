import { chromium } from "playwright";
import fs from "node:fs/promises";

const url = process.env.TARGET_URL || "https://www.mql5.com/en/market";
const state = process.env.STORAGE_STATE_BASE64;
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext(state ? { storageState: JSON.parse(Buffer.from(state, "base64").toString("utf8")) } : {});
const page = await context.newPage();
page.setDefaultTimeout(15000);
try {
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForTimeout(3000);
  await fs.mkdir("output", { recursive: true });
  await page.screenshot({ path: "output/page.png", fullPage: true });
  const report = {
    requestedUrl: url,
    finalUrl: page.url(),
    title: await page.title(),
    timestamp: new Date().toISOString(),
    loginStateProvided: Boolean(state),
    screenshot: "page.png"
  };
  await fs.writeFile("output/report.json", JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
} catch (error) {
  console.error("Browser run failed:", error.message);
  process.exitCode = 1;
} finally {
  await browser.close();
}
