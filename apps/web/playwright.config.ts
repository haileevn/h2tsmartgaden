import { defineConfig } from "@playwright/test";
export default defineConfig({testDir:"../../tests/e2e",fullyParallel:false,workers:1,timeout:30000,use:{baseURL:process.env.H2T_E2E_BASE_URL||"http://localhost:3300",screenshot:"only-on-failure",trace:"retain-on-failure"},reporter:[["list"],["json",{outputFile:"../../docs/verification/playwright-results.json"}]]});
