// Writes dist/sitemap.xml and points robots.txt at it when VITE_SITE_URL is set (a sitemap needs absolute URLs).
import { appendFileSync, existsSync, writeFileSync } from "node:fs";

const site = (process.env.VITE_SITE_URL ?? "").replace(/\/$/, "");
if (!site) {
  console.log("sitemap: VITE_SITE_URL not set, skipping");
  process.exit(0);
}
const pages = ["/", "/features", "/templates", "/examples", "/pricing", "/about", "/privacy", "/terms"];
const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${pages
  .map((p) => `  <url><loc>${site}${p}</loc></url>`)
  .join("\n")}\n</urlset>\n`;
writeFileSync("dist/sitemap.xml", xml);
if (existsSync("dist/robots.txt")) appendFileSync("dist/robots.txt", `\nSitemap: ${site}/sitemap.xml\n`);
console.log(`sitemap: wrote ${pages.length} URLs for ${site}`);
