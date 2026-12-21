// stdin: [{file, text}], stdout: the report the demo page would build from it
import { readFileSync } from "node:fs";
import { buildReport, parseText } from "../docs/reader.js";

const files = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(buildReport(files.map((f) => parseText(f.text, f.file)))));
