// The page for one game: run the report's own Python on an uploaded save.
const $ = id => document.getElementById(id);
const say = text => { $("status").textContent = text; };
const { game, files } = document.body.dataset;
let build, urls = [];

async function start() {
  const python = await loadPyodide();
  python.FS.mkdirTree(`/app/${game}`);
  const sources = [["../../report.py", "report.py"], ["../../tool/builder.py", "builder.py"],
    ...["decode.py", "render.py", ...files.split(" ")].map(f => [`../${f}`, `${game}/${f}`])];
  for (const [url, path] of sources) {
    const reply = await fetch(url);
    if (!reply.ok) throw new Error(`could not load ${url}`);
    python.FS.writeFile(`/app/${path}`, await reply.text());
  }
  python.runPython(`import sys; sys.path[:0] = ['/app', '/app/${game}']; import builder`);
  build = python.pyimport("builder").build;
  $("save").disabled = false;
  say("Ready.");
}

function link(label, name, type, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  urls.push(a.href);
  a.textContent = label;
  if (name) a.download = name; else a.target = "_blank";
  $("links").append(a);
}

$("save").addEventListener("change", async () => {
  const file = $("save").files[0];
  if (!file) return;
  urls.forEach(URL.revokeObjectURL);
  urls = [];
  $("links").replaceChildren();
  if (file.size > 1 << 20) return say("That file is too large to be a cartridge save.");
  say("Reading the save…");
  await new Promise(resolve => setTimeout(resolve, 30));
  try {
    const result = build(new Uint8Array(await file.arrayBuffer()), game);
    const [ok, message, page, markdown, json] = result.toJs();
    result.destroy();
    say(message);
    if (!ok) return;
    link("Open the report", null, "text/html", page);
    link("Download the report (HTML)", `${game}-report.html`, "text/html", page);
    link("Download as Markdown", `${game}-report.md`, "text/markdown", markdown);
    link("Download the decoded data (JSON)", `${game}-save.json`, "application/json", json);
  } catch (error) {
    console.error(error);
    say("Something went wrong while reading that save.");
  }
});

start().catch(error => { console.error(error); say("The builder could not load: " + error.message); });
