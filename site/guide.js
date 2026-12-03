const scenes = [
  ["Shogun · Handoff", "Reviewed plan", "Export the monthly report",
    "Shogun has reviewed two stages. The first adds a CSV writer. The second connects it to the report command.",
    "/niten .shogun/plans/monthly-report/plan.md", "Niten captures the existing working files so earlier edits stay separate from this delivery."],
  ["Opus · Stage one", "Ready for review", "Implement the CSV writer",
    "Opus adds the writer and tests ordinary rows. Astra receives the stage patch, the acceptance criteria and the test results.",
    "write_row([\u0022Paris\u0022, \u002212\u0022])  →  Paris,12", "A passing happy-path test is one piece of evidence. Astra can inspect the code and try other inputs."],
  ["Astra & Opus · Stage one", "Revised and approved", "A comma changes the result",
    "Astra finds a required case that breaks the output. Opus switches to the standard CSV encoder and adds a round-trip test.",
    'Input:   ["Paris, France", "12"]\nCSV row: "Paris, France",12', "Astra reviews the corrected stage against its starting point. Approval opens the second stage."],
  ["Opus & Astra · Stage two", "Stage approved", "Connect the report command",
    "Opus wires the writer to the command. Astra reviews the new stage patch and verifies that the output path receives a readable file.",
    "report export --month 2026-03 --format csv", "The reviewer can revisit the first stage and its evidence while checking the new integration."],
  ["Astra · Final review", "Delivery approved", "Read the exported report",
    "Astra inspects the full change from the original baseline. The end-to-end check exports a sample report and reads it back, including quoted cells.",
    "Export → parse as CSV → compare every source row", "If the combined result misses a requirement, Opus fixes it and requests another final review."]
];
const buttons = [...document.querySelectorAll("[data-scene]")];
const fields = ["role", "state", "title", "description", "sample", "outcome"];
for (const button of buttons) {
  button.addEventListener("click", () => {
    const scene = scenes[Number(button.dataset.scene)];
    for (const other of buttons) other.setAttribute("aria-pressed", String(other === button));
    fields.forEach((id, i) => { document.getElementById(id).textContent = scene[i]; });
  });
}
const copy = document.getElementById("copy");
copy.addEventListener("click", async () => {
  const commands = document.getElementById("commands");
  try {
    await navigator.clipboard.writeText(commands.textContent);
    copy.textContent = "Copied";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(commands);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    copy.textContent = "Selected";
  }
});
