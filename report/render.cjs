const { chromium } = require("playwright");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
(async () => {
  const browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || "msedge"});
  try {
    const page=await browser.newPage();
    await page.emulateMedia({media:"print"});
    await page.goto(pathToFileURL(path.resolve(__dirname,"M2.html")).href);
    const gaps = await page.locator("footer").evaluateAll(fs=>fs.map(f=>f.getBoundingClientRect().top-f.previousElementSibling.getBoundingClientRect().bottom));
    console.log("Space before footers",gaps);
    if(Math.min(...gaps)<5)throw Error("Report overflow");
    await page.pdf({path:path.join(__dirname,"M2.pdf"),preferCSSPageSize:true,printBackground:true});
  } finally {await browser.close()}
})();
