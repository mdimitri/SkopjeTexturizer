// The building library inside the studio: a button in the top bar shows it over the work area.
// It loads on first use, so it costs nothing until then, and it keeps its place when closed.
const button = document.getElementById("btn-library");
const workspace = document.getElementById("workspace");
const shell = document.getElementById("app-shell");
let frame;

button.onclick = () => {
  if (!frame) {
    frame = Object.assign(document.createElement("iframe"), { title: "Building library", src: "/static/grammar/explorer.html?v=library-ui-28", hidden: true });
    frame.style.cssText = "position:absolute;inset:0;width:100%;height:100%;border:0;z-index:30;background:#fff";
    workspace.style.position = "relative";
    workspace.append(frame);
  }
  frame.hidden = !frame.hidden;
  for (const pane of workspace.children) if (pane !== frame) pane.inert = !frame.hidden;
  document.body.classList.toggle("library-open", !frame.hidden);
  shell.classList.toggle("library-open", !frame.hidden);
  button.setAttribute("aria-pressed", String(!frame.hidden));
  button.textContent = frame.hidden ? "Building Library" : "← Buildings";
  button.title = frame.hidden ? "Open the building library" : "Return to the building and camera workspace";
  button.setAttribute("aria-label", button.title);
};
