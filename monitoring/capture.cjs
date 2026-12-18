// Capture a completed replay from the provisioned dashboards.
const {chromium} = require("playwright");
const fs = require("node:fs");
(async () => {
  const browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL || "msedge"});
  try {
    const page=await browser.newPage({viewport:{width:1660,height:1510}});
    const response=await fetch("http://127.0.0.1:9090/api/v1/query?query="+encodeURIComponent("elec_predictions_total{policy='static'}[2h]"));
    const samples=(await response.json()).data.result[0].values;
    const last=samples.at(-1);
    if(+last[1]<336) throw Error("No completed monitoring window");
    let j=samples.findLastIndex(s=>s[1]!==last[1]);
    let i=samples.findLastIndex((s,k)=>k<=j && +s[1]===0);
    const from=Number(process.argv[2]) || (samples[Math.max(i,0)][0]-2)*1000;
    const to=Number(process.argv[3]) || (samples[j+1][0]+4)*1000;
    fs.mkdirSync("results/figures",{recursive:true});
    for(const uid of ["live","ops","cost"]){
      await page.setViewportSize({width:1660,height:uid==="live"?1610:1000});
      await page.goto("http://127.0.0.1:3000/d/"+uid+"/elec2?orgId=1&from="+Math.floor(from)+"&to="+Math.ceil(to)+"&kiosk&theme=dark");
      await page.locator("canvas").first().waitFor({timeout:60000});
      await page.waitForTimeout(5500);
      console.log(uid,from,to,(await page.locator("body").innerText()).slice(0,650));
      await page.screenshot({path:"results/figures/"+(process.env.CAPTURE_PREFIX || "grafana-")+uid+".png"});
    }
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});


