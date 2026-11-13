// Requires: npm install --no-save playwright && npx playwright install chromium
// Start uvicorn separately with DEMO_PASSWORD configured; set the same env here.
import { chromium } from 'playwright';
import { mkdir } from 'node:fs/promises';
if(!process.env.DEMO_PASSWORD) throw new Error('Set DEMO_PASSWORD to the running portal password');
const url=process.env.PORTAL_URL||'http://127.0.0.1:8000';
await mkdir('reports/browser',{recursive:true});
const browser=await chromium.launch();
const context=await browser.newContext({viewport:{width:1440,height:1000},recordVideo:{dir:'reports/browser',size:{width:1440,height:1000}}});
const page=await context.newPage(), errors=[];
page.on('pageerror',error=>errors.push(error.message));
async function signIn(role){await page.goto(url);await page.locator('#account').selectOption(role);await page.locator('#password').fill(process.env.DEMO_PASSWORD);await page.locator('#login-form button').click();await page.locator('#workspace').waitFor({state:'visible'});}
async function show(view){await page.locator(`nav [data-view="${view}"]`).click();await page.locator(`#${view}`).waitFor({state:'visible'});await page.waitForTimeout(900);}
try{
  await signIn('manager');await page.locator('#kpis .metric').first().waitFor();
  await page.screenshot({path:'reports/browser/desktop.png',fullPage:true});
  for(const view of ['requests','inventory','suppliers','procurement','movements','reports'])await show(view);
  // Inspect real forms without committing fictitious operations during recording.
  await page.keyboard.press('Escape');await show('procurement');await page.locator('#new-po').click();await page.locator('#operation-dialog').waitFor({state:'visible'});await page.waitForTimeout(800);await page.keyboard.press('Escape');
  await page.setViewportSize({width:390,height:844});await show('requests');await page.screenshot({path:'reports/browser/mobile.png',fullPage:true});
  const width=await page.evaluate(()=>({page:document.documentElement.scrollWidth,viewport:innerWidth}));if(width.page>width.viewport+2)throw new Error(`Page overflows mobile viewport: ${JSON.stringify(width)}`);
  await page.setViewportSize({width:1440,height:1000});await page.locator('#logout').click();await page.locator('#login').waitFor({state:'visible'});
  await signIn('customer');await show('requests');await page.locator('#new-request').click();await page.waitForTimeout(800);await page.keyboard.press('Escape');
  if(await page.locator('nav [data-view="procurement"]').isVisible())throw new Error('Customer procurement navigation should be hidden');
  await page.locator('#logout').click();await page.locator('#login').waitFor({state:'visible'});
  await signIn('supplier');await show('procurement');
  if(await page.locator('#new-po').isVisible())throw new Error('Supplier cannot create purchase orders');
  if(errors.length)throw new Error(errors.join('\n'));
}finally{await context.close();await browser.close();}
console.log('Browser checks passed; screenshots and WebM demo are in reports/browser/.');
