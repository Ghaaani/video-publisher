"use strict";
const $ = (id) => document.getElementById(id);
const radio = (key) =>
  document.querySelector('input[name="' + key + '"]:checked').value;
const ext = (file) =>
  file ? file.name.slice(file.name.lastIndexOf(".")).toLowerCase() : "";
const photo = (file) => [".jpg", ".jpeg", ".webp", ".png"].includes(ext(file));
const sizes = {
  portrait: [1080, 1920],
  square: [1080, 1080],
  landscape: [1920, 1080],
};
const audioTypes = [".wav", ".mp3", ".aac", ".m4a", ".ogg", ".flac"];
let source = null,
  track = null,
  clipUrl = "",
  songUrl = "",
  isDemo = false,
  previewed = false;
const player = $("video"),
  art = $("art");
const sampleCaption =
  "Twelve seconds of stillness. An original sunset in motion. #Afterglow #MotionDesign";
const setRadio = (name, value) => {
  document.querySelector(
    'input[name="' + name + '"][value="' + value + '"]',
  ).checked = true;
};
const message = (s, problem = false) => {
  $("notice").textContent = s;
  $("notice").classList.toggle("error", problem);
};
function outputSize() {
  if (previewed && player.videoWidth)
    return [player.videoWidth, player.videoHeight];
  if (radio("frame") !== "source") return sizes[radio("frame")];
  if (source && photo(source) && $("photo").naturalWidth)
    return [$("photo").naturalWidth, $("photo").naturalHeight];
  return player.videoWidth
    ? [player.videoWidth, player.videoHeight]
    : sizes.portrait;
}
function layout() {
  const [width, height] = outputSize(),
    stage = $("stage");
  $("dimension").textContent = width + " × " + height;
  $("frame").style.aspectRatio = width + "/" + height;
  $("frame").style.width =
    Math.min(stage.clientWidth, (stage.clientHeight * width) / height) + "px";
}
new ResizeObserver(layout).observe($("stage"));
function update() {
  const replace = radio("sound") === "replace";
  $("trackFields").hidden = !replace;
  const silent = photo(source) || isDemo;
  const keep = document.querySelector('[name="sound"][value="original"]');
  keep.disabled = silent;
  keep.parentElement.hidden = silent;
  $("secondsRow").hidden = !photo(source);
  $("duration").textContent =
    photo(source) && !previewed
      ? $("seconds").value + " s"
      : Number.isFinite(player.duration)
        ? player.duration.toFixed(1) + " s"
        : isDemo || !source
          ? "12 s"
          : "";
  $("export").disabled =
    !source ||
    !$("rights").checked ||
    (replace && !track) ||
    (photo(source) && !$("seconds").checkValidity());
  $("counter").textContent = $("caption").value.length + " / 2000";
  player.muted = !previewed && radio("sound") !== "original";
  if (!replace) $("song").pause();
  layout();
}
function show(kind) {
  for (const id of ["video", "photo", "art"]) $(id).hidden = id !== kind;
  if (kind !== "video") player.pause();
}
function resetPreview() {
  if (!previewed) return;
  previewed = false;
  if (!source || isDemo) {
    show("art");
    sample.paint(art, 0);
    player.removeAttribute("src");
    player.load();
  } else if (photo(source)) show("photo");
  else {
    player.src = clipUrl;
    show("video");
  }
  $("previewType").textContent = isDemo || !source ? "SAMPLE" : "SOURCE";
  $("fileLabel").textContent =
    isDemo || !source ? "Afterglow · Original motion study" : source.name;
}
function setTrack(file) {
  if (songUrl) URL.revokeObjectURL(songUrl);
  $("song").pause();
  track = file;
  $("trackName").textContent = track ? track.name : "Choose a soundtrack";
  $("song").hidden = !track;
  if (track) {
    songUrl = URL.createObjectURL(track);
    $("song").src = songUrl;
  } else {
    $("song").removeAttribute("src");
    $("song").load();
  }
}
function select(file) {
  if (!file || $("fields").disabled) return;
  if (
    !photo(file) &&
    ![".mp4", ".mov", ".m4v", ".mkv", ".webm"].includes(ext(file))
  )
    return message(
      "Choose an MP4, MOV, M4V, MKV, WebM, PNG, JPEG or WebP file.",
      true,
    );
  if (!file.size || file.size > 2 * 1024 ** 3)
    return message("Choose a nonempty file up to 2 GiB.", true);
  if (isDemo) {
    if ($("caption").value === sampleCaption) $("caption").value = "";
    setTrack(null);
    setRadio("sound", "original");
  }
  source = file;
  isDemo = false;
  previewed = false;
  if (clipUrl) URL.revokeObjectURL(clipUrl);
  clipUrl = URL.createObjectURL(file);
  $("rights").checked = false;
  $("dropTitle").textContent = file.name;
  $("dropHint").textContent = "Choose a different file";
  $("previewType").textContent = "SOURCE";
  $("fileLabel").textContent = file.name;
  if (photo(file)) {
    player.removeAttribute("src");
    player.load();
    $("photo").src = clipUrl;
    show("photo");
    if (radio("sound") === "original") setRadio("sound", "mute");
  } else {
    player.src = clipUrl;
    show("video");
  }
  message("Source preview. Check final framing and audio after export.");
  update();
}
$("clip").onchange = (e) => {
  select(e.target.files[0]);
  e.target.value = "";
};
$("track").onchange = (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  if (!audioTypes.includes(ext(f)) || !f.size || f.size > 200 * 1024 ** 2)
    return message("Choose an audio file up to 200 MiB.", true);
  setTrack(f);
  $("rights").checked = false;
  update();
};
$("demo").onclick = () => {
  player.pause();
  player.removeAttribute("src");
  player.load();
  if (clipUrl) URL.revokeObjectURL(clipUrl);
  isDemo = true;
  previewed = false;
  source = { name: "Afterglow.webm" };
  $("dropTitle").textContent = "Afterglow · Sample";
  $("dropHint").textContent = "Choose a different file";
  $("fileLabel").textContent = "Afterglow · Original motion study";
  $("previewType").textContent = "SAMPLE";
  show("art");
  sample.paint(art, 0);
  setTrack(sample.music());
  setRadio("frame", "portrait");
  setRadio("sound", "replace");
  $("rights").checked = false;
  $("caption").value = sampleCaption;
  message(
    "The original sample is included for testing. Keep this tab visible during export.",
  );
  update();
};
$("drop").ondragover = (e) => {
  e.preventDefault();
  $("drop").classList.add("over");
};
$("drop").ondragleave = () => $("drop").classList.remove("over");
$("drop").ondrop = (e) => {
  e.preventDefault();
  $("drop").classList.remove("over");
  select(e.dataTransfer.files[0]);
};
$("fields").addEventListener("input", (e) => {
  if (e.target.type === "file") return;
  resetPreview();
  update();
});
player.onloadedmetadata = update;
player.onerror = () => {
  if (player.getAttribute("src"))
    message(
      "This browser cannot preview that file. Check the exported MP4.",
      true,
    );
};
$("photo").onload = layout;
function view(item) {
  $("song").pause();
  previewed = true;
  player.src = item.id + "/video.mp4";
  player.muted = false;
  show("video");
  $("previewType").textContent = "EXPORT";
  $("fileLabel").textContent = item.name;
  $("preview").scrollIntoView({ block: "nearest" });
}
function addResult(item) {
  const row = document.createElement("article");
  row.className = "result";
  const label = document.createElement("div"),
    name = document.createElement("strong"),
    details = document.createElement("small");
  name.textContent = item.name;
  details.textContent = (item.bytes / 1048576).toFixed(2) + " MiB · " + item.id;
  const caption = document.createElement("p");
  caption.dir = "auto";
  caption.textContent = item.caption || "Empty caption";
  label.append(name, details, caption);
  const actions = document.createElement("div");
  actions.className = "links";
  const play = document.createElement("button");
  play.textContent = "Review";
  play.onclick = () => view(item);
  actions.append(play);
  for (const [file, label] of [
    ["video.mp4", "Save MP4"],
    ["caption.txt", "Caption"],
  ]) {
    const a = document.createElement("a");
    a.href = item.id + "/" + file;
    a.download = item.id + "-" + file;
    a.textContent = label;
    actions.append(a);
  }
  row.append(label, actions);
  $("list").prepend(row);
  $("exports").textContent = $("list").children.length;
}
$("export").onclick = async () => {
  if ($("export").disabled || $("fields").disabled) return;
  $("fields").disabled = true;
  $("demo").disabled = true;
  $("loading").hidden = false;
  player.pause();
  $("song").pause();
  resetPreview();
  try {
    const audio = radio("sound") === "replace" ? track : null;
    const settings = new Blob([
      JSON.stringify({
        layout: radio("frame"),
        sound: radio("sound"),
        caption: $("caption").value,
        clean: $("clean").checked,
        photo_seconds: photo(source) ? Number($("seconds").value) : 8,
      }),
    ]);
    if (isDemo && !(source instanceof File)) {
      source = await sample.record(art, (t) =>
        message("Drawing sample · " + Math.round(t) + " / 12 s"),
      );
    }
    const body = new Blob(
      audio ? [settings, source, audio] : [settings, source],
      { type: "application/octet-stream" },
    );
    message("Preparing the MP4 on your computer…");
    const response = await fetch("render", {
      method: "POST",
      body,
      headers: {
        "X-Settings-Length": String(settings.size),
        "X-Media-Length": String(source.size),
        "X-Media-Type": ext(source),
        "X-Track-Type": ext(audio),
      },
    });
    const item = await response.json();
    if (!response.ok)
      throw new Error(item.error || "The export could not be completed.");
    item.name = source.name;
    addResult(item);
    view(item);
    message(
      "Saved locally. Play the export, then check your caption under Session exports.",
    );
  } catch (error) {
    message(error.message || "Export failed. Check the local server.", true);
  } finally {
    $("fields").disabled = false;
    $("demo").disabled = false;
    $("loading").hidden = true;
    update();
  }
};
sample.paint(art, 0);
update();
