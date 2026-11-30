"use strict";

(() => {
  const {children, one, field, calendarDay, read} = globalThis.govapiManifestXml;
  const manifestInput = document.getElementById("ag-manifest-file");
  const degroupageInput = document.getElementById("ag-degroupage-file");
  const result = document.getElementById("ag-degroupage-result");
  const reference = /^[\x20-\x7e]{1,17}$/;

  function documentParts(doc, type, header) {
    const root = doc.documentElement;
    if (root.tagName !== type || root.namespaceURI)
      throw new Error("Expected " + type + " for the selected file.");
    const id = one(root, header);
    const bills = children(root, "Bol_segment");
    if (doc.getElementsByTagName(header).length !== 1 || !bills.length ||
        doc.getElementsByTagName("Bol_segment").length !== bills.length)
      throw new Error("Choose one " + type + " with its bills directly under the root.");
    return {id, bills};
  }

  function check(manifest, degroupage) {
    const original = documentParts(manifest, "Awmds", "General_segment");
    const houses = documentParts(degroupage, "Awbolds", "Master_bol");
    const voyage = one(original.id, "General_segment_id");
    const master = houses.id;
    if (field(voyage, "Customs_office_code", /^[A-Za-z0-9]{1,5}$/) !==
        field(master, "Customs_office_code", /^[A-Za-z0-9]{1,5}$/) ||
        field(voyage, "Voyage_number", reference) !== field(master, "Voyage_number", reference) ||
        calendarDay(voyage, "Date_of_departure") !== calendarDay(master, "Date_of_departure"))
      throw new Error("The customs office, voyage and departure date must match in both files.");

    const masterRef = field(master, "Reference_number", reference);
    const matches = original.bills.filter(bill => field(one(bill, "Bol_id"), "Bol_reference", reference) === masterRef);
    if (matches.length !== 1) throw new Error("The source manifest must contain exactly one bill for the master reference.");
    const references = new Set();
    const lines = new Set();
    for (const bill of houses.bills) {
      const id = one(bill, "Bol_id");
      const billRef = field(id, "Bol_reference", reference);
      const line = BigInt(field(id, "Line_number", /^[0-9]{1,18}$/));
      if (references.has(billRef) || lines.has(line))
        throw new Error("The selected degroupage contains a repeated house reference or line number.");
      references.add(billRef);
      lines.add(line);
      field(id, "Bol_nature", /^(22|23|24|28)$/);
      field(id, "Bol_type_code", /^[A-Za-z0-9]{1,3}$/);
      if (children(id, "Master_bol_ref_number").length && field(id, "Master_bol_ref_number", reference) !== masterRef)
        throw new Error("A house bill points to a different master bill.");
    }
    return houses.bills.length;
  }

  document.getElementById("ag-degroupage-form").addEventListener("submit", async event => {
    event.preventDefault();
    const original = manifestInput.files[0];
    const degroupage = degroupageInput.files[0];
    if (!original || !degroupage) return;
    let message;
    try {
      const [manifestDoc, houseDoc] = await Promise.all([read(original), read(degroupage)]);
      const count = check(manifestDoc, houseDoc);
      message = "Local match for one master bill and " + count + (count === 1 ? " house bill." : " house bills.") +
                " Verify the stored or registered manifest in ASYCUDA.";
    } catch (error) {
      message = error instanceof TypeError ? "Choose UTF-8 encoded XML." : error.message;
    }
    if (manifestInput.files[0] === original && degroupageInput.files[0] === degroupage) result.textContent = message;
  });
  for (const input of [manifestInput, degroupageInput]) input.addEventListener("change", () => { result.textContent = ""; });
})();
