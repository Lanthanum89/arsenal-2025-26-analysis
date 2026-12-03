// Copies the charts and the PDF report from the analysis into public/ before every dev or build run,
// so the site always shows what the notebooks last produced. public/figures and public/report.pdf are
// generated and gitignored.
import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const site = join(dirname(fileURLToPath(import.meta.url)), "..");
const repo = join(site, "..");
const pub = join(site, "public");

const figures = join(repo, "figures");
if (!existsSync(figures)) throw new Error(`No figures folder at ${figures}: run the notebooks first`);
rmSync(join(pub, "figures"), { recursive: true, force: true });
mkdirSync(pub, { recursive: true });
cpSync(figures, join(pub, "figures"), { recursive: true });

const pdf = join(repo, "report", "Arsenal_2025-26_season_report.pdf");
if (!existsSync(pdf)) throw new Error(`No report PDF at ${pdf}: run report/build_pdf.ps1`);
cpSync(pdf, join(pub, "report.pdf"));

const live = join(site, "src", "data", "live.json");
if (!existsSync(live)) throw new Error(`No ${live}: run notebooks/live_2026_27.ipynb`);
console.log("Copied figures and report into public/");
