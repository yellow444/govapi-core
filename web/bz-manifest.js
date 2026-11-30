"use strict";

(() => {
  const input = document.getElementById("bz-manifest-file");
  const result = document.getElementById("bz-manifest-result");
  const {children, one, field, calendarDay, read} = globalThis.govapiManifestXml;

  function integer(node, tag) {
    return BigInt(field(node, tag, /^[0-9]{1,18}$/));
  }

  // A Belize N18 includes the decimal point within the 18-character width.
  // Scale decimal values to 18 places so that package and mass comparisons are exact.
  function quantity(node, tag) {
    const value = field(node, tag, /^(?=.{1,18}$)[0-9]+(?:\.[0-9]+)?$/);
    const [whole, fraction = ""] = value.split(".");
    return BigInt(whole + fraction.padEnd(18, "0"));
  }

  function check(doc) {
    const root = doc.documentElement;
    const summary = one(root, "General_segment");
    const bills = children(root, "Bol_segment");
    if (doc.getElementsByTagName("General_segment").length !== 1 ||
        doc.getElementsByTagName("Bol_segment").length !== bills.length || !bills.length)
      throw new Error("Choose one manifest with its bills directly under the same document root.");

    const id = one(summary, "General_segment_id");
    field(id, "Customs_office_code", /^[A-Za-z0-9]{1,5}$/);
    field(id, "Voyage_number", /^[\x20-\x7e]{1,17}$/);
    calendarDay(id, "Date_of_departure");

    const totals = one(summary, "Totals_segment");
    if (integer(totals, "Total_number_of_bols") !== BigInt(bills.length))
      throw new Error("The declared number of bills differs from the number of bill segments.");
    let packages = 0n, containers = 0n, mass = 0n;
    const references = new Set(), lines = new Set();
    for (const bill of bills) {
      const billId = one(bill, "Bol_id");
      const reference = field(billId, "Bol_reference", /^[\x20-\x7e]{1,17}$/);
      const line = integer(billId, "Line_number");
      if (references.has(reference) || lines.has(line))
        throw new Error("The selected manifest contains a repeated bill reference or line number.");
      references.add(reference);
      lines.add(line);
      field(billId, "Bol_nature", /^(22|23|24|28)$/);
      field(billId, "Bol_type_code", /^[A-Za-z0-9]{1,3}$/);
      const goods = one(bill, "Goods_segment");
      packages += quantity(goods, "Number_of_packages");
      containers += integer(goods, "Num_of_ctnr_for_this_bol");
      mass += quantity(goods, "Gross_mass");
    }
    if (quantity(totals, "Total_number_of_packages") !== packages ||
        integer(totals, "Total_number_of_containers") !== containers ||
        quantity(totals, "Total_gross_mass") !== mass)
      throw new Error("Reconcile the manifest totals with the packages, containers and gross mass of its bills.");
    return bills.length;
  }

  document.getElementById("bz-manifest-form").addEventListener("submit", async event => {
    event.preventDefault();
    const file = input.files[0];
    if (!file) return;
    let message;
    try {
      const count = check(await read(file));
      message = "Local preflight passed for " + count + (count === 1 ? " bill" : " bills") +
                ". The checked identifiers and totals agree. Customs registration remains unverified.";
    } catch (error) {
      message = error instanceof TypeError ? "Choose UTF-8 encoded XML." : error.message;
    }
    if (input.files[0] === file) result.textContent = message;
  });
  input.addEventListener("change", () => { result.textContent = ""; });
})();
