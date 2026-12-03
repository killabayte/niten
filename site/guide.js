const scenes = [
  ["Shogun · Handoff", "Reviewed plan", "Export the monthly report",
    "The reviewed plan has two stages. First, add a CSV writer. Then connect it to the report command.",
    "/niten .shogun/plans/monthly-report/plan.md", "Niten records the current files. Astra can then see which changes belong to this run."],
  ["Opus · Stage one", "Ready for review", "Implement the CSV writer",
    "Opus adds the CSV writer and tests a row with two fields. Astra checks the code changes and test results against the plan.",
    "write_row([\u0022Paris\u0022, \u002212\u0022])  →  Paris,12", "The test passes for Paris. Astra tries a city name that contains a comma."],
  ["Astra & Opus · Stage one", "Revised and approved", "Keep the city name in one field",
    "The writer splits “Paris, France” into two fields. Opus uses the standard CSV encoder. A new test reads the row back.",
    'Input:   ["Paris, France", "12"]\nCSV row: "Paris, France",12', "Astra checks that the reader gets one city name. After approval, Opus starts the second stage."],
  ["Opus & Astra · Stage two", "Stage approved", "Connect the report command",
    "Opus adds the CSV writer to the report command. Astra checks that the command writes a readable file at the requested path.",
    "report export --month 2026-03 --format csv", "This review covers the changes since stage one. Astra can also read the earlier review."],
  ["Astra · Final review", "Delivery approved", "Read the exported report",
    "Astra checks all changes since the run began. The test exports a report and reads it back, including fields with commas.",
    "Export → parse as CSV → compare every source row", "If the report fails a requirement, Opus fixes it. Astra reviews the full change again."]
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
