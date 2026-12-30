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
  await page.waitForLoadState("networkidle", { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(2000);
  await fs.mkdir("output", { recursive: true });
  await page.screenshot({ path: "output/page.png", fullPage: true });

  const inspection = await page.evaluate(() => {
    const clean = (value) => (value || "").replace(/\\s+/g, " ").trim().slice(0, 180);
    return {
      forms: [...document.forms].map((form, index) => ({
        index, action: form.action, method: form.method,
        fields: [...form.querySelectorAll("input,textarea,select,button")].map((el) => ({
          tag: el.tagName.toLowerCase(), type: el.type || "", name: el.name || "",
          id: el.id || "", placeholder: clean(el.getAttribute("placeholder")),
          ariaLabel: clean(el.getAttribute("aria-label")),
          text: clean(el.innerText || el.value || ""),
          required: Boolean(el.required), disabled: Boolean(el.disabled)
        }))
      })),
      inputs: [...document.querySelectorAll("input,textarea,select")].slice(0, 100).map((el) => ({
        tag: el.tagName.toLowerCase(), type: el.type || "", name: el.name || "",
        id: el.id || "", placeholder: clean(el.getAttribute("placeholder")),
        ariaLabel: clean(el.getAttribute("aria-label")), required: Boolean(el.required)
      })),
      buttons: [...document.querySelectorAll("button,[role=button],input[type=submit]")].slice(0, 100).map((el) => clean(el.innerText || el.value || el.getAttribute("aria-label"))).filter(Boolean),
      pageText: clean(document.body.innerText).slice(0, 3000)
    };
  });

  const report = {
    requestedUrl: url,
    finalUrl: page.url(),
    title: await page.title(),
    timestamp: new Date().toISOString(),
    loginStateProvided: Boolean(state),
    screenshot: "page.png",
    inspection
  };
  await fs.writeFile("output/report.json", JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ finalUrl: report.finalUrl, title: report.title, loginStateProvided: report.loginStateProvided, formCount: inspection.forms.length, inputCount: inspection.inputs.length, buttons: inspection.buttons }, null, 2));
} catch (error) {
  console.error("Browser run failed:", error.message);
  process.exitCode = 1;
} finally {
  await browser.close();
}
