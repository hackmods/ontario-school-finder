const { test, expect } = require("@playwright/test");

const route = "/postsecondary/costs/";
const fields = ["tuition", "fees", "supplies", "other", "housing", "food", "transport", "monthly", "grants", "support", "loans"];
const widths = [375, 768, 1280, 1920, 2560];
const dash = /^[—–-]$/;

for (const [prefix, locale, partial] of [["", "en-CA", /partial/i], ["/fr", "fr-CA", /partiel/i]]) {
  const money = (amount) => new Intl.NumberFormat(locale, { style: "currency", currency: "CAD" }).format(amount);

  test(`budget arithmetic and missing amounts (${locale})`, async ({ page }) => {
    await page.goto(prefix + route);
    const months = page.locator("#months");
    const total = page.locator("#home-total");
    const net = page.locator("#home-net");
    const balance = page.locator("#home-balance");
    const status = page.locator("#home-status");
    const difference = page.locator("#difference");
    await expect(months).toHaveValue("8");
    expect(await months.locator("option").evaluateAll((options) => options.map((option) => option.value)))
      .toEqual(Array.from({ length: 12 }, (_, i) => String(i + 1)));
    for (const output of [total, net, balance, page.locator("#away-total")]) {
      await expect(output).toHaveText(dash);
    }

    await page.locator("#home-tuition").fill("1234.56");
    await expect(total).toHaveText(money(1234.56));
    await expect(status).toContainText(partial);
    await expect(difference).toContainText(locale === "fr-CA" ? "Remplissez" : "Complete");

    const home = ["1234.56", "200", "100", "25", "400", "50", "25", "10", "500", "250", "1000"];
    for (const [i, field] of fields.entries()) {
      await page.locator(`#home-${field}`).fill(prefix ? home[i].replace(".", ",") : home[i]);
      await page.locator(`#away-${field}`).fill(field === "tuition" ? "6000" : "0");
    }
    await expect(total).toHaveText(money(5439.56));
    await expect(net).toHaveText(money(4939.56));
    await expect(balance).toHaveText(money(3689.56));
    await expect(page.locator("#away-total")).toHaveText(money(6000));
    await expect(status).not.toContainText(partial);
    await expect(page.locator("#away-status")).not.toContainText(partial);
    await expect(difference).toContainText(prefix ? "Vivre ailleurs" : "Living away");
    await expect(difference).toContainText(money(560.44));

    await page.locator("#away-tuition").fill("5434");
    await expect(difference).toContainText(prefix ? "Vivre à la maison" : "Living at home");
    await expect(difference).toContainText(money(5.56));
    await page.locator("#away-tuition").fill(prefix ? "5439,56" : "5439.56");
    await expect(difference).toContainText(prefix ? "les mêmes" : "the same");
    await months.selectOption("2");
    await expect(total).toHaveText(money(2529.56));
    await expect(net).toHaveText(money(2029.56));
    await expect(balance).toHaveText(money(779.56));

    const loan = page.locator("#home-loans");
    await loan.fill("-1");
    await expect(loan).toHaveAttribute("aria-invalid", "true");
    await loan.fill("0");
    await expect(loan).not.toHaveAttribute("aria-invalid", "true");
    await expect(balance).toHaveText(money(1779.56));
    await loan.fill("");
    await expect(status).toContainText(partial);
    await expect(difference).toContainText(locale === "fr-CA" ? "Remplissez" : "Complete");

    await page.locator("#clear-budget").click();
    for (const side of ["home", "away"]) {
      for (const field of fields) await expect(page.locator(`#${side}-${field}`)).toHaveValue("");
    }
    await expect(total).toHaveText(dash);
  });

  test(`budget columns fit and stay aligned (${locale})`, async ({ page }) => {
    await page.goto(prefix + route);
    await page.evaluate(() => document.fonts.ready);
    await page.locator("#home-tuition").fill("1234.56");
    await page.locator("#away-tuition").fill("2345.67");
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      const problems = await page.evaluate((fields) => {
        const errors = [];
        const root = document.documentElement;
        if (root.scrollWidth > root.clientWidth + 1) errors.push("horizontal page overflow");
        const boxes = (side) => fields.map((field) =>
          document.getElementById(`${side}-${field}`).getBoundingClientRect());
        const home = boxes("home");
        const away = boxes("away");
        const sideBySide = home[0].right <= away[0].left + 1;
        for (const column of [home, away]) {
          for (const [index, box] of column.entries()) {
            if (box.width <= 0 || box.left < -1 || box.right > root.clientWidth + 1)
              errors.push(`${fields[index]} outside viewport`);
            if (Math.abs(box.left - column[0].left) > 1 || Math.abs(box.right - column[0].right) > 1)
              errors.push(`${fields[index]} misaligned in column`);
          }
        }
        if (sideBySide) {
          for (const [index, box] of home.entries()) {
            if (Math.abs(box.top - away[index].top) > 1) errors.push(`${fields[index]} misaligned across columns`);
          }
        }
        for (const column of [2, 3]) {
          const cells = Array.from(document.querySelectorAll(`#estimate [role="row"] > :nth-child(${column})`));
          const edge = cells[0].getBoundingClientRect().right;
          if (cells.some(cell => Math.abs(cell.getBoundingClientRect().right - edge) > 1)) errors.push("misaligned estimate");
        }
        return errors;
      }, fields);
      expect(problems, `budget layout at ${width}px`).toEqual([]);
      if (width === (prefix ? 375 : 1280)) {
        await page.locator(".budget-layout").screenshot({ path: `evidence/budget-${width}.png` });
      }
    }
    await page.setViewportSize({ width: 720, height: 960 });
    await page.emulateMedia({ media: "print" });
    await expect(page.locator("#estimate")).toBeVisible();
    await expect(page.locator("#clear-budget")).toBeHidden();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  });
}

test("budget inputs are neither transmitted nor saved and a refresh clears them", async ({ page, context }) => {
  await page.goto(route);
  const before = await context.storageState({ indexedDB: true });
  const sessionBefore = await page.evaluate(() => Object.entries(sessionStorage));
  const requests = [];
  const amount = "432198.76";
  page.on("request", (request) => requests.push(request));

  await page.locator("#home-tuition").fill(amount);
  await page.locator("#away-loans").fill("225.55");
  await page.locator("#months").selectOption("4");
  await page.locator("#home-tuition").press("Enter");
  await expect(page.locator("#home-total")).toHaveText("$432,198.76");
  await expect(page).toHaveURL(/\/postsecondary\/costs\/$/);
  expect(await context.storageState({ indexedDB: true })).toEqual(before);
  expect(await page.evaluate(() => Object.entries(sessionStorage))).toEqual(sessionBefore);

  const submissions = () => requests.filter((request) =>
    !["GET", "HEAD"].includes(request.method()) || request.url().includes(amount) || request.postData()?.includes(amount));
  expect(submissions().map((request) => [request.method(), request.url()])).toEqual([]);

  await page.reload();
  await expect(page.locator("#home-tuition")).toHaveValue("");
  await expect(page.locator("#away-loans")).toHaveValue("");
  await expect(page.locator("#months")).toHaveValue("8");
  await expect(page.locator("#home-total")).toHaveText(dash);
  expect(submissions().map((request) => [request.method(), request.url()])).toEqual([]);
});

test("institution handoff, localized values and invalid amounts", async ({ page }) => {
  await page.goto("/fr/college/niagara-college/");
  await page.locator('#costs a[href*="/postsecondary/costs/"]').click();
  await expect(page.locator("#fee-school")).toHaveValue("niagara-college");
  await expect(page.locator("[data-fees]:visible")).toHaveCount(1);
  await expect(page.locator('[data-fees]:visible a[href^="https://"]').first()).toBeVisible();
  await page.locator("#home-fees").fill("1 024,10");
  await page.locator("#home-housing").fill("0,03");
  await expect(page.locator("#home-total")).toContainText("1 024,34");
  await page.locator("#home-loans").fill("2000");
  await expect(page.locator("#home-balance")).toContainText("-975,66");
  for (const value of ["1e2", "1,234", "12xyz", "1 20", "1234567890"]) {
    await page.locator("#away-fees").fill(value);
    await expect(page.locator("#away-fees")).toHaveAttribute("aria-invalid", "true");
    await expect(page.locator("#away-total")).toHaveText(dash);
    await expect(page.locator("#home-total")).toContainText("1 024,34");
  }
  await page.goto(route + "?institution=unknown&home-tuition=987");
  await expect(page.locator("#fee-school")).toHaveValue("");
  await expect(page.locator("#home-tuition")).toHaveValue("");
  await page.locator("#home-tuition").fill("5,123.60");
  await expect(page.locator("#home-total")).toHaveText("$5,123.60");
});

test("fee directory and grant links are available without scripts", async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false });
  for (const prefix of ["", "/fr"]) {
    await page.goto(prefix + route);
    await expect(page.locator("[data-budget]")).toBeHidden();
    await expect(page.locator(`#fee-links a[href="${prefix}/colleges-universities/"]`)).toBeVisible();
    for (const path of prefix ? ["rafeo-regime", "apprendre-et-rester", "bourses-prets"] : ["osap-ontario", "learn-and-stay", "grants-loans"]) {
      await expect(page.locator(`#fee-links a[href*="${path}"]`)).toBeVisible();
    }
  }
  await page.close();
});
