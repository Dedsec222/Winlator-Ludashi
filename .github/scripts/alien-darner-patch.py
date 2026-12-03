from pathlib import Path
import sys

root = Path(sys.argv[1])
changes = [
  [
    "apps/darner/src/preload_ui.rs",
    "    let child = Command::new(program)\n        .arg(\"preload\")\n        .arg(folder)\n        .arg(\"--all\")\n        // Its own lines in this window; the start's log is the title's.\n        .env_remove(\"DARNER_LOG_FILE\")\n        .stdout(Stdio::piped())\n        .spawn();",
    "    let mut command = Command::new(program);\n    command.arg(\"preload\").arg(folder);\n    // The preload command already selects recorded pipelines when a usable\n    // list exists, and all known ones when none exists. Avoid forcing every\n    // known pipeline on each ALIEN run. Required runtime pipelines still wait.\n    if std::env::var(\"ALIEN_GTA6_COMPAT\").as_deref() != Ok(\"1\")\n        || std::env::var(\"ALIEN_DARNER_FULL_PRELOAD\").as_deref() == Ok(\"1\") {\n        command.arg(\"--all\");\n    }\n    let child = command\n        .env_remove(\"DARNER_LOG_FILE\")\n        .stdout(Stdio::piped())\n        .spawn();"
  ],
  [
    "apps/darner/src/warm.rs",
    "        \"{} made in {:.0} s ({refused} have no host pipeline, {crashed} ended their process); ms each: median {:.1}, p90 {:.1}, p99 {:.1}, most {:.0}, sum {:.0} s\",\n        times.len(),",
    "        \"{} host pipelines made in {:.0} s ({refused} refused/no host, {crashed} crashed, {pending} unanswered; {quarantined} previously quarantined; {unnamed} unnamed); ms each: median {:.1}, p90 {:.1}, p99 {:.1}, most {:.0}, sum {:.0} s\",\n        times.len().saturating_sub(refused),"
  ],
  [
    "apps/darner/src/warm.rs",
    "    let (mut times, refused, crashed) = state.into_inner().unwrap_or_else(|e| e.into_inner());",
    "    let (mut times, refused, crashed) = state.into_inner().unwrap_or_else(|e| e.into_inner());\n    let pending = todo.len();\n    let quarantined = bad.len();"
  ],
  [
    "apps/darner/src/warm.rs",
    "    Ok(())\n}\n\n/// The library's file in the pipelines folder",
    "    if pending != 0 || crashed != 0 {\n        anyhow::bail!(\"Warm-up incomplete: {pending} unanswered; {crashed} newly crashed. Successful entries remain cached.\");\n    }\n    Ok(())\n}\n\n/// The library's file in the pipelines folder"
  ],
  [
    "apps/darner/src/main.rs",
    "            warm::run(jobs, None, false, used, None)?;\n            warm::into_library(jobs)",
    "            let warm_result = warm::run(jobs, None, false, used, None);\n            // Keep successfully created library entries even when a worker failed.\n            let library_result = warm::into_library(jobs);\n            warm_result?;\n            library_result"
  ],
  [
    "apps/darner/src/play.rs",
    "            println!(\"Shaders preloaded in {minutes:.1} min. Starting the game.\");",
    "            println!(\"Preload pass finished in {minutes:.1} min; see the summary for refused or omitted pipelines. Starting the game.\");"
  ]
]
for rel, old, new in changes:
    p = root / rel
    text = p.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected Darner source context: {rel}")
    p.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
print("ALIEN Darner preload policy and truthful worker results applied")
